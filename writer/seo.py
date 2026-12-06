"""On-page SEO helpers shared by the writer (new posts) and seo_backfill.py (existing posts).

- short keyword slugs
- internal links to earlier posts (only real URLs; invented links are stripped)
- external source links: bold, rel="nofollow noopener noreferrer", open in a new tab
- schema.org JSON-LD (NewsArticle + BreadcrumbList + FAQPage) stored in front matter as `jsonld`
"""
import json, re, unicodedata
from html import escape

STOP = set("a an the to of in on for and or as at by with from is are was were be it its this that how why what who says said after over into".split())
NOFOLLOW = 'rel="nofollow noopener noreferrer" target="_blank"'
AUTHOR = "AI Xplorekit Team"


def keyword_slug(title, focus="", maxlen=60):
    """Focus-keyword first, filler words dropped, cut on a word boundary."""
    kw = re.sub(r"[^a-z0-9]+", " ", focus.lower()).split()
    words = list(kw)  # the focus keyword stays intact and first, so "keyword in permalink" always passes
    for w in re.sub(r"[^a-z0-9]+", " ", title.lower()).split():
        if w not in STOP and w not in words:
            words.append(w)
    s = ""
    for w in words:
        if len(s) + len(w) + (1 if s else 0) > maxlen:
            break
        s = f"{s}-{w}" if s else w
    return s or "post"


def category_slug(cat):
    return re.sub(r"[^a-z0-9]+", "-", (cat or "").lower().replace("&", "and")).strip("-")


# ---------------------------------------------------------------------------------------------------------------------
# Story links. The website serves a story at  /<category>/<address>  (or /<category>/<subcategory>/<address>), never at
# /p/<file name> any more. The address is a few keywords, no date. These helpers mirror lib/address.ts of the website
# repo (deriveAddress), so a link built here is the link the site really uses. The live site's own list
# (/legacy-urls.json: file name -> path, category -> path) is the final word whenever it is available.
# ---------------------------------------------------------------------------------------------------------------------
ADDRESS_WORDS = 5       # at most this many words when an address is made automatically
ADDRESS_ADVISED = 60    # characters: longer addresses are flagged
ADDRESS_MAX = 75        # characters: the site refuses longer ones
ADDRESS_STOP = set("a an the and or but nor of to in on at for with from by as is are was were be been being it its this that these those how what why when where who whom which into onto over about after before than then so not no says say said will would could should may might can has have had does do did just also".split())


def _addr_words(text):
    t = re.sub(r"['\u2019]s\b", "", str(text or ""), flags=re.I)
    t = unicodedata.normalize("NFKD", re.sub(r"['\u2019]", "", t).lower())
    t = re.sub(r"[\u0300-\u036f]", "", t)
    return [w for w in re.sub(r"[^a-z0-9]+", "-", t).split("-") if w]


def _addr_keywords(text):
    allw = _addr_words(text)
    kept = [w for w in allw if w not in ADDRESS_STOP]
    return kept if len(kept) >= 2 else allw


def derive_address(title, seo_title="", focus=""):
    """The end of a story's link: the focus keyword, then the words of the search title (or headline), filler dropped,
    at most 5 words and 60 characters. The same rule as deriveAddress() on the website."""
    out = []
    for w in _addr_keywords(focus) + _addr_keywords(seo_title or title):
        if w in out:
            continue
        if len(out) >= ADDRESS_WORDS or len("-".join(out + [w])) > ADDRESS_ADVISED:
            break
        out.append(w)
    return "-".join(out)


def valid_address(a):
    return bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", a or "")) and len(a) <= ADDRESS_MAX


def unique_address(base, taken, day=""):
    """Addresses are unique across the whole site: the older story keeps the plain one, a newer one gets its publish day
    (20261207) added, then -2, -3 ... if that is taken too."""
    base = base or "story"
    if base not in taken:
        return base
    pick = f"{base}-{day}" if day else base
    n = 2
    while pick in taken:
        pick = f"{base}-{day or 'x'}-{n}"
        n += 1
    return pick


def post_address(fm):
    """The address of a story: its own `address:` line when valid, else the one the site would make."""
    own = str(fm.get("address") or "").strip().lower()
    if valid_address(own):
        return own
    return derive_address(str(fm.get("title") or ""), str(fm.get("seo_title") or ""), str(fm.get("focus_keyword") or "")) or "story"


def site_slug(text):
    """slugify() of the website (lib/frontmatter.ts): "Research & Benchmarks" -> research-benchmarks (the & is dropped)."""
    t = unicodedata.normalize("NFKD", str(text or "").lower())
    t = re.sub(r"[\u0300-\u036f]", "", t)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def category_path(fm, cats=None):
    """Where the story's category lives: "/semiconductors" or "/parent/child". `cats` is the live site's category list
    (slug or earlier name -> path). The category's name is tried first (the site does the same), then its slug field.
    Without the list, the category's own slug is used."""
    name, own = fm.get("category"), str(fm.get("category_slug") or "")
    if cats:
        for key in (site_slug(name), category_slug(name), own, site_slug(own)):
            if key and key in cats:
                return cats[key]
    slug = own or category_slug(name)
    return "/" + slug if slug else ""


def story_path(fm, file="", legacy=None):
    """The path of one story, e.g. "/semiconductors/nvidia-earnings-guidance". "" when its category is not known.
    `legacy` is the live site's /legacy-urls.json ({"stories": {file stem: path}, "categories": {slug: path}})."""
    legacy = legacy or {}
    stem = str(file or "")[:-3] if str(file or "").endswith(".md") else str(file or "")
    hit = (legacy.get("stories") or {}).get(stem) or (legacy.get("stories") or {}).get(stem.lower())
    if hit:
        return hit
    cat = category_path(fm, legacy.get("categories"))
    return f"{cat}/{post_address(fm)}" if cat else ""


def story_url(site_url, fm, file="", legacy=None):
    base = (site_url or "").rstrip("/")
    path = story_path(fm, file, legacy)
    return base + path if base and path else ""


def _tok(s):
    return {w for w in re.sub(r"[^a-z0-9]+", " ", s.lower()).split() if len(w) > 3 and w not in STOP}


def related_posts(posts, title, tags, category, site_url, skip_file="", n=3, legacy=None):
    """Best earlier live posts by shared tags / category / title words. Returns [{title,url}]."""
    on_site = (legacy or {}).get("stories") or {}  # stories the live site really serves right now (its /legacy-urls.json)
    if not site_url or not on_site:
        return []  # without the site's own list a link would be a guess, and a guessed link is written into the story for good
    mine, out = _tok(title) | set(tags or []), []
    for p in posts:
        if p.get("status") != "live" or not p.get("file") or p.get("file") == skip_file:
            continue
        if p["file"][:-3] not in on_site and p["file"][:-3].lower() not in on_site:
            continue  # approved but not built yet: its final link is not known, so never link to it
        sc = 3 * len(set(p.get("tags") or []) & set(tags or [])) + len(_tok(p.get("title", "")) & mine) + (1 if category and p.get("category") == category else 0)
        if sc >= 2:
            out.append((sc, p))
    out.sort(key=lambda x: -x[0])
    # an earlier post that has no known category link yet is simply not offered as a related link
    return [dict(title=p["title"], url=u) for _, p in out[:n] if (u := story_url(site_url, p, p["file"], legacy))]


def anchor(name, url):
    return f'<a href="{escape(url, quote=True)}" {NOFOLLOW}><strong>{escape(name)}</strong></a>'


LINK = re.compile(r"(?<!\!)\[([^\]]+)\]\((https?://[^)\s]+)\)")


def clean_links(body, allowed):
    """Keep markdown links only if they point at a URL we supplied (related posts); otherwise keep the text, drop the link."""
    allowed = set(allowed)
    return LINK.sub(lambda m: m.group(0) if m.group(2) in allowed else m.group(1), body)


def link_sources(body, srcs):
    """Make the first mention of each outlet a bold nofollow link. Skips text already inside a link/heading."""
    for s in srcs:
        name, url = s["name"], s["url"]
        if not name or url in body:
            continue
        pat = re.compile(r"(?<![\w>\[\"/])" + re.escape(name) + r"(?![\w<\]])")
        out, done = [], False
        for line in body.split("\n"):
            if not done and not line.lstrip().startswith("#") and "](" not in line and "<a " not in line:
                new, k = pat.subn(lambda m: anchor(name, url), line, count=1)
                if k:
                    line, done = new, True
            out.append(line)
        body = "\n".join(out)
    return body


def related_block(rel):
    return "\n\n## Related reading\n\n" + "\n".join(f"- [{r['title']}]({r['url']})" for r in rel) + "\n" if rel else ""


def sources_block(srcs, names):
    return "\n## Sources\n\n" + "\n".join(f"- {anchor(s['name'], s['url'])} ({names.get(s['lang'], s['lang'])})" for s in srcs) + "\n"


def faq_pairs(body):
    sec = re.split(r"^##\s+Frequently asked questions\s*$", body, flags=re.M | re.I)
    if len(sec) < 2:
        return []
    txt = re.split(r"^##\s", sec[1], flags=re.M)[0]
    out = []
    for m in re.finditer(r"\*\*(.+?)\*\*\s*\n?(.+?)(?=\n\s*\*\*|\Z)", txt, re.S):
        q, a = m.group(1).strip(), re.sub(r"\s+", " ", re.sub(r"<[^>]+>|\[([^\]]+)\]\([^)]*\)", r"\1", m.group(2))).strip()
        if q and a:
            out.append((q, a))
    return out[:5]


def jsonld(fm, body, site_url, file, srcs=(), legacy=None):
    """schema.org graph for one post. fm = front-matter dict."""
    base = (site_url or "").rstrip("/")
    url = story_url(site_url, fm, file, legacy)
    cat = fm.get("category") or ""
    art = {"@type": "NewsArticle", "headline": str(fm.get("title", ""))[:110], "description": fm.get("description", ""),
           "datePublished": fm.get("date", ""), "dateModified": fm.get("updated") or fm.get("date", ""), "inLanguage": "en",
           "author": {"@type": "Organization", "name": fm.get("author") or AUTHOR},
           "publisher": {"@type": "Organization", "name": "AI Xplorekit", **({"url": base} if base else {})}}
    if url:
        art["mainEntityOfPage"] = {"@type": "WebPage", "@id": url}
    if cat:
        art["articleSection"] = cat
    if fm.get("tags"):
        art["keywords"] = ", ".join(fm["tags"]) if isinstance(fm["tags"], list) else str(fm["tags"])
    if fm.get("image"):
        im = str(fm["image"])
        art["image"] = im if im.startswith("http") else f"{base}{im}"
    if srcs:
        art["citation"] = [{"@type": "CreativeWork", "name": s["name"], "url": s["url"]} for s in srcs]
    graph = [art]
    cpath = category_path(fm, (legacy or {}).get("categories"))
    crumbs = [("Home", base + "/")] + ([(cat, base + cpath)] if cat and base and cpath else []) + [(str(fm.get("title", "")), url)]
    if base:
        graph.append({"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs) if u]})
    faq = faq_pairs(body)
    if faq:
        graph.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
