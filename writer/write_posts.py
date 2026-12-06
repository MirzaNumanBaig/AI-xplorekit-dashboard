#!/usr/bin/env python3
"""AI-xplorekit blog writer.

Reads docs/data/feed.json + meta.json, picks the top stories (any language), asks Claude to write ORIGINAL English
blog drafts that cite their sources, and writes markdown files into OUT_DIR (normally the website repo checked out
by the workflow). Authentication uses Claude Code OAuth tokens (not API keys) from a pool of accounts.

Env:
  CLAUDE_TOKENS            tokens separated by newline/comma/space   (or CLAUDE_TOKEN_1 .. CLAUDE_TOKEN_9)
  MAX_POSTS=3              posts per run
  PUBLISH_MODE=draft       draft | publish   (draft => front-matter `draft: true`)
  OUT_DIR=blog/posts       where markdown files go
  CLAUDE_MODEL=sonnet      model alias passed to `claude --model`
  CLAUDE_BIN=claude        CLI binary (override for tests)
  TARGET_CONFIGURED=0/1, TARGET_LABEL, SITE_URL   only shown on the dashboard
"""
import datetime as dt, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import images as imgs  # noqa: E402
import seo  # noqa: E402

DATA = ROOT / "docs" / "data"
NOW = dt.datetime.now(dt.timezone.utc)
LANG_NAMES = dict(en="English", zh="Chinese", de="German", fr="French", ja="Japanese", ko="Korean", ru="Russian", pt="Portuguese", es="Spanish")


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def categories():
    try:
        return [c["title"] for c in json.loads((Path(__file__).parent / "categories.json").read_text())["categories"]]
    except Exception:
        return []


def load(name, default):
    try:
        return json.loads((DATA / name).read_text())
    except Exception:
        return default


def save_json(name, obj):
    """Atomic write so a crash never leaves a half-written file that breaks the dashboard."""
    tmp = DATA / (name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1))
    os.replace(tmp, DATA / name)


def get_tokens():
    raw = [os.environ.get("CLAUDE_TOKENS", "")] + [os.environ.get(f"CLAUDE_TOKEN_{i}", "") for i in range(1, 10)]
    toks = []
    for r in raw:
        for t in re.split(r"[\s,]+", r.strip()):
            if t and t not in toks:
                toks.append(t)
    return toks


class Pool:
    """Round-robin over accounts; an account that errors (limit/auth) cools down for the rest of the run."""
    def __init__(self, tokens):
        self.tokens, self.cool, self.i = tokens, set(), 0
        self.used = {}

    def label(self, idx):
        return f"account-{idx + 1}"

    def ask(self, prompt, model, binary):
        if not self.tokens:
            raise RuntimeError("no Claude tokens configured")
        errors = []
        for _ in range(len(self.tokens)):
            idx = self.i % len(self.tokens)
            self.i += 1
            if idx in self.cool:
                continue
            env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "CLAUDE_TOKENS") and not k.startswith("CLAUDE_TOKEN_")}
            env["CLAUDE_CODE_OAUTH_TOKEN"] = self.tokens[idx]
            # Source text is untrusted web content: no tools, no session files, empty cwd (so no repo instructions load),
            # prompt via stdin (no argv size limit, not visible in `ps`).
            cmd = [binary, "-p", "--model", model, "--output-format", "json", "--tools", "", "--no-session-persistence"]
            r = None
            for attempt in (1, 2):  # a timeout / network blip is retried once on the same account before giving up on it
                try:
                    with tempfile.TemporaryDirectory() as cwd:
                        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=420, env=env, cwd=cwd)
                    break
                except Exception as e:  # noqa
                    r = None
                    if attempt == 2:
                        errors.append(f"{self.label(idx)}: {type(e).__name__}")
                    else:
                        time.sleep(10)
            if r is None:
                self.cool.add(idx)
                continue
            raw = (r.stdout or "").strip()
            out, usage, is_err = raw, {}, False
            try:  # `--output-format json`: {"result": text, "usage": {...}, "total_cost_usd": ..., "num_turns": ...}
                j = json.loads(raw)
                u = j.get("usage") or {}
                out, is_err = (j.get("result") or "").strip(), bool(j.get("is_error"))
                usage = dict(turns=j.get("num_turns"), seconds=round((j.get("duration_ms") or 0) / 1000, 1), cost_usd=j.get("total_cost_usd"),
                             input_tokens=u.get("input_tokens"), output_tokens=u.get("output_tokens"),
                             cache_read_tokens=u.get("cache_read_input_tokens"), cache_creation_tokens=u.get("cache_creation_input_tokens"))
            except Exception:  # plain text (older CLI / test stub)
                pass
            if r.returncode == 0 and not is_err and len(out) > 200:
                self.used[self.label(idx)] = self.used.get(self.label(idx), 0) + 1
                return out, self.label(idx), usage
            msg = self.scrub((r.stderr or out)[:160])
            errors.append(f"{self.label(idx)}: {msg}")
            self.cool.add(idx)  # rate limit / auth / empty -> try next account
        raise RuntimeError("; ".join(errors) or "all accounts cooling down")

    def scrub(self, s):
        for t in self.tokens:
            s = s.replace(t, "***")
        return re.sub(r"sk-ant-[A-Za-z0-9_\-]+", "***", s)


def _usage_row(title, file, calls, ok):
    def tot(k):
        v = [c.get(k) for c in calls if isinstance(c.get(k), (int, float))]
        return round(sum(v), 4) if v else None
    return dict(at=NOW.isoformat(), title=title[:120], file=file, ok=ok, attempts=len(calls), account=(calls[-1]["account"] if calls else ""),
                turns=tot("turns"), seconds=tot("seconds"), cost_usd=tot("cost_usd"), input_tokens=tot("input_tokens"), output_tokens=tot("output_tokens"),
                cache_read_tokens=tot("cache_read_tokens"), cache_creation_tokens=tot("cache_creation_tokens"))


def save_usage(rows, image_rows=()):
    db = load("usage.json", {"entries": [], "images": []})
    db["entries"] = (db.get("entries", []) + rows)[-3000:]
    db["images"] = (db.get("images", []) + list(image_rows))[-1000:]
    save_json("usage.json", db)


def load_legacy(site_url):
    """The live site's own list of where every story and category lives now ({"stories": {file stem: path}, "categories": {slug: path}}).
    Stories are served at /<category>/<address>, so the site is the one source that always knows the final, collision-free address.
    Empty (and harmless) when the site is unreachable: links are then built from each post's own `address:` and category."""
    if not site_url:
        return {}
    try:
        req = urllib.request.Request(site_url.rstrip("/") + "/legacy-urls.json", headers={"User-Agent": "AI-xplorekit-dashboard/1.0 (link map)"})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read().decode("utf-8"))
        return d if isinstance(d, dict) and isinstance(d.get("stories"), dict) else {}
    except Exception as e:  # noqa
        log("link map unavailable:", type(e).__name__)
        return {}


def post_url(site_url, post, legacy=None):
    """Public link of one post: /<category>/<address> (never the old /p/<file>). `post` is an index record or a front-matter dict."""
    return seo.story_url(site_url, post, post.get("file") or "", legacy) if site_url and post.get("file") else ""


def check_live(posts, site_url, limit=40, legacy=None):
    """Free check: is each post's public page reachable (HTTP 200)? Draft posts are hidden by the site, so they 404 until published."""
    now = NOW.isoformat()
    for p in posts[:limit]:
        p["url"] = post_url(site_url, p, legacy)
        if not p["url"]:
            continue
        try:
            req = urllib.request.Request(p["url"], headers={"User-Agent": "AI-xplorekit-dashboard/1.0 (status check)"})
            with urllib.request.urlopen(req, timeout=15) as r:
                p["live"] = r.status == 200
        except Exception:
            p["live"] = False
        p["checked"] = now


def taken_addresses(out_dir, legacy=None):
    """Story addresses (the end of a link) already in use on the site, plus category addresses, so a new story never reuses one.
    Addresses are unique across the whole site: the older story keeps the plain one."""
    used = {str(v).rstrip("/").rsplit("/", 1)[-1] for v in ((legacy or {}).get("stories") or {}).values()}
    used |= set((legacy or {}).get("categories") or {})
    for f in Path(out_dir).glob("*.md"):
        try:
            used.add(seo.post_address(read_post(f)["fm"]))
        except Exception:  # noqa
            pass
    return used


def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    if len(s) > 70:  # cut at a word boundary, never mid-word, and never end on a dangling filler word
        cut = s[:70] if s[70] == "-" else s[:70].rsplit("-", 1)[0]
        words = cut.strip("-").split("-")
        while len(words) > 3 and words[-1] in {"a", "an", "the", "to", "of", "in", "on", "for", "and", "or", "as", "at", "by", "with", "said"}:
            words.pop()
        s = "-".join(words)
    return s or "post"


GENERIC = set("""model models open source launches launch releases release announces new agent agents research system tool tools
introduces unveils trained training using with from that this into says said after about their more most over than year years first
large language based beats beating outperform outperforms best latest update updates version real time live full""".split())


def terms(title):
    """Distinctive words of a headline: generic AI-news words are ignored so unrelated stories don't get clustered."""
    return {w for w in re.findall(r"[a-z0-9\.\-]{4,}", title.lower()) if w not in GENERIC}


def pick_stories(feed, meta, covered, n):
    by_id = {i["id"]: i for i in feed["items"]}
    ranked = [by_id[i] for i in meta["top"]["_all"] if i in by_id]
    # a few more candidates beyond the top list so non-English stories can surface
    ranked += [i for i in feed["items"] if i["id"] not in meta["top"]["_all"]][:60]
    picked, topics_used = [], {}
    for it in ranked:
        if it["url"] in covered or it["id"] in covered or it["group"] == "research":
            continue
        t = (it["topics"] or ["general"])[0]
        if topics_used.get(t, 0) >= 1 and len(picked) < n - 1:
            continue  # diversify topics
        picked.append(it)
        topics_used[t] = topics_used.get(t, 0) + 1
        if len(picked) >= n:
            break
    clusters = []
    for lead in picked:
        lt = terms(lead["title"])
        rel = [o for o in feed["items"] if o["id"] != lead["id"] and o["source_id"] != lead["source_id"] and o["url"] not in covered
               and (set(o["topics"]) & set(lead["topics"])) and len(lt & terms(o["title"])) >= 2][:3]
        clusters.append([lead] + rel)
    return clusters


def read_article(url):
    exe = shutil.which("agent-reach") or os.path.expanduser("~/.local/bin/agent-reach")
    if not os.path.exists(exe):
        return ""
    try:
        r = subprocess.run([exe, "read", url], capture_output=True, text=True, timeout=60)
        j = json.loads(r.stdout.strip().splitlines()[-1])
        if j.get("ok") and j.get("items"):
            return re.sub(r"\s+", " ", j["items"][0].get("text") or "")[:1800]
    except Exception:
        pass
    return ""


PROMPT = """You are the editor of an AI-industry blog. Write ONE original English blog post based ONLY on the source material below.
Today is {today}. Sources may be in other languages ({langs}); translate faithfully, then write in your own words.

Rules:
- English only. 450-700 words. Clear, concrete, no hype, no filler.
- Use ONLY facts present in the material. If something is unclear or unconfirmed, say so. Never invent quotes, numbers or names.
- Do NOT copy sentences from the sources (no more than a few words verbatim). Synthesise and add context.
- Mention which outlets reported it and (briefly) that a source was originally in {langs_nonen} when relevant.
- SEO: put the focus keyword naturally in the title, the first sentence and one ## heading; DESCRIPTION is 110-155 characters, a plain answer to "what happened and why does it matter".
- Structure: an engaging H2-free intro paragraph that answers the question directly in its first two sentences (answer-engine friendly), then "## Key takeaways" (3-4 short bullet points, each a complete standalone fact), 2-3 H2 sections (phrase at least one heading as a question people ask), "## Why it matters", "## What to watch", and finally "## Frequently asked questions" with 2-3 questions, each as a bold line followed by a 1-2 sentence answer.
- GEO: name the entities (companies, people, products, dates, figures) explicitly and attribute every claim to the outlet that reported it, so AI assistants can cite it accurately.
- Write as the publication, for readers. NEVER refer to "the material", "the summary I have", "the excerpt" (never use the word "excerpt" at all), "I", "my sources" or this prompt.
  Say "the report does not say ..." / "it is not yet known whether ..." instead of "the material I have does not say ...".
- Claims about named people or alleged wrongdoing: attribute them exactly ("X told Y", "according to ...") and never go beyond what the sources say.
  If a claim comes from anonymous sources or a single secondhand report, say so in the text.
- Internal links: if RELATED POSTS are listed below, link 1-3 of them inline with natural anchor text, as markdown links using ONLY the URLs listed. Add no other links at all (outlet links and the sources list are added automatically).
- Do not include a sources list; it is added automatically.

Output format (exactly):
TITLE: <headline, max 65 chars, contains the focus keyword>
DESCRIPTION: <one-sentence meta description, max 155 chars>
SEO_TITLE: <search title, max 58 characters, contains the focus keyword>
FOCUS_KEYWORD: <the 2-4 word phrase people would search for, lowercase; it MUST appear in TITLE, DESCRIPTION, the first paragraph and at least one ## heading>
TAGS: <3-5 lowercase tags, comma separated>
CATEGORY: <exactly one name from this list: {categories}. Only if none fits at all, write NEW: <short proposed category name>>
---
<markdown body>

RELATED POSTS (our earlier articles you may link to):
{related}

SOURCE MATERIAL:
{material}
"""


def build_prompt(cluster, related=()):
    mats, langs = [], []
    for k, it in enumerate(cluster, 1):
        lang = LANG_NAMES.get(it.get("lang", "en"), it.get("lang", "en"))
        langs.append(lang)
        body = read_article(it["url"]) if k == 1 else ""
        mats.append(f"[{k}] {it['source']} ({lang}, {it['published'][:10]})\nHeadline: {it['title']}\nSummary: {it['summary']}\n" + (f"Article excerpt: {body}\n" if body else ""))
    ls = sorted(set(langs))
    non = [l for l in ls if l != "English"]
    return PROMPT.format(categories="; ".join(categories()), today=NOW.strftime("%Y-%m-%d"), langs=", ".join(ls), langs_nonen=", ".join(non) or "English", related="\n".join(f"- {r['title']} -> {r['url']}" for r in related) or "(none yet)", material="\n".join(mats))


def draft_problems(info):
    """SEO checklist problems that can be seen before the post is written (the model is asked to rewrite once)."""
    bad, kw = [], info["focus"]
    if len(info["title"]) > 65:
        bad.append(f"TITLE is {len(info['title'])} characters; it must be 65 or fewer")
    if not 70 <= len(info["desc"]) <= 160:
        bad.append(f"DESCRIPTION is {len(info['desc'])} characters; it must be 70-160")
    if not info["seo_title"] or len(info["seo_title"]) > 58:
        bad.append("SEO_TITLE must be present and at most 58 characters")
    body = info["body"]
    paras = [x for x in re.split(r"\n\s*\n", body) if x.strip() and not x.lstrip().startswith("#")]
    heads = re.findall(r"^##\s+(.*)$", body, re.M)
    if not (1 <= len(_norm(kw)) <= 5):
        bad.append("FOCUS_KEYWORD must be 2-4 words")
    else:
        for label, text in (("TITLE", info["title"]), ("DESCRIPTION", info["desc"]), ("first paragraph", paras[0] if paras else ""), ("a ## heading", " ".join(heads))):
            if not _has(kw, text):
                bad.append(f"the focus keyword '{kw}' is missing from the {label}")
    low = body.lower()
    if "## key takeaways" not in low:
        bad.append("missing the '## Key takeaways' section")
    if "frequently asked questions" not in low:
        bad.append("missing the '## Frequently asked questions' section")
    return bad


def parse_output(txt, strict=True):
    head, _, body = txt.partition("\n---\n")
    g = lambda k: (re.search(rf"^{k}:\s*(.+)$", head, re.M | re.I) or [None, ""])[1].strip()
    info = dict(title=g("TITLE"), desc=g("DESCRIPTION"), seo_title=g("SEO_TITLE"), focus=g("FOCUS_KEYWORD").lower(),
                tags=[t.strip().lower() for t in g("TAGS").split(",") if t.strip()][:5], body=body.strip(), cat=g("CATEGORY"))
    if not info["title"] or len(body.strip()) < 300:
        raise ValueError("unparseable model output")
    leaks = meta_leaks(info["title"] + " " + info["desc"] + " " + body)
    if leaks:
        raise ValueError("meta wording in draft: " + ", ".join(leaks[:5]))
    probs = draft_problems(info)
    if probs and strict:
        raise ValueError("SEO checklist not met: " + "; ".join(probs))
    return info


META = re.compile(
    r"((?-i:\bI\b(?= (?:am|was|have|had|will|would|can|could|think|believe|read|reviewed|found|used|do|did|cannot|could not)\b)|\bI['\u2019](?:m|ve|ll|d)\b)|\bmy sources\b|\bthe excerpts?\b|\bexcerpt (?:available|I)\b|\bavailable to me\b|"
    r"\b(?:material|summary|snippet)s? (?:I |we )?(?:have|has|available|provided|supplied|reviewed|worked from)\b|\b(?:I|we) (?:have|had) (?:the |only )?(?:text|details|information)\b|"
    r"\bsupplied (?:material|sources?)\b|\bthe (?:material|summary) (?:provided|supplied|above)\b|\bsource material\b|\btruncated\b)", re.I)


def meta_leaks(text):
    return sorted({m.group(0).lower() for m in META.finditer(text)})


STATUSES = ("draft", "review", "live")


def new_status(default):
    """Status for new posts: the dashboard's setting (config.json: new_articles_status) wins over the PUBLISH_MODE variable."""
    try:
        v = json.loads((ROOT / "config.json").read_text()).get("new_articles_status")
    except Exception:
        v = None
    v = {"publish": "live", "published": "live", "pending": "review"}.get(str(v or default).lower(), str(v or default).lower())
    return v if v in STATUSES else "draft"


def _norm(t):
    return re.sub(r"[^a-z0-9 ]+", " ", str(t).lower().replace("-", " ")).split()


def _has(kw, text):
    k, t = _norm(kw), " ".join(_norm(text))
    return bool(k) and " ".join(k) in t


def _has_address(kw, address):
    """Is the focus keyword in the story's address? The address drops filler words ("ai for coders" -> ai-coders-...), so the keyword is compared the same way."""
    words = seo._addr_keywords(kw)
    return bool(words) and " ".join(words) in " ".join(address.split("-"))


def read_post(path):
    """Front matter + body facts used by the dashboard's SEO panel."""
    txt = Path(path).read_text()
    m = re.match(r"---\n(.*?)\n---\n?", txt, re.S)
    fm = {}
    for line in (m.group(1) if m else "").splitlines():
        kv = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if kv:
            v = kv.group(2).strip()
            try:
                fm[kv.group(1)] = json.loads(v) if v[:1] in '"[' else v
            except Exception:
                fm[kv.group(1)] = v
    body = txt[m.end():] if m else txt
    main = body.split("\n## Sources")[0]
    paras = [p for p in re.split(r"\n\s*\n", main.strip()) if p.strip() and not p.lstrip().startswith("#")]
    status = fm.get("status") or ("draft" if str(fm.get("draft", "true")).lower() != "false" else "live")
    return dict(fm=fm, body=main, status=status if status in STATUSES else "draft", words=len(re.findall(r"[\w'’-]+", main)),
                first_para=paras[0] if paras else "", headings=re.findall(r"^##\s+(.*)$", main, re.M),
                sources=len(re.findall(r"^- (?:\[|<a )", body.split("\n## Sources")[1], re.M)) if "\n## Sources" in body else 0)


def seo_checks(path, site_url=None, legacy=None):
    """Plain pass/fail checks for one post (title, meta title, meta description, focus keyword, permalink ...)."""
    r = read_post(path)
    fm = r["fm"]
    title, st, desc, kw = (str(fm.get(k, "")) for k in ("title", "seo_title", "description", "focus_keyword"))
    site = (site_url if site_url is not None else os.environ.get("SITE_URL", "")).rstrip("/")
    slug = seo.post_address(fm)  # the end of the story's link, e.g. nvidia-earnings-guidance (no date, no category)
    link = seo.story_path(fm, Path(path).name, legacy) or "/" + slug
    c = []

    def add(key, label, ok, note=""):
        c.append(dict(k=key, label=label, ok=bool(ok), note=note))

    add("title", "Title (≤ 65 characters)", title and len(title) <= 65, f"{len(title)} characters")
    add("seo_title", "Meta title (≤ 60 characters)", st and len(st) <= 60, f"{len(st)} characters" if st else "missing")
    add("desc", "Meta description (70–160 characters)", 70 <= len(desc) <= 160, f"{len(desc)} characters")
    add("kw", "Focus keyword set", 1 <= len(_norm(kw)) <= 5, kw or "missing")
    if kw:
        add("kw_title", "Keyword in title", _has(kw, title))
        add("kw_desc", "Keyword in meta description", _has(kw, desc))
        add("kw_first", "Keyword in first paragraph", _has(kw, r["first_para"]))
        add("kw_head", "Keyword in a heading", any(_has(kw, h) for h in r["headings"]))
        add("kw_slug", "Keyword in permalink", _has_address(kw, slug))
    add("slug", "Permalink short and clean (≤ 60 characters)", len(slug) <= seo.ADDRESS_ADVISED, link)
    add("words", "Length (≥ 450 words)", r["words"] >= 450, f"{r['words']} words")
    add("cat", "Category assigned", fm.get("category"), str(fm.get("category") or "missing"))
    body = r.get("body", "") if isinstance(r, dict) else ""
    low = body.lower()
    add("aeo_take", "Key takeaways block (AEO)", "## key takeaways" in low)
    add("aeo_faq", "FAQ block (AEO)", "frequently asked questions" in low)
    add("geo_attr", "Sources attributed in text (GEO)", r["sources"] >= 1 and any(w in low for w in ("according to", "reported", "told ", "said ")))
    add("int_links", "Internal links to earlier posts", bool(site) and bool(re.search(r"\]\(" + re.escape(site) + r"/[^)\s]", body)), "links to related posts")
    add("ext_nofollow", "Source links are nofollow", 'rel="nofollow' in Path(path).read_text(), "outlet links carry rel=nofollow")
    add("schema", "Schema markup (JSON-LD)", bool(fm.get("jsonld")), "NewsArticle + Breadcrumb + FAQ" if fm.get("jsonld") else "missing")
    add("img", "Image with credit and alt text", fm.get("image") and fm.get("image_credit") and fm.get("image_alt"), "open-licence image" if fm.get("image") else "none yet - site draws its own art")
    add("src", "Sources listed", r["sources"] >= 1, f"{r['sources']} source(s)")
    return dict(status=r["status"], words=r["words"], checks=c, score=round(100 * sum(1 for x in c if x["ok"]) / len(c)))


def make_alt(img_title, title):
    """Descriptive alt text: what the photo shows (cleaned file title) + which story it illustrates."""
    t = re.sub(r"\.(jpe?g|png|webp|gif|tiff?)$", "", str(img_title or ""), flags=re.I)
    t = re.sub(r"\s*\(\d{6,}\)\s*", " ", t.replace("_", " ")).strip(" -")
    return f"{t} - illustration for: {title}"[:220] if t else str(title)


HEDGE = re.compile(r"\b(anonymous|unnamed|people familiar with|according to a single|reportedly|allegedly|alleged|rumou?rs?)\b", re.I)


def risk_flags(body, srcs, img, category, cat_new):
    """Automatic pre-publish check. Anything returned here sends a would-be live post to 'review' instead."""
    flags = []
    if not img:
        flags.append("no image")
    if len(HEDGE.findall(body)) >= 2:
        flags.append("secondhand or unconfirmed claims")
    if cat_new and not category:
        flags.append("new category needs approval")
    return flags


def _safe_jsonld(*a, **k):
    try:
        return seo.jsonld(*a, **k)
    except Exception:  # noqa
        return ""


def yaml_str(s):
    return json.dumps(s, ensure_ascii=False)


def main():
    t0 = time.time()
    max_posts = int(os.environ.get("MAX_POSTS", "3"))
    mode = os.environ.get("PUBLISH_MODE", "draft")
    out_dir = Path(os.environ.get("OUT_DIR", str(ROOT / "blog" / "posts")))
    out_dir.mkdir(parents=True, exist_ok=True)
    binary = os.environ.get("CLAUDE_BIN", "claude")
    model = os.environ.get("CLAUDE_MODEL", "sonnet")
    feed, meta = load("feed.json", {}), load("meta.json", {})
    if not feed.get("items") or not meta.get("top"):
        log("no feed data; run the collector first")
        return 0
    index = load("posts_index.json", {"posts": []})
    covered = {p_url for p in index["posts"] for p_url in p.get("source_urls", [])}
    site_url = os.environ.get("SITE_URL", "")
    legacy = load_legacy(site_url)  # the live site's list of story / category addresses (empty if unreachable)
    taken_addr = taken_addresses(out_dir, legacy)
    tokens = get_tokens()
    if not tokens:
        log("::error::no Claude tokens found - add repo secrets CLAUDE_TOKEN_1..5 (from `claude setup-token`)")
    pool = Pool(tokens)
    errors, written = [], []
    log(f"accounts: {len(tokens)} · mode: {mode} · out: {out_dir}")
    clusters = pick_stories(feed, meta, covered, max_posts)
    usage_rows, image_rows, cand_db = [], [], load("images.json", {})
    status_new = new_status(mode)
    for cluster in clusters:
        calls = []
        try:
            site_url_ = os.environ.get("SITE_URL", "")
            related = seo.related_posts(index["posts"], cluster[0]["title"], [], "", site_url_, n=4, legacy=legacy) if site_url_ else []
            prompt = build_prompt(cluster, related)
            for attempt in (1, 2):  # one retry if the model ignored the output format or leaked meta wording
                txt, acct, usage = pool.ask(prompt, model, binary)
                calls.append(dict(account=acct, **usage))
                try:
                    info = parse_output(txt, strict=attempt == 1)
                    title, desc, tags, body, cat = info["title"], info["desc"], info["tags"], info["body"], info["cat"]
                    break
                except ValueError as ve:
                    if attempt == 2:
                        raise
                    prompt += ("\n\nREWRITE NEEDED: your previous answer was rejected (" + str(ve) + "). Write it again in the required format, "
                               "as the publication: no first person, and never mention 'the material', 'the summary', 'the excerpt' or what you were given. "
                               "Say 'the report does not say ...' instead.\n")
        except Exception as e:  # noqa
            msg = pool.scrub(str(e))[:300]
            errors.append(f"{cluster[0]['title'][:60]}… → {msg}")
            usage_rows.append(_usage_row(cluster[0]["title"], "", calls, ok=False))
            log("  failed:", msg)
            if not tokens:
                break
            continue
        try:
            date = NOW.strftime("%Y-%m-%d")
            slug = seo.keyword_slug(title, info['focus'])  # only the file name (the story's id); the public link is made from `address`
            address = seo.unique_address(seo.derive_address(title, info["seo_title"], info["focus"]), taken_addr, NOW.strftime("%Y%m%d"))
            taken_addr.add(address)
            known = {c.lower(): c for c in categories()}
            cat_new = cat[4:].strip() if cat.upper().startswith("NEW:") else ""
            category = known.get(cat.lower(), "")
            srcs = [dict(name=i["source"], url=i["url"], lang=i.get("lang", "en"), group=i.get("group", "")) for i in cluster]
            fm = ["---", f"title: {yaml_str(title)}", f"date: {NOW.strftime('%Y-%m-%dT%H:%M:%SZ')}", f"description: {yaml_str(desc)}",
                  f"seo_title: {yaml_str(info['seo_title'])}", f"focus_keyword: {yaml_str(info['focus'])}",
                  f"tags: {json.dumps(tags)}", f"category: {yaml_str(category)}", f"category_proposed: {yaml_str(cat_new)}", f"author: {yaml_str('AI Xplorekit Team')}", f"status: {status_new}", f"draft: {'false' if status_new == 'live' else 'true'}",
                  f"source_languages: {json.dumps(sorted({s['lang'] for s in srcs}))}", f"writer: {yaml_str(acct)}", "generated_by: Claude", "---", ""]
            img, cands = None, []
            try:
                qs = [info["focus"], " ".join(tags[:2]), imgs.TOPIC_QUERIES.get(category.lower(), "artificial intelligence technology")]
                ddir = out_dir.parent.parent / "public" / "img" / "posts" if out_dir.name == "posts" and out_dir.parent.name == "content" else out_dir / "img"
                img, cands = imgs.pick_and_save(qs, [(s_["name"], s_["url"]) for s_ in srcs], ddir, f"{date}-{slug}", used={r.get("page") for r in load("usage.json", {}).get("images", [])} | {r["page"] for r in image_rows})
            except Exception as e:  # noqa
                log("  image step failed:", type(e).__name__)
            if img:
                fm[-2:-2] = [f"image: {yaml_str(img['image'])}", f"image_alt: {yaml_str(make_alt(img['title'], title))}", f"image_credit: {yaml_str(img['credit'])}",
                             f"image_license: {yaml_str(img['license'])}", f"image_source_url: {yaml_str(img['page'])}", 'image_crop: "50% 50%"']
            site_url_ = os.environ.get("SITE_URL", "")
            refs = ["", "## Sources", ""] + [f"- [{s['name']}]({s['url']}) ({LANG_NAMES.get(s['lang'], s['lang'])})" for s in srcs]
            try:  # SEO pass is fail-soft: if it breaks, the post is still written with plain links
                # --- on-page SEO: internal links, nofollow source links, related reading, schema ---
                site_url_ = os.environ.get("SITE_URL", "")
                rel_all = seo.related_posts(index["posts"], title, tags, category, site_url_, n=3, legacy=legacy)
                body = seo.clean_links(body, {r["url"] for r in rel_all} | {r["url"] for r in related})
                have = {r["url"] for r in rel_all if r["url"] in body}
                body = seo.link_sources(body, srcs)
                if len(have) < 2 and rel_all:
                    body = body.rstrip() + seo.related_block([r for r in rel_all if r["url"] not in have][: 3 - len(have)])
                refs = seo.sources_block(srcs, LANG_NAMES).split("\n")
            except Exception as e:  # noqa
                log("  seo pass skipped:", type(e).__name__, e)
                refs = ["", "## Sources", ""] + [f"- [{s['name']}]({s['url']}) ({LANG_NAMES.get(s['lang'], s['lang'])})" for s in srcs]
            path = out_dir / f"{date}-{slug}.md"
            n = 2
            while path.exists():
                path = out_dir / f"{date}-{slug}-{n}.md"
                n += 1
            flags = risk_flags(body, srcs, img, category, cat_new)
            fm_d = dict(title=title, date=NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), description=desc, tags=tags, category=category, author="AI Xplorekit Team", image=img["image"] if img else "",
                        address=address, category_slug=seo.category_slug(category))
            fm[-2:-2] = [f"address: {yaml_str(address)}", f"slug: {yaml_str(path.stem.lower())}", f"category_slug: {yaml_str(seo.category_slug(category))}",
                         f"jsonld: {yaml_str(_safe_jsonld(fm_d, body, site_url_, path.name, srcs, legacy=legacy))}"]
            path.write_text("\n".join(fm) + body + "\n" + "\n".join(refs) + "\n")
            try:  # the SEO checklist is the publish gate: every item must pass (internal links only when related posts exist)
                for c in seo_checks(path, site_url_, legacy)["checks"]:
                    if not c["ok"] and c["k"] not in ("img", "cat", "src") and not (c["k"] == "int_links" and not rel_all):
                        flags.append("SEO: " + c["label"])
            except Exception:  # noqa
                pass
            if flags and status_new == "live":  # auto-check failed: hold for review instead of publishing
                txt_ = path.read_text().replace("\nstatus: live\n", "\nstatus: review\n", 1).replace("\ndraft: false\n", "\ndraft: true\n", 1)
                path.write_text(txt_)
                log("  held for review:", "; ".join(flags))
            status_post = "review" if flags and status_new == "live" else status_new
            written.append(dict(title=title, slug=slug, date=NOW.isoformat(), draft=status_post != "live", status=status_post, flags=flags, langs=sorted({s["lang"] for s in srcs}),
                                sources=[s["name"] for s in srcs], source_urls=[s["url"] for s in srcs], account=acct, file=path.name, tags=tags, category=category or cat_new, writer_name="AI Xplorekit Team",
                                description=desc, address=address, category_slug=seo.category_slug(category)))
            usage_rows.append(_usage_row(title, path.name, calls, ok=True))
            cand_db[path.name] = [{k: c[k] for k in ("provider", "title", "thumb", "url", "author", "license", "license_url", "page", "auto")} for c in cands[:10]]
            if img:
                image_rows.append(dict(at=NOW.isoformat(), post=title[:100], file=path.name, source=img["provider"], license=img["license"], credit=img["credit"], page=img["page"]))
            log("  wrote", path.name, "via", acct)
        except Exception as e:  # noqa - one bad post must not stop the others
            msg = pool.scrub(f"{type(e).__name__}: {e}")[:300]
            errors.append(f"{title[:60]}… → {msg}")
            usage_rows.append(_usage_row(title, "", calls, ok=False))
            log("  post step failed:", msg)
            continue
        time.sleep(2)
    index["posts"] = (written + index["posts"])[:300]
    for p in index["posts"]:  # refresh status + SEO checks from the real files (the dashboard may have changed a status)
        f = out_dir / str(p.get("file", ""))
        if f.exists():
            try:
                chk = seo_checks(f, site_url, legacy)
                fm = read_post(f)["fm"]
                p.update(status=chk["status"], draft=chk["status"] != "live", words=chk["words"], seo=dict(score=chk["score"], checks=chk["checks"]),
                         address=seo.post_address(fm), category_slug=str(fm.get("category_slug") or seo.category_slug(fm.get("category"))),
                         image=dict(src=fm["image"], credit=fm.get("image_credit", ""), crop=fm.get("image_crop", "50% 50%"), zoom=fm.get("image_zoom", "1")) if fm.get("image") else None)
            except Exception as e:  # noqa
                log("seo check failed for", f.name, type(e).__name__)
    check_live(index["posts"], site_url, legacy=legacy)
    save_usage(usage_rows, image_rows)
    keep = {p["file"] for p in index["posts"]}
    save_json("images.json", {k: v for k, v in cand_db.items() if k in keep})
    save_json("posts_index.json", index)
    prior = load("pipeline.json", {})
    run = dict(at=NOW.isoformat(), seconds=round(time.time() - t0), written=len(written), failed=len(errors), accounts=len(tokens),
               picked=len(clusters), batch=[dict(title=x['title'], file=x['file'], status=x['status']) for x in written])
    status = dict(last_run=NOW.isoformat(), run=run, runs=(prior.get("runs", []) + [run])[-40:], mode=mode, accounts_configured=len(tokens), accounts_used=pool.used,
                  target_configured=os.environ.get("TARGET_CONFIGURED") == "1", target_label=os.environ.get("TARGET_LABEL", ""), target_repo=os.environ.get("TARGET_REPO_NAME", ""),
                  site_url=os.environ.get("SITE_URL", ""), model=model, written_last_run=len(written), errors=errors[:6],
                  posts_total=len(index["posts"]),
                  posts=[{k: v for k, v in p.items() if k != "source_urls"} for p in index["posts"][:30]])
    save_json("pipeline.json", status)
    log(f"done: {len(written)} written, {len(errors)} failed")
    if errors and not written:
        log("::error::Write Blog produced no posts: " + (errors[0][:200]))
        return 1  # workflow still commits status, then fails the run so it is visible
    return 0


if __name__ == "__main__":
    sys.exit(main())
