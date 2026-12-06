"""Find open-licence images for a post (free public APIs only) and keep a credit line for each.

Order of preference:
  1. Wikimedia Commons  (CC0 / public domain / CC BY / CC BY-SA)
  2. Openverse          (CC0 / PDM / BY / BY-SA)
  3. The story's own page image (og:image) - listed as a CANDIDATE ONLY: its licence is unknown/rights-reserved,
     so it is never used automatically; a person can choose it in the dashboard (credit to the outlet is added).
  4. Nothing found -> the website draws its own artwork (no image fields).
All network calls fail soft.
"""
import html
import json
import re
import time
import urllib.parse
import urllib.request

UA = "AI-Xplorekit-dashboard/1.0 (open-licence image lookup; github.com/MirzaNumanBaig/AI-xplorekit-dashboard)"
OK_LIC = ("cc0", "public domain", "pdm", "cc by", "cc-by", "pd ")  # CC BY-NC / ND are NOT allowed (checked below)
BAD_LIC = ("nc", "nd", "fair use", "non-free")
MAX_BYTES = 2_500_000


def _get(url, timeout=20, accept="application/json"):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(MAX_BYTES + 1), (r.headers.get("Content-Type") or "")


def _json(url):
    time.sleep(1)  # be polite to free public APIs
    try:
        return json.loads(_get(url)[0])
    except Exception:
        return None


def _clean(s):
    return html.unescape(re.sub(r"<[^>]+>", "", str(s or ""))).strip()


def licence_ok(lic):
    l = (lic or "").lower().replace("-", " ")
    if not l or any(re.search(rf"\b{b}\b", l) for b in BAD_LIC):
        return False
    return any(o.replace("-", " ") in l for o in OK_LIC)


def commons(query, n=6):
    q = urllib.parse.urlencode(dict(action="query", format="json", generator="search", gsrnamespace=6, gsrlimit=n * 2,
                                    gsrsearch=f"filetype:bitmap {query}", prop="imageinfo", iiprop="url|extmetadata|mime|size",
                                    iiurlwidth=1400))
    d = _json("https://commons.wikimedia.org/w/api.php?" + q) or {}
    out = []
    for p in sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda x: x.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata") or {}
        lic = _clean((md.get("LicenseShortName") or {}).get("value"))
        if not licence_ok(lic) or ii.get("mime") not in ("image/jpeg", "image/png") or (ii.get("width") or 0) < 900:
            continue
        out.append(dict(provider="Wikimedia Commons", title=_clean((md.get("ObjectName") or {}).get("value")) or p.get("title", "")[5:],
                        url=ii.get("thumburl") or ii.get("url"), thumb=ii.get("thumburl") or ii.get("url"),
                        author=_clean((md.get("Artist") or {}).get("value")) or "Unknown author", license=lic,
                        license_url=_clean((md.get("LicenseUrl") or {}).get("value")), page=ii.get("descriptionurl", ""), auto=True))
        if len(out) >= n:
            break
    return out


def openverse(query, n=6):
    q = urllib.parse.urlencode(dict(q=query, page_size=n * 2, license="cc0,pdm,by,by-sa", mature="false", category="photograph,illustration"))
    d = _json("https://api.openverse.org/v1/images/?" + q) or {}
    out = []
    for r in d.get("results", []):
        lic = ("CC0" if r.get("license") == "cc0" else "Public domain" if r.get("license") == "pdm" else
               f"CC {str(r.get('license', '')).upper()} {r.get('license_version', '')}").strip()
        if not r.get("url") or not licence_ok(lic):
            continue
        out.append(dict(provider="Openverse · " + str(r.get("source") or r.get("provider") or ""), title=_clean(r.get("title")),
                        url=r["url"], thumb=r.get("thumbnail") or r["url"], author=_clean(r.get("creator")) or "Unknown author", license=lic,
                        license_url=r.get("license_url", ""), page=r.get("foreign_landing_url", ""), auto=True))
        if len(out) >= n:
            break
    return out


def source_page_image(url, outlet):
    """og:image of the story we read. Rights usually reserved by the outlet, so auto=False (dashboard picker only)."""
    try:
        raw, _ = _get(url, timeout=15, accept="text/html")
        h = raw.decode("utf-8", "ignore")[:200000]
        m = re.search(r'<meta[^>]+(?:property|name)=["\']og:image["\'][^>]+content=["\']([^"\']+)', h, re.I) or \
            re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']og:image["\']', h, re.I)
        if m:
            u = urllib.parse.urljoin(url, html.unescape(m.group(1)))
            if u.startswith("http"):
                return dict(provider="Source article", title=outlet, url=u, thumb=u, author=outlet, license="Rights reserved by the publisher - use only with permission",
                            license_url="", page=url, auto=False)
    except Exception:
        pass
    return None


def candidates(queries, source_urls=()):
    """queries: list of search phrases, best first. source_urls: [(outlet, url)]."""
    seen, out = set(), []
    for q in queries:
        if not q or len(out) >= 8:
            continue
        for fn in (commons, openverse):
            for c in fn(q):
                if c["url"] not in seen:
                    seen.add(c["url"])
                    out.append(c)
    for outlet, u in list(source_urls)[:3]:
        c = source_page_image(u, outlet)
        if c and c["url"] not in seen:
            seen.add(c["url"])
            out.append(c)
    return out


def credit_line(c):
    """Caption text that satisfies attribution: author, title, licence and where it came from."""
    who = c["author"] if c.get("author") and c["author"] != "Unknown author" else ""
    lic = c.get("license", "")
    prov = c.get("provider", "").split(" · ")[0]
    return "Image: " + ", ".join(x for x in (f"“{c['title'][:80]}”" if c.get("title") else "", who, lic, f"via {prov}" if prov else "") if x)


FRAME = 1.7  # width / height of the article image frame


def crop_to_frame(raw, width=1360):
    """Centre-crop to the article frame (1.7:1), resize, re-encode as JPEG. Returns bytes, or None if Pillow is unavailable."""
    try:
        import io
        from PIL import Image
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        w, h = im.size
        tw = min(w, int(h * FRAME))
        th = int(tw / FRAME)
        x0, y0 = (w - tw) // 2, (h - th) // 2
        im = im.crop((x0, y0, x0 + tw, y0 + th))
        if tw > width:
            im = im.resize((width, int(width / FRAME)))
        out = io.BytesIO()
        im.save(out, "JPEG", quality=84, optimize=True)
        return out.getvalue()
    except Exception:
        return None


def download(url, dest_dir, stem):
    """Save an image (jpeg/png only, size capped). Returns the file name or None."""
    try:
        raw, ct = _get(url, timeout=30, accept="image/*")
        ct = ct.split(";")[0].strip().lower()
        ext = {"image/jpeg": ".jpg", "image/png": ".png"}.get(ct)
        if not ext or len(raw) > MAX_BYTES or len(raw) < 5000:
            return None
        dest_dir.mkdir(parents=True, exist_ok=True)
        cropped = crop_to_frame(raw)  # the original download is never stored: only the cropped copy is kept
        if cropped:
            name = stem + ".jpg"
            (dest_dir / name).write_bytes(cropped)
            return name
        name = stem + ext
        (dest_dir / name).write_bytes(raw)
        return name
    except Exception:
        return None


TOPIC_QUERIES = {  # broad fallbacks when the story itself is too new/specific to have a picture on Commons
    "research & benchmarks": "laboratory research", "enterprise": "office technology", "open source": "open source software developers",
    "safety & security": "cybersecurity", "semiconductors": "semiconductor chip", "robotics": "robot", "policy & regulation": "parliament building",
    "funding & deals": "stock exchange", "products & launches": "smartphone technology", "frontier models": "supercomputer data center",
    "video & image": "camera film production", "audio & music": "recording studio", "agents & coding": "programmer computer code",
    "hardware": "computer hardware", "mobile": "smartphone", "china": "Shanghai skyline", "consumer": "smartphone user",
}


def pick_and_save(queries, source_urls, dest_dir, stem, url_prefix="/img/posts/", used=()):
    """Returns (chosen_dict_or_None, all_candidates). Chosen has image/credit/license/page fields ready for front matter."""
    def attempt(cands, skip_used):
        for c in cands:
            if not c["auto"] or (skip_used and c["page"] in used):
                continue
            name = download(c["url"], dest_dir, stem)
            if name:
                return dict(image=url_prefix + name, credit=credit_line(c), license=c["license"], page=c["page"], provider=c["provider"], title=c["title"])
        return None

    cands = candidates(queries, source_urls)
    got = attempt(cands, True)
    if not got:  # every post should have a picture: broad open-licence topics, then allow a repeat as a last resort
        extra = candidates(["artificial intelligence", "computer technology", "data center", "robot"])
        got = attempt(extra, True) or attempt(cands + extra, False)
        cands = cands + [c for c in extra if c["url"] not in {x["url"] for x in cands}]
    return got, cands
