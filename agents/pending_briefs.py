#!/usr/bin/env python3
"""Print the writer queue as JSON (for a GitHub Actions matrix).

New articles: briefs in the latest `article_batches_back` batches that have no articles/<batch>-<topic>.md yet
(ANY status counts as done, so nothing is written twice), that pass the outlet gate, capped at `max_articles_per_run`.
Updates (only when config updates.enabled): live articles whose brief gained outlets since they were written.

Usage: pending_briefs.py [--config config.json] [--briefs briefs] [--articles articles] [--matrix] [--github-output]
"""
import argparse, datetime as dt, json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_config, parse_front_matter, read_json  # noqa: E402
from outlets import best_story_count, brief_outlets, qualifies  # noqa: E402


def _parse_dt(v):
    try:
        d = dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None


def _item(brief_path, batch, topic, brief, update=False):
    sources = [o.get("url") for s in brief.get("stories", []) for o in s.get("outlets", []) if isinstance(o, dict) and o.get("url")]
    return dict(brief=str(brief_path), article=f"articles/{batch}-{topic}.md", batch=batch, topic=topic, sources=sources,
                links=brief.get("links", []), wp_status=brief.get("wp_status", "draft"), update="1" if update else "")


def build_queue(cfg, briefs_dir, articles_dir, now=None, log=lambda *a: None):
    now = now or dt.datetime.now(dt.timezone.utc)
    briefs_dir, articles_dir = Path(briefs_dir), Path(articles_dir)
    batches = sorted((d for d in briefs_dir.iterdir() if d.is_dir()), key=lambda d: d.name, reverse=True) if briefs_dir.is_dir() else []
    batches = batches[: max(0, int(cfg["article_batches_back"]))]
    new, updates, waiting = [], [], []
    upd = cfg.get("updates", {})
    for bdir in batches:
        for bf in sorted(bdir.glob("*.json")):
            brief = read_json(bf)
            if not isinstance(brief, dict):
                log(f"skip unreadable brief {bf}")
                continue
            batch, topic = bdir.name, bf.stem
            art = articles_dir / f"{batch}-{topic}.md"
            if not art.exists():
                if qualifies(brief, cfg["min_outlets"], cfg["single_source_ok"]):
                    new.append(_item(bf, batch, topic, brief))
                else:
                    waiting.append(f"{batch}/{topic} (best story has {best_story_count(brief)} outlet(s), need {cfg['min_outlets']})")
                continue
            if not upd.get("enabled"):
                continue
            fm = parse_front_matter(art.read_text())
            if fm.get("status") != "sent":
                continue
            n_old, done_updates = fm.get("outlets_n"), fm.get("updates", 0)
            when = _parse_dt(fm.get("published_at") or fm.get("date"))
            if not isinstance(n_old, int) or not isinstance(done_updates, int) or when is None:
                continue
            if done_updates >= int(upd["max_per_article"]):
                continue
            if (now - when).total_seconds() > float(upd["max_age_hours"]) * 3600:
                continue
            if len(brief_outlets(brief)) >= n_old + int(upd["min_new_outlets"]):
                updates.append(_item(bf, batch, topic, brief, update=True))
    new = new[: max(0, int(cfg["max_articles_per_run"]))]
    updates = updates[: max(0, int(upd.get("max_per_run", 0)))] if upd.get("enabled") else []
    for w in waiting:
        log("waiting (gate):", w)
    return new + updates


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config"), ap.add_argument("--briefs", default=str(ROOT / "briefs")), ap.add_argument("--articles", default=str(ROOT / "articles"))
    ap.add_argument("--matrix", action="store_true", help='print {"include": [...]} instead of a bare list')
    ap.add_argument("--github-output", action="store_true", help="also write matrix= and count= to $GITHUB_OUTPUT")
    a = ap.parse_args()
    items = build_queue(load_config(a.config), a.briefs, a.articles, log=lambda *x: print(*x, file=sys.stderr))
    out = {"include": items} if a.matrix else items
    print(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    if a.github_output and os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"matrix={json.dumps({'include': items}, ensure_ascii=False, separators=(',', ':'))}\ncount={len(items)}\n")
    print(f"queue: {len(items)} item(s)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
