#!/usr/bin/env python3
"""Prints `done=true|false` (for $GITHUB_OUTPUT): the article exists, is non-empty, is not `status: rewrite`,
and (update mode) differs from the previous live file."""
import argparse, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import parse_front_matter  # noqa: E402


def is_done(article, update=False, previous=None):
    p = Path(article)
    if not p.exists() or not p.read_text().strip():
        return False
    if parse_front_matter(p.read_text()).get("status") == "rewrite":
        return False
    if update and previous and Path(previous).exists() and Path(previous).read_text() == p.read_text():
        return False
    return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--article", required=True), ap.add_argument("--update", default=""), ap.add_argument("--previous")
    a = ap.parse_args()
    print("done=" + ("true" if is_done(a.article, a.update == "1", a.previous) else "false"))
