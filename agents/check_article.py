#!/usr/bin/env python3
"""Warnings-only linter for a written article (always exits 0). Emits GitHub `::warning::` lines."""
import argparse, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_config, parse_front_matter, split_front_matter, word_count  # noqa: E402


def check(path, cfg=None):
    text = Path(path).read_text()
    fm, body = parse_front_matter(text), split_front_matter(text)[1]
    if fm.get("status") == "skipped":
        return [] if fm.get("skip_reason") else ["status: skipped but skip_reason is missing"]
    w = []
    for k in ("title", "description", "slug", "focus_keyword", "category", "status"):
        if not fm.get(k):
            w.append(f"missing front-matter field: {k}")
    if fm.get("status") == "approved":
        w.append("status is 'approved' - the writer must never approve")
    n = word_count(body)
    if not 600 <= n <= 800:
        w.append(f"word count {n} (target 600-800)")
    kw = str(fm.get("focus_keyword", "")).lower()
    if kw:
        paras = [p for p in re.split(r"\n\s*\n", body.strip()) if p.strip() and not p.lstrip().startswith(("#", "*Updated"))]
        for label, hay in (("title", fm.get("title", "")), ("description", fm.get("description", "")),
                           ("first paragraph", paras[0] if paras else ""), ("a heading", " ".join(re.findall(r"^#{2,3}\s+(.*)$", body, re.M))),
                           ("slug", str(fm.get("slug", "")).replace("-", " "))):
            if kw not in str(hay).lower().replace("-", " "):
                w.append(f"focus keyword '{kw}' missing from {label}")
    d = len(str(fm.get("description", "")))
    if d and not 70 <= d <= 160:
        w.append(f"description length {d} (aim 70-160)")
    if len(str(fm.get("title", ""))) > 65:
        w.append("title longer than 65 characters")
    domain = ((cfg or load_config()).get("site", {}) or {}).get("domain", "")
    links = re.findall(r"(?<!!)\[[^\]]+\]\(([^)\s]+)\)", body)
    internal = [l for l in links if l.startswith(("/", "#")) or (domain and domain in l)]
    if not internal:
        w.append("no internal links")
    return w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("article")
    a = ap.parse_args()
    try:
        for m in check(a.article):
            print(f"::warning file={a.article}::{m}")
    except Exception as e:  # noqa
        print(f"check_article: ignored error {type(e).__name__}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
