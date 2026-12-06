#!/usr/bin/env python3
"""Append tokens / turns / seconds / cost of one writer run to data/claude_usage.json. Never fails the job.
Reads the `execution_file` output of anthropics/claude-code-action (a JSON list of messages; the last `result` has the totals).
Account is recorded as a LABEL only (writer-1/2/3), never a token.
"""
import argparse, datetime as dt, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, read_json  # noqa: E402


def summarize(execution_file):
    data = read_json(execution_file, None)
    msgs = data if isinstance(data, list) else ([data] if isinstance(data, dict) else [])
    res = next((m for m in reversed(msgs) if isinstance(m, dict) and m.get("type") == "result"), {})
    u = res.get("usage", {}) or {}
    return dict(turns=res.get("num_turns"), seconds=round((res.get("duration_ms") or 0) / 1000, 1), cost_usd=res.get("total_cost_usd"),
                input_tokens=u.get("input_tokens"), output_tokens=u.get("output_tokens"),
                cache_read_tokens=u.get("cache_read_input_tokens"), cache_creation_tokens=u.get("cache_creation_input_tokens"))


def record(article, writer, execution_file, out, update=False, now=None):
    out = Path(out)
    db = read_json(out, {"entries": []})
    if not isinstance(db, dict) or not isinstance(db.get("entries"), list):
        db = {"entries": []}
    row = dict(at=(now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"), article=article, writer=writer, update=bool(update))
    row.update(summarize(execution_file) if execution_file else {})
    db["entries"].append(row)
    db["entries"] = db["entries"][-2000:]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(db, indent=1))
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--article", required=True), ap.add_argument("--writer", default="none"), ap.add_argument("--execution-file", default="")
    ap.add_argument("--update", default=""), ap.add_argument("--out", default=str(ROOT / "data" / "claude_usage.json"))
    a = ap.parse_args()
    try:
        print("usage:", json.dumps(record(a.article, a.writer, a.execution_file, a.out, update=a.update == "1")), file=sys.stderr)
    except Exception as e:  # noqa
        print("record_usage: ignored error", type(e).__name__, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
