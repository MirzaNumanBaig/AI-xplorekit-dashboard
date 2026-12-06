#!/usr/bin/env python3
"""After the writer: stamp `outlets_n` (+ `date` if missing) into the article. Never fails the job.

With --previous (update mode): restore the platform fields (id, link, image, embed, ...) and the permalink from the live
file, set status: sent, update_pending: 1, updates: +1. If the writer skipped, wrote nothing, or anything goes wrong, the
previous file is restored unchanged so an update can never create a duplicate post.
"""
import argparse, datetime as dt, shutil, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import parse_front_matter, read_json, set_fields  # noqa: E402
from outlets import brief_outlets  # noqa: E402

KEEP_FROM_PREVIOUS = ("id", "link", "image", "image_id", "embed", "slug", "focus_keyword", "date", "published_at", "wp_status", "category", "categories", "tags")


def stamp(article, brief_path, previous=None, now=None):
    article, previous = Path(article), (Path(previous) if previous else None)
    brief = read_json(brief_path, {}) or {}
    n = len(brief_outlets(brief))
    now_s = (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")

    if previous is not None:
        prev_text = previous.read_text()
        try:
            new_text = article.read_text() if article.exists() else ""
            new_fm = parse_front_matter(new_text)
            if not new_text.strip() or new_fm.get("status") != "pending":   # skipped / empty / rewrite / anything odd
                article.write_text(prev_text)
                return "restored (writer skipped or produced nothing)"
            prev_fm = parse_front_matter(prev_text)
            fields = {k: prev_fm[k] for k in KEEP_FROM_PREVIOUS if k in prev_fm}
            fields.update(status="sent", update_pending=1, updates=int(prev_fm.get("updates", 0) or 0) + 1, outlets_n=n)
            article.write_text(set_fields(new_text, fields))
            return "updated"
        except Exception as e:  # noqa
            article.write_text(prev_text)
            return f"restored (error: {type(e).__name__})"

    if not article.exists():
        return "no article"
    text = article.read_text()
    fields = {"outlets_n": n}
    if not parse_front_matter(text).get("date"):
        fields["date"] = now_s
    article.write_text(set_fields(text, fields))
    return "stamped"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--article", required=True), ap.add_argument("--brief", required=True), ap.add_argument("--previous")
    a = ap.parse_args()
    try:
        print("stamp_article:", stamp(a.article, a.brief, a.previous), file=sys.stderr)
    except Exception as e:  # noqa - never fail the job
        print("stamp_article: ignored error", type(e).__name__, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
