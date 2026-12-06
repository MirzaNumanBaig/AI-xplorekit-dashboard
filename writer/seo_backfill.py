#!/usr/bin/env python3
"""Apply the on-page SEO pass to EXISTING posts (internal links, nofollow source links, schema, slug fields).

  python writer/seo_backfill.py <posts_dir> [--site-url https://example.com] [--write]

Dry run by default (prints what would change). Idempotent: posts that already have `jsonld` are skipped.
"""
import argparse, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import seo  # noqa: E402
from write_posts import read_post, yaml_str, load_legacy, LANG_NAMES  # noqa: E402

SRC = re.compile(r"^- \[([^\]]+)\]\((https?://[^)\s]+)\)(?: \(([^)]+)\))?\s*$", re.M)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir"); ap.add_argument("--site-url", default=""); ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    files = sorted(Path(a.dir).glob("*.md"))
    legacy = load_legacy(a.site_url)  # the live site's story / category addresses (empty if unreachable)
    posts = []
    for f in files:
        r = read_post(f)
        fm = r["fm"]
        posts.append(dict(file=f.name, title=fm.get("title", ""), seo_title=fm.get("seo_title", ""), focus_keyword=fm.get("focus_keyword", ""), address=fm.get("address", ""),
                          category_slug=fm.get("category_slug", ""), tags=fm.get("tags") or [], category=fm.get("category", ""), status=r["status"]))
    changed = 0
    for f in files:
        txt = f.read_text()
        m = re.match(r"---\n(.*?)\n---\n?", txt, re.S)
        if not m or "\njsonld:" in txt:
            continue
        r = read_post(f); fm = r["fm"]
        head, rest = m.group(1), txt[m.end():]
        main_, _, srcsec = rest.partition("\n## Sources")
        rev = {v: k for k, v in LANG_NAMES.items()}
        srcs = [dict(name=n, url=u, lang=rev.get(l, "en")) for n, u, l in SRC.findall(srcsec)]
        rel = seo.related_posts(posts, fm.get("title", ""), fm.get("tags") or [], fm.get("category", ""), a.site_url, skip_file=f.name, legacy=legacy)
        body = seo.clean_links(main_, {x["url"] for x in rel})
        have = {x["url"] for x in rel if x["url"] in body}
        body = seo.link_sources(body, srcs)
        body = body.rstrip() + (seo.related_block(rel[:3]) if len(have) < 1 and "## Related reading" not in body else "")
        refs = seo.sources_block(srcs, LANG_NAMES) if srcs else ("\n## Sources" + srcsec)
        extra = [f"slug: {yaml_str(f.stem.lower())}", f"category_slug: {yaml_str(seo.category_slug(fm.get('category', '')))}",
                 f"jsonld: {yaml_str(seo.jsonld(fm, body, a.site_url, f.name, srcs, legacy=legacy))}"]
        new = "---\n" + head + "\n" + "\n".join(extra) + "\n---\n" + body + "\n" + refs
        changed += 1
        print(("write " if a.write else "would write ") + f.name, f"({len(rel)} related, {len(srcs)} sources)")
        if a.write:
            f.write_text(new)
    print(f"{changed} of {len(files)} posts {'updated' if a.write else 'need the SEO pass'}")


if __name__ == "__main__":
    main()
