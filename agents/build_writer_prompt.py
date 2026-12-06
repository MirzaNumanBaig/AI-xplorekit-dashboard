#!/usr/bin/env python3
"""Build ONE self-contained writer prompt on stdout (the token saver: the agent never has to read files).

Order: preamble, prompts/article.md, skills, site terms, subject profile, brief, link menu, sources, FINAL CHECKLIST.
The whole prompt is capped (default 120 KB; GitHub env vars max out at 128 KB): the TAIL OF THE SOURCES is cut, never the checklist.
Usage: build_writer_prompt.py --brief B.json --sources work/x/sources.md --article articles/x.md [--web] [--update --previous work/previous-article.md]
"""
import argparse, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_config, read_json, split_front_matter  # noqa: E402

CAP_BYTES = 120_000


def _b(s):
    return len(s.encode("utf-8"))


def _cut(s, nbytes):
    return s.encode("utf-8")[: max(0, nbytes)].decode("utf-8", "ignore")


def skills_text(root):
    parts = []
    for p in sorted((root / ".claude" / "skills").glob("*/SKILL.md")):
        _, body = split_front_matter(p.read_text())
        parts.append(f"### Skill: {p.parent.name}\n{body.strip()}\n")
    return "\n".join(parts)


def link_menu(brief, extra):
    items = list(brief.get("links", [])) + list(extra or [])
    lines = []
    for it in items:
        if isinstance(it, dict):
            lines.append(f"- [{it.get('title') or it.get('anchor') or it.get('url')}]({it.get('url')})")
        else:
            lines.append(f"- {it}")
    return "\n".join(dict.fromkeys(lines))


def build(a, cfg, root=ROOT, cap=CAP_BYTES):
    brief = read_json(a.brief, {})
    article = a.article
    pre = ["Everything you need is in this message. Do NOT read other files" + (" (except the previous article named below)" if a.update else "") +
           f". Write the finished article with ONE Write call to `{article}`, then stop. Do not approve or publish anything; never set status: approved."]
    if a.web:
        pre.append("Only 1 readable source was found. You may use WebSearch/WebFetch at most 3 calls in total to find ONE more reliable source; "
                   "if you cannot, write status: skipped with a one-line skip_reason.")
    if a.update:
        pre.append(f"UPDATE MODE: this story is already live. Read `{a.previous}` first. Keep its slug and focus keyword. Add ONLY new verified facts from "
                   "the sources below, and add a line `*Updated <date>: <what is new>*` directly under the summary. Write the full updated article with "
                   "`status: pending`. If nothing is new, write `status: skipped` with a skip_reason instead.")
    house = (root / "prompts" / "article.md").read_text() if (root / "prompts" / "article.md").exists() else ""
    site = cfg.get("site", {})
    terms = ("Categories (use exactly one of these names): " + ", ".join(site.get("categories", [])) + "\n" if site.get("categories") else "") + \
            ("Tags (prefer these names): " + ", ".join(site.get("tags", [])) + "\n" if site.get("tags") else "")
    prof = ""
    subj = re.sub(r"[^A-Za-z0-9_\-]", "", str(brief.get("subject", "")))
    if subj and (root / "profiles" / f"{subj}.md").exists():
        prof = (root / "profiles" / f"{subj}.md").read_text().strip()
    extra_links = read_json(a.links, []) if a.links else []
    head = "\n\n".join(x for x in [
        "\n".join(pre), "# HOUSE INSTRUCTIONS\n" + house.strip(), "# STYLE SKILLS\n" + skills_text(root).strip(),
        "# SITE TERMS\n" + terms.strip() if terms else "", "# SUBJECT PROFILE\n" + prof if prof else "",
        "# BRIEF\n```json\n" + json.dumps(brief, ensure_ascii=False, indent=1) + "\n```",
        "# LINK MENU (use only these; never invent URLs)\n" + (link_menu(brief, extra_links) or "(none)")] if x.strip())
    kw = brief.get("focus_keyword", "<focus keyword from the brief>")
    check = ("# FINAL CHECKLIST (verify before your single Write call)\n"
             f"- Focus keyword \"{kw}\" appears in: the title, the meta description, the first paragraph, at least one heading, and the slug.\n"
             "- 600-800 words of body text.\n- Internal links from the LINK MENU included (only those); no invented URLs or facts.\n"
             "- Front matter complete (title, description, slug, focus_keyword, category, tags, status: pending, date).\n"
             "- If the sources contain no real news: `status: skipped` + one-line `skip_reason`. Never `status: approved`.\n"
             f"- Exactly ONE Write call, to `{article}`. Then stop.\n")
    src = Path(a.sources).read_text() if a.sources and Path(a.sources).exists() else "Readable sources: 0 of 0\n"
    fixed = _b(head) + _b(check) + _b("\n\n# SOURCES\n\n\n\n") + 200
    room = cap - fixed
    if room < 0:
        print(f"warning: prompt without sources already {-room} bytes over the cap", file=sys.stderr)
    if _b(src) > max(room, 0):
        src = _cut(src, max(room, 0) - 60).rstrip() + "\n\n[... remaining source text cut to fit the size limit ...]"
        print("warning: source text truncated to fit the prompt cap", file=sys.stderr)
    return head + "\n\n# SOURCES\n" + src.strip() + "\n\n" + check


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", required=True), ap.add_argument("--sources"), ap.add_argument("--article", required=True)
    ap.add_argument("--links", help="optional JSON file from link_candidates.py"), ap.add_argument("--config")
    ap.add_argument("--web", action="store_true"), ap.add_argument("--update", action="store_true")
    ap.add_argument("--previous", default="work/previous-article.md")
    a = ap.parse_args()
    sys.stdout.write(build(a, load_config(a.config)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
