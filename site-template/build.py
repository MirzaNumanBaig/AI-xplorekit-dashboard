#!/usr/bin/env python3
"""Tiny static blog builder for Cloudflare Pages.

  Build command : pip install -r requirements.txt && python build.py
  Output dir    : dist
  Env           : SITE_URL (https://yourdomain.com), SITE_NAME, INCLUDE_DRAFTS=1 (preview builds only)

Posts live in content/posts/*.md with front matter written by the AI-xplorekit writer.
Posts with `draft: true` are NOT published unless INCLUDE_DRAFTS=1.
"""
import datetime as dt, html, json, os, re, shutil
from pathlib import Path
import markdown

ROOT = Path(__file__).parent
OUT = ROOT / "dist"
SITE = os.environ.get("SITE_URL", "").rstrip("/")
NAME = os.environ.get("SITE_NAME", "AI Explorer")
DRAFTS = os.environ.get("INCLUDE_DRAFTS") == "1"

CSS = """body{margin:0;background:#0b0f17;color:#e5e7eb;font:17px/1.7 Georgia,serif}a{color:#7c9cff}
main{max-width:720px;margin:0 auto;padding:30px 20px}header{border-bottom:1px solid #1f2937}header div{max-width:720px;margin:auto;padding:16px 20px;font:700 18px system-ui}
h1,h2,h3{font-family:system-ui;line-height:1.25}.meta,footer{color:#8b95a7;font:13px system-ui}.card{padding:16px 0;border-bottom:1px solid #1f2937}
.card h2{margin:0 0 4px;font-size:20px}.tag{background:#1b2333;border-radius:9px;padding:1px 8px;margin-right:4px;font:12px system-ui}
.draft{color:#fbbf24;border:1px solid #fbbf24;border-radius:6px;padding:0 6px;font:11px system-ui}footer{text-align:center;padding:30px}"""


def front(text):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        v = v.strip()
        try:
            meta[k.strip()] = json.loads(v)
        except Exception:
            meta[k.strip()] = v
    return meta, m.group(2)


def page(title, body, desc="", canonical=""):
    c = f'<link rel="canonical" href="{html.escape(canonical)}">' if canonical else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">{c}<style>{CSS}</style></head><body>
<header><div><a href="/" style="color:#e5e7eb;text-decoration:none">{html.escape(NAME)}</a></div></header><main>{body}</main>
<footer>AI-assisted drafts, reviewed before publishing. Every post lists its original sources.</footer></body></html>"""


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    posts = []
    for f in sorted((ROOT / "content" / "posts").glob("*.md"), reverse=True):
        meta, body = front(f.read_text())
        if meta.get("draft") in (True, "true") and not DRAFTS:
            continue
        slug = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", f.stem)
        meta.update(slug=slug, html=markdown.markdown(body, extensions=["extra", "sane_lists"]))
        posts.append(meta)
    posts.sort(key=lambda p: str(p.get("date", "")), reverse=True)
    for p in posts:
        d = OUT / "posts" / p["slug"]
        d.mkdir(parents=True, exist_ok=True)
        tags = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in p.get("tags", []))
        flag = ' <span class="draft">DRAFT</span>' if p.get("draft") in (True, "true") else ""
        body = f'<h1>{html.escape(p["title"])}{flag}</h1><p class="meta">{str(p.get("date", ""))[:10]} · {tags}</p>{p["html"]}'
        (d / "index.html").write_text(page(p["title"] + f" · {NAME}", body, p.get("description", ""), f"{SITE}/posts/{p['slug']}/" if SITE else ""))
    cards = "".join(f'<div class="card"><h2><a href="/posts/{p["slug"]}/">{html.escape(p["title"])}</a></h2><div class="meta">{str(p.get("date",""))[:10]}</div><div>{html.escape(p.get("description",""))}</div></div>' for p in posts)
    OUT.mkdir(exist_ok=True)
    (OUT / "index.html").write_text(page(NAME, f"<h1>{html.escape(NAME)}</h1>{cards or '<p>No posts yet.</p>'}", "Daily AI news and analysis"))
    items = "".join(f"<item><title>{html.escape(p['title'])}</title><link>{SITE}/posts/{p['slug']}/</link><description>{html.escape(p.get('description',''))}</description><pubDate>{p.get('date','')}</pubDate></item>" for p in posts[:30])
    (OUT / "rss.xml").write_text(f'<?xml version="1.0"?><rss version="2.0"><channel><title>{html.escape(NAME)}</title><link>{SITE}/</link><description>AI news</description>{items}</channel></rss>')
    urls = "".join(f"<url><loc>{SITE}/posts/{p['slug']}/</loc></url>" for p in posts)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{SITE}/</loc></url>{urls}</urlset>')
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    print(f"built {len(posts)} posts ({'with' if DRAFTS else 'without'} drafts) -> {OUT}")


if __name__ == "__main__":
    main()
