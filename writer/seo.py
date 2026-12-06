"""On-page SEO helpers shared by the writer (new posts) and seo_backfill.py (existing posts).

- short keyword slugs
- internal links to earlier posts (only real URLs; invented links are stripped)
- external source links: bold, rel="nofollow noopener noreferrer", open in a new tab
- schema.org JSON-LD (NewsArticle + BreadcrumbList + FAQPage) stored in front matter as `jsonld`
"""
import json, re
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


def _tok(s):
    return {w for w in re.sub(r"[^a-z0-9]+", " ", s.lower()).split() if len(w) > 3 and w not in STOP}


def related_posts(posts, title, tags, category, site_url, skip_file="", n=3):
    """Best earlier live posts by shared tags / category / title words. Returns [{title,url}]."""
    if not site_url:
        return []
    mine, out = _tok(title) | set(tags or []), []
    for p in posts:
        if p.get("status") != "live" or not p.get("file") or p.get("file") == skip_file:
            continue
        sc = 3 * len(set(p.get("tags") or []) & set(tags or [])) + len(_tok(p.get("title", "")) & mine) + (1 if category and p.get("category") == category else 0)
        if sc >= 2:
            out.append((sc, p))
    out.sort(key=lambda x: -x[0])
    return [dict(title=p["title"], url=f"{site_url.rstrip('/')}/p/{p['file'][:-3].lower()}") for _, p in out[:n]]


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


def jsonld(fm, body, site_url, file, srcs=()):
    """schema.org graph for one post. fm = front-matter dict."""
    base = (site_url or "").rstrip("/")
    url = f"{base}/p/{file[:-3].lower()}" if base and file else ""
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
    crumbs = [("Home", base + "/")] + ([(cat, f"{base}/category/{category_slug(cat)}")] if cat and base else []) + [(str(fm.get("title", "")), url)]
    if base:
        graph.append({"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs) if u]})
    faq = faq_pairs(body)
    if faq:
        graph.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
