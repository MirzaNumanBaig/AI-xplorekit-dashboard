"""Shared helpers for the article-writer scripts (stdlib only)."""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DEFAULTS = {
    "article_batches_back": 2,
    "max_articles_per_run": 50,
    "min_outlets": 2,
    "single_source_ok": [],
    "updates": {"enabled": False, "max_age_hours": 24, "min_new_outlets": 2, "max_per_run": 3, "max_per_article": 1},
    "site": {"domain": "", "categories": [], "tags": []},
}


def load_config(path=None):
    cfg = json.loads(json.dumps(DEFAULTS))
    p = Path(path) if path else ROOT / "config.json"
    try:
        user = json.loads(p.read_text())
    except Exception:
        user = {}
    for k, v in user.items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    return cfg


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text())
    except Exception:
        return default


# ---- minimal front-matter handling (flat `key: value` lines; values are plain, "json-quoted", ints or JSON lists) ----

_FM = re.compile(r"\A---[ \t]*\n(.*?\n)---[ \t]*(?:\n|\Z)", re.S)


def split_front_matter(text):
    m = _FM.match(text)
    if not m:
        return None, text
    return m.group(1), text[m.end():]


def _parse_value(v):
    v = v.strip()
    if v == "" or v in ("null", "~"):
        return "" if v == "" else None
    if v[0] == '"':
        try:
            return json.loads(v)
        except Exception:
            return v.strip('"')
    if v[0] == "'" and v[-1] == "'" and len(v) >= 2:
        return v[1:-1].replace("''", "'")
    if v[0] in "[{":
        try:
            return json.loads(v)
        except Exception:
            return v
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if v in ("true", "false"):
        return v == "true"
    return v


def parse_front_matter(text):
    fm, _ = split_front_matter(text)
    out = {}
    for line in (fm or "").splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_\-]*):(?:[ \t]+(.*))?$", line)
        if m:
            out[m.group(1)] = _parse_value(m.group(2) or "")
    return out


_PLAIN = re.compile(r"^[A-Za-z][A-Za-z0-9_ ./-]*$")
_DATEISH = re.compile(r"^\d{4}-\d{2}-\d{2}(T[\d:.]+Z?)?$")


def fmt_value(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "null"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False)
    s = str(v)
    if (_PLAIN.match(s) and s.lower() not in ("true", "false", "null", "yes", "no", "on", "off") and not s.endswith(" ")) or _DATEISH.match(s):
        return s
    return json.dumps(s, ensure_ascii=False)


def set_fields(text, fields):
    """Replace (or append) front-matter keys, leaving every other line untouched. Creates a block if there is none."""
    fm, body = split_front_matter(text)
    if fm is None:
        fm, body = "", text
    lines = fm.splitlines()
    for k, v in fields.items():
        new = f"{k}: {fmt_value(v)}"
        for i, line in enumerate(lines):
            if re.match(rf"^{re.escape(k)}:(\s|$)", line):
                lines[i] = new
                break
        else:
            lines.append(new)
    return "---\n" + "\n".join(lines) + "\n---\n" + body


def word_count(body):
    body = re.sub(r"```.*?```", " ", body, flags=re.S)
    body = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", body)
    return len(re.findall(r"[A-Za-z0-9À-ɏ][\w'’\-]*", body))
