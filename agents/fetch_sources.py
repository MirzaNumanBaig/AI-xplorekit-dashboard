#!/usr/bin/env python3
"""Download the readable text behind a brief into work/<batch>-<topic>/sources.md.

Honest client (own User-Agent, honours robots.txt). It never tries to get around logins, paywalls, cookie walls or captchas:
such pages are simply rejected as "not readable". Per story it tries up to 5 outlets until 2 are readable.
Usage: fetch_sources.py --brief briefs/<batch>/<topic>.json --out work/<batch>-<topic>
"""
import argparse, re, sys, time, urllib.request, urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import read_json  # noqa: E402

UA = "AI-xplorekit-writer/1.0 (+article research; honours robots.txt)"
MAX_BYTES, PER_SOURCE_CHARS = 2_000_000, 6000
MIN_CHARS, MIN_PARAS = 700, 4
BAD_PATH = re.compile(r"/(videos?|watch|gallery|galleries|photos?|slideshows?|live-?blog|podcasts?)(/|$|\?)", re.I)
WALL = re.compile(r"(we use cookies|accept all cookies|cookie settings|enable javascript|enable cookies|subscribe to continue|sign in to continue|create a free account to read)", re.I)
_SKIP = {"script", "style", "noscript", "nav", "header", "footer", "aside", "form", "svg", "template", "iframe", "button", "figure"}


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip, self.in_article, self.in_p = 0, 0, False
        self.cur, self.art, self.all, self.title, self.og_type = [], [], [], "", ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and a.get("property") == "og:type":
            self.og_type = (a.get("content") or "").lower()
        if tag == "meta" and a.get("property") == "og:title" and not self.title:
            self.title = a.get("content") or ""
        if tag in _SKIP:
            self.skip += 1
        elif tag in ("article", "main"):
            self.in_article += 1
        elif tag == "p" and not self.skip:
            self.in_p, self.cur = True, []

    def handle_endtag(self, tag):
        if tag in _SKIP and self.skip:
            self.skip -= 1
        elif tag in ("article", "main") and self.in_article:
            self.in_article -= 1
        elif tag == "p" and self.in_p:
            t = re.sub(r"\s+", " ", "".join(self.cur)).strip()
            self.in_p = False
            if len(t) >= 40:
                self.all.append(t)
                if self.in_article:
                    self.art.append(t)

    def handle_data(self, data):
        if self.in_p and not self.skip:
            self.cur.append(data)


def extract(html, url=""):
    """-> (title, text) when the page is a readable article, else (None, reason)."""
    if BAD_PATH.search(urlparse(url).path + "/"):
        return None, "video/gallery url"
    p = _Text()
    try:
        p.feed(html)
    except Exception:
        return None, "unparseable html"
    if p.og_type.startswith("video"):
        return None, "video page"
    paras = p.art if len(" ".join(p.art)) >= MIN_CHARS else p.all
    text = "\n\n".join(paras)
    if WALL.search(html[:200000]) and len(text) < 2500:
        return None, "cookie/consent/login wall"
    if len(paras) < MIN_PARAS or len(text) < MIN_CHARS:
        return None, "too little article text"
    return p.title.strip(), text[:PER_SOURCE_CHARS]


def fetch(url, timeout=20):
    pu = urlparse(url)
    try:
        rp = urllib.robotparser.RobotFileParser(f"{pu.scheme}://{pu.netloc}/robots.txt")
        rp.read()
        if not rp.can_fetch(UA, url):
            return None, "disallowed by robots.txt"
    except Exception:
        pass
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if "html" not in (r.headers.get("Content-Type") or "").lower():
                return None, "not html"
            return r.read(MAX_BYTES).decode(r.headers.get_content_charset() or "utf-8", "replace"), ""
    except Exception as e:  # noqa
        return None, f"fetch failed: {type(e).__name__}"


def run(brief, getter=fetch, delay=1.0):
    blocks, total, tried_log = [], 0, []
    for si, story in enumerate(brief.get("stories", []), 1):
        outs = [o for o in story.get("outlets", []) if isinstance(o, dict) and o.get("url")]
        total += len(outs)
        got = 0
        for o in outs[:5]:
            if got >= 2:
                break
            html, why = getter(o["url"])
            res = extract(html, o["url"]) if html else (None, why)
            if res[0] is None:
                tried_log.append(f"- story {si}: {o.get('name', o['url'])}: rejected ({res[1]})")
            else:
                got += 1
                blocks.append(f"## Story {si} · {o.get('name', '')}: {res[0]}\nURL: {o['url']}\n\n{res[1]}\n")
            time.sleep(delay)
    head = f"Readable sources: {len(blocks)} of {total}\n"
    if not blocks:
        head += "NO readable source text. Do not guess: write status: skipped with a skip_reason.\n"
    if tried_log:
        head += "\nRejected pages:\n" + "\n".join(tried_log) + "\n"
    return head + "\n" + "\n".join(blocks), len(blocks)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", required=True), ap.add_argument("--out", required=True)
    a = ap.parse_args()
    brief = read_json(a.brief, {})
    text, n = run(brief)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "sources.md").write_text(text)
    print(f"readable sources: {n}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
