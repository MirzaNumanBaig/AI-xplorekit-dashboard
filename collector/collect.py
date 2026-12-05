#!/usr/bin/env python3
"""AI-xplorekit collector.

Pulls AI news, trends, GitHub / Hugging Face activity and writes static JSON into docs/data/.
Pure stdlib (+ optional pytrends, + optional Agent Reach CLI). Every source fails soft:
one broken feed never breaks the run; health is reported in meta.json.

Usage: python collector/collect.py [--only feeds,github,hf,trends,community,agentreach,digest]
"""
import argparse, concurrent.futures as cf, datetime as dt, email.utils, hashlib, html, json, os
import re, shutil, subprocess, sys, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import config as C

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "data"
DATA.mkdir(parents=True, exist_ok=True)
UA = "Mozilla/5.0 (compatible; AI-xplorekit/1.0; +https://github.com/MirzaNumanBaig/AI-xplorekit-dashboard)"
NOW = dt.datetime.now(dt.timezone.utc)
RETENTION_DAYS = 21
TOPIC_RE = {k: re.compile(v[1], re.I) for k, v in C.TOPICS.items()}
AI_RE = re.compile(C.AI_RELEVANCE, re.I)
health = {}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def http(url, timeout=25, headers=None, retries=2):
    h = {"User-Agent": UA, "Accept": "*/*"}
    h.update(headers or {})
    last = None
    for i in range(retries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa
            last = e
            time.sleep(1.5 * (i + 1))
    raise last


def jget(url, **kw):
    return json.loads(http(url, **kw).decode("utf-8", "replace"))


def gh_api(path):
    """GitHub REST via `gh` (Actions runners / local) or token+urllib."""
    if shutil.which("gh"):
        r = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github+json", path],
                           capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            return json.loads(r.stdout)
        log("  gh failed, falling back to plain HTTP:", r.stderr.strip()[:80])
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    h = {"Accept": "application/vnd.github+json"}
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    return jget("https://api.github.com/" + path.lstrip("/"), headers=h)


def clean(s, n=320):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:n] + ("…" if len(s) > n else "")


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)
    except Exception:
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc)


def topics_for(text, region=None, url=""):
    found = [k for k, rx in TOPIC_RE.items() if rx.search(text)]
    if region == "CN" and "china" not in found:
        found.append("china")
    if "github.com" in url and "github" not in found:
        found.append("github")
    return found


def strip_ns(tag):
    return tag.split("}", 1)[-1]


def parse_feed(raw):
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        txt = raw.decode("utf-8", "replace")
        txt = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", txt)
        txt = re.sub(r"&(?!(amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)", "&amp;", txt)
        try:
            root = ET.fromstring(txt)
        except ET.ParseError:  # last resort: regex extraction
            out = []
            for blk in re.findall(r"<(?:item|entry)\b.*?</(?:item|entry)>", txt, re.S):
                g = lambda tag: (re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", blk, re.S) or [None, ""])[1]
                m = re.search(r"<link[^>]*href=[\"']([^\"']+)", blk)
                link = clean(g("link"), 500) or (m.group(1) if m else "")
                when = parse_date(clean(g("pubDate") or g("published") or g("updated"), 60))
                t = clean(re.sub(r"<!\[CDATA\[|\]\]>", "", g("title")), 220)
                if t and link:
                    out.append(dict(title=t, url=link, summary=clean(re.sub(r"<!\[CDATA\[|\]\]>", "", g("description") or g("summary"))), published=when))
            if out:
                return out
            raise
    out = []
    for it in root.iter():
        t = strip_ns(it.tag)
        if t not in ("item", "entry"):
            continue
        d = {strip_ns(c.tag): c for c in it}
        title = clean(d["title"].text if "title" in d else "", 220)
        link = ""
        if "link" in d:
            link = d["link"].attrib.get("href") or (d["link"].text or "")
            if t == "entry":
                for c in it:
                    if strip_ns(c.tag) == "link" and c.attrib.get("rel", "alternate") == "alternate":
                        link = c.attrib.get("href", link)
        summ = ""
        for k in ("description", "summary", "encoded", "content"):
            if k in d and (d[k].text or "").strip():
                summ = d[k].text
                break
        when = None
        for k in ("pubDate", "published", "updated", "date"):
            if k in d:
                when = parse_date(d[k].text)
                if when:
                    break
        if title and link:
            out.append(dict(title=title, url=link.strip(), summary=clean(summ), published=when))
    return out


# ----------------------------------------------------------------------------------- feeds
def fetch_feed(f):
    t0 = time.time()
    try:
        items = parse_feed(http(f["url"]))
        keep = []
        for it in items[: f.get("max_items", 40)]:
            blob = f"{it['title']} {it['summary']}"
            if not f["ai_only"] and not AI_RE.search(blob):
                continue
            when = it["published"] or NOW
            keep.append(dict(
                id=hashlib.md5(it["url"].encode()).hexdigest()[:12], title=it["title"], url=it["url"],
                summary=it["summary"], source=f["name"], source_id=f["id"], region=f["region"], group=f["group"], lang=f.get("lang", "en"),
                published=when.isoformat(), topics=topics_for(blob, f["region"], it["url"])))
        health[f["id"]] = dict(name=f["name"], ok=True, items=len(keep), raw=len(items), ms=int((time.time() - t0) * 1000), lang=f.get("lang", "en"), region=f["region"], group=f["group"], url=f["url"])
        return keep
    except Exception as e:
        health[f["id"]] = dict(name=f["name"], ok=False, error=str(e)[:120], items=0, lang=f.get("lang", "en"), region=f["region"], group=f["group"], url=f["url"])
        return []


def load_json(name, default):
    p = DATA / name
    try:
        return json.loads(p.read_text())
    except Exception:
        return default


def save_json(name, obj):
    (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1))


def collect_feeds():
    log("feeds…")
    with cf.ThreadPoolExecutor(10) as ex:
        new = [i for res in ex.map(fetch_feed, C.FEEDS) for i in res]
    # extra sources that return JSON
    new += hn_items()
    new += hf_papers_as_items()
    prior = load_json("feed.json", {}).get("items", [])
    lang_of = {f["id"]: f.get("lang", "en") for f in C.FEEDS}
    for it in prior:  # backfill language on items stored before language tagging existed
        it.setdefault("lang", lang_of.get(it.get("source_id"), "en"))
    cutoff = (NOW - dt.timedelta(days=RETENTION_DAYS)).isoformat()
    merged, seen_url, seen_title = {}, set(), set()
    for it in new + prior:
        if it["published"] < cutoff:
            continue
        tk = re.sub(r"\W+", "", it["title"].lower())[:70]
        if it["id"] in merged or tk in seen_title:
            continue
        merged[it["id"]] = it
        seen_title.add(tk)
    items = sorted(merged.values(), key=lambda x: x["published"], reverse=True)[:1800]
    save_json("feed.json", dict(generated=NOW.isoformat(), count=len(items), items=items))
    return items


def hn_items():
    try:
        since = int((NOW - dt.timedelta(days=3)).timestamp())
        q = urllib.parse.quote("AI OR LLM OR GPT OR diffusion OR Claude OR Gemini")
        j = jget(f"https://hn.algolia.com/api/v1/search?query={q}&tags=story&numericFilters=created_at_i>{since},points>80&hitsPerPage=40")
        out = []
        for h in j["hits"]:
            url = h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}"
            blob = h["title"]
            out.append(dict(id=hashlib.md5(url.encode()).hexdigest()[:12], title=h["title"], url=url,
                            summary=f"{h.get('points', 0)} points · {h.get('num_comments', 0)} comments on Hacker News",
                            source="Hacker News", source_id="hn", region="US", group="community", lang="en",
                            published=parse_date(h["created_at"]).isoformat(), topics=topics_for(blob, None, url),
                            points=h.get("points", 0), comments=h.get("num_comments", 0),
                            hn=f"https://news.ycombinator.com/item?id={h['objectID']}"))
        health["hn"] = dict(name="Hacker News", ok=True, items=len(out))
        return out
    except Exception as e:
        health["hn"] = dict(name="Hacker News", ok=False, error=str(e)[:120], items=0)
        return []


def hf_papers_as_items():
    try:
        j = jget("https://huggingface.co/api/daily_papers?limit=30")
        out = []
        for p in j:
            pp = p.get("paper", {})
            url = f"https://huggingface.co/papers/{pp.get('id')}"
            title = pp.get("title", "")
            out.append(dict(id=hashlib.md5(url.encode()).hexdigest()[:12], title=title, url=url,
                            summary=clean(pp.get("summary", "")), source="HF Daily Papers", source_id="hf-papers",
                            region="US", group="research", lang="en", published=parse_date(p.get("publishedAt") or pp.get("publishedAt")).isoformat() if (p.get("publishedAt") or pp.get("publishedAt")) else NOW.isoformat(),
                            topics=sorted(set(topics_for(title + " " + pp.get("summary", ""), None, url) + ["research"])),
                            points=pp.get("upvotes", 0)))
        health["hf-papers"] = dict(name="HF Daily Papers", ok=True, items=len(out))
        return out
    except Exception as e:
        health["hf-papers"] = dict(name="HF Daily Papers", ok=False, error=str(e)[:120], items=0)
        return []


# ----------------------------------------------------------------------------------- github
def repo_card(r):
    return dict(name=r["full_name"], url=r["html_url"], desc=clean(r.get("description"), 180), stars=r["stargazers_count"],
                forks=r["forks_count"], lang=r.get("language"), pushed=r.get("pushed_at"), created=r.get("created_at"),
                topics=(r.get("topics") or [])[:6], license=(r.get("license") or {}).get("spdx_id"))


def collect_github():
    log("github…")
    d7 = (NOW - dt.timedelta(days=7)).strftime("%Y-%m-%d")
    d30 = (NOW - dt.timedelta(days=30)).strftime("%Y-%m-%d")
    out = dict(generated=NOW.isoformat(), categories={}, new_this_week=[], watch={})
    ok = 0
    for cat, topics in C.GITHUB_TOPICS.items():
        rising, established = {}, {}
        for t in topics:
            try:
                q = urllib.parse.quote(f"topic:{t} created:>{d30}")
                for r in gh_api(f"search/repositories?q={q}&sort=stars&order=desc&per_page=8")["items"]:
                    rising[r["full_name"]] = repo_card(r)
                q = urllib.parse.quote(f"topic:{t} pushed:>{d7}")
                for r in gh_api(f"search/repositories?q={q}&sort=stars&order=desc&per_page=8")["items"]:
                    established[r["full_name"]] = repo_card(r)
                ok += 1
            except Exception as e:
                log("  gh topic fail", t, str(e)[:80])
            time.sleep(2.2)  # search API: 30/min authed, be gentle
        out["categories"][cat] = dict(
            rising=sorted(rising.values(), key=lambda x: -x["stars"])[:10],
            active=sorted(established.values(), key=lambda x: -x["stars"])[:10])
    try:
        q = urllib.parse.quote(f"created:>{d7} stars:>50 (ai OR llm OR diffusion OR agent OR gpt)")
        out["new_this_week"] = [repo_card(r) for r in gh_api(f"search/repositories?q={q}&sort=stars&order=desc&per_page=30")["items"]]
    except Exception as e:
        log("  gh new fail", str(e)[:80])
    for kind, full in C.MODEL_WATCH:
        try:
            r = gh_api(f"repos/{full}")
            card = repo_card(r)
            card["kind"] = kind
            try:
                rel = gh_api(f"repos/{full}/releases/latest")
                card["release"] = dict(tag=rel.get("tag_name"), date=rel.get("published_at"), url=rel.get("html_url"))
            except Exception:
                pass
            out["watch"][full] = card
        except Exception as e:
            log("  watch skip", full, str(e)[:60])
    health["github"] = dict(name="GitHub API", ok=ok > 0, items=sum(len(v["rising"]) for v in out["categories"].values()), error=None if ok else "no topic queries succeeded")
    save_json("github.json", out)


# ----------------------------------------------------------------------------------- huggingface
def collect_hf():
    log("huggingface…")
    out = dict(generated=NOW.isoformat(), models={}, spaces=[], papers=[])
    tags = ["text-to-video", "image-to-video", "text-to-image", "text-to-speech", "automatic-speech-recognition",
            "text-to-audio", "image-text-to-text", "text-generation", "audio-to-audio"]
    ok = 0
    for t in tags:
        try:
            j = jget(f"https://huggingface.co/api/models?pipeline_tag={t}&sort=trendingScore&limit=12")
            out["models"][t] = [dict(id=m["id"], url=f"https://huggingface.co/{m['id']}", downloads=m.get("downloads"), likes=m.get("likes"),
                                     trending=m.get("trendingScore"), created=m.get("createdAt")) for m in j]
            ok += 1
        except Exception as e:
            log("  hf fail", t, str(e)[:80])
    for label, q in (("lipsync", "lipsync"), ("lip-sync", "lip-sync"), ("talking-head", "talking head")):
        try:
            j = jget(f"https://huggingface.co/api/models?search={urllib.parse.quote(q)}&sort=trendingScore&limit=8")
            out["models"].setdefault("lip-sync", [])
            out["models"]["lip-sync"] += [dict(id=m["id"], url=f"https://huggingface.co/{m['id']}", downloads=m.get("downloads"), likes=m.get("likes"),
                                               trending=m.get("trendingScore"), created=m.get("createdAt")) for m in j]
        except Exception:
            pass
    try:
        j = jget("https://huggingface.co/api/spaces?sort=trendingScore&limit=24")
        out["spaces"] = [dict(id=s["id"], url=f"https://huggingface.co/spaces/{s['id']}", likes=s.get("likes"), sdk=s.get("sdk"),
                              title=(s.get("cardData") or {}).get("title")) for s in j]
    except Exception as e:
        log("  hf spaces fail", str(e)[:80])
    try:
        j = jget("https://huggingface.co/api/daily_papers?limit=20")
        out["papers"] = [dict(id=p["paper"]["id"], title=p["paper"]["title"], url=f"https://huggingface.co/papers/{p['paper']['id']}",
                              upvotes=p["paper"].get("upvotes"), summary=clean(p["paper"].get("summary"), 260)) for p in j]
    except Exception as e:
        log("  hf papers fail", str(e)[:80])
    health["huggingface"] = dict(name="Hugging Face API", ok=ok > 0, items=sum(len(v) for v in out["models"].values()))
    save_json("hf.json", out)


# ----------------------------------------------------------------------------------- trends
def collect_trends():
    log("google trends…")
    out = dict(generated=NOW.isoformat(), trending={}, interest={}, related={})
    for geo, name in C.TRENDS_GEOS.items():
        try:
            raw = http(f"https://trends.google.com/trending/rss?geo={geo}")
            root = ET.fromstring(raw)
            rows = []
            for it in root.iter("item"):
                d = {strip_ns(c.tag): c for c in it}
                news = [dict(title=clean(n.find("{*}news_item_title").text if n.find("{*}news_item_title") is not None else "", 140),
                             url=(n.find("{*}news_item_url").text if n.find("{*}news_item_url") is not None else ""))
                        for n in it.findall("{*}news_item")][:2]
                title = d["title"].text
                blob = title + " " + " ".join(n["title"] for n in news)
                rows.append(dict(term=title, traffic=(d["approx_traffic"].text if "approx_traffic" in d else ""), news=news,
                                 ai=bool(AI_RE.search(blob))))
            out["trending"][geo] = dict(name=name, rows=rows)
        except Exception as e:
            log("  trends rss fail", geo, str(e)[:80])
    try:
        from pytrends.request import TrendReq
        py = TrendReq(hl="en-US", tz=0, timeout=(10, 30))  # no retries=/backoff_factor=: they break on urllib3 2.x
        def retry(fn, tries=3):
            for k in range(tries):
                try:
                    return fn()
                except Exception as e:  # noqa
                    if k == tries - 1:
                        raise
                    time.sleep(8 * (k + 1))

        for label, terms in C.TRENDS_GROUPS.items():
            try:
                py.build_payload(terms, timeframe="today 3-m")
                df = retry(py.interest_over_time)
                if df.empty:
                    continue
                out["interest"][label] = dict(
                    terms=terms,
                    dates=[d.strftime("%Y-%m-%d") for d in df.index],
                    series={t: [int(v) for v in df[t].tolist()] for t in terms})
            except Exception as e:
                log("  pytrends fail", label, str(e)[:80])
            time.sleep(4)
        for seed in C.TRENDS_RELATED_SEED:
            try:
                py.build_payload([seed], timeframe="today 1-m")
                rq = retry(py.related_queries)[seed]
                out["related"][seed] = dict(
                    rising=[dict(q=r["query"], v=int(r["value"])) for _, r in (rq["rising"].head(15).iterrows() if rq["rising"] is not None else [])],
                    top=[dict(q=r["query"], v=int(r["value"])) for _, r in (rq["top"].head(15).iterrows() if rq["top"] is not None else [])])
            except Exception as e:
                log("  related fail", seed, str(e)[:80])
            time.sleep(4)
    except ImportError:
        log("  pytrends not installed; skipping interest-over-time")
    health["google-trends"] = dict(name="Google Trends", ok=bool(out["trending"] or out["interest"]), items=len(out["interest"]) + len(out["trending"]))
    save_json("trends.json", out)


# ----------------------------------------------------------------------------------- community / China hot lists
def collect_community():
    log("community…")
    out = dict(generated=NOW.isoformat(), bilibili=[], v2ex=[])
    cn_ai = re.compile(r"AI|大模型|人工智能|智能|模型|Sora|GPT|DeepSeek|Qwen|通义|豆包|可灵|即梦|算力|机器人", re.I)
    try:
        j = jget("https://api.bilibili.com/x/web-interface/popular?ps=50", headers={"Referer": "https://www.bilibili.com/"})
        for v in (j.get("data") or {}).get("list", []):
            if cn_ai.search(v["title"] + v.get("desc", "")):
                out["bilibili"].append(dict(title=v["title"], url=f"https://www.bilibili.com/video/{v['bvid']}", author=v["owner"]["name"],
                                            views=v["stat"]["view"], likes=v["stat"]["like"]))
        health["bilibili"] = dict(name="Bilibili popular", ok=True, items=len(out["bilibili"]))
    except Exception as e:
        health["bilibili"] = dict(name="Bilibili popular", ok=False, error=str(e)[:100], items=0)
    try:
        for n in ("hot", "latest"):
            for t in jget(f"https://www.v2ex.com/api/topics/{n}.json"):
                if cn_ai.search(t["title"] + t.get("content", "")[:300]):
                    out["v2ex"].append(dict(title=t["title"], url=t["url"], replies=t["replies"], node=t["node"]["name"], created=t["created"]))
        out["v2ex"] = sorted({x["url"]: x for x in out["v2ex"]}.values(), key=lambda x: -x["replies"])[:25]
        health["v2ex"] = dict(name="V2EX", ok=True, items=len(out["v2ex"]))
    except Exception as e:
        health["v2ex"] = dict(name="V2EX", ok=False, error=str(e)[:100], items=0)
    save_json("community.json", out)


# ----------------------------------------------------------------------------------- Agent Reach (YouTube etc.)
def ar(*args, timeout=90):
    exe = shutil.which("agent-reach") or os.path.expanduser("~/.local/bin/agent-reach")
    if not os.path.exists(exe):
        raise RuntimeError("agent-reach not installed")
    r = subprocess.run([exe, *args], capture_output=True, text=True, timeout=timeout)
    return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {"ok": False, "error": {"message": r.stderr[:200]}}


def collect_agentreach():
    log("agent-reach (youtube / web / bilibili)…")
    out = dict(generated=NOW.isoformat(), youtube=[], bilibili=[], web=[])
    try:
        for q in C.YOUTUBE_QUERIES:
            res = ar("youtube", "search", q, "--limit", "6")
            for it in res.get("items", []):
                raw = it.get("raw", {})
                out["youtube"].append(dict(title=it["title"], url=it["url"], channel=it.get("author"), views=raw.get("view_count"),
                                           duration=raw.get("duration"), query=q, text=clean(it.get("text"), 200)))
        seen = set()
        out["youtube"] = [x for x in out["youtube"] if not (x["url"] in seen or seen.add(x["url"]))]
        health["agent-reach/youtube"] = dict(name="Agent Reach · YouTube", ok=bool(out["youtube"]), items=len(out["youtube"]))
    except Exception as e:
        health["agent-reach/youtube"] = dict(name="Agent Reach · YouTube", ok=False, error=str(e)[:100], items=0)
    try:
        res = ar("bilibili", "search", "AI大模型", "--limit", "10")
        out["bilibili"] = [dict(title=clean(i["title"], 120), url=i["url"], author=i.get("author"), text=clean(i.get("text"), 160)) for i in res.get("items", [])]
        health["agent-reach/bilibili"] = dict(name="Agent Reach · Bilibili", ok=bool(out["bilibili"]), items=len(out["bilibili"]),
                                              error=None if out["bilibili"] else (res.get("error") or {}).get("code"))
    except Exception as e:
        health["agent-reach/bilibili"] = dict(name="Agent Reach · Bilibili", ok=False, error=str(e)[:100], items=0)
    save_json("agentreach.json", out)


# ----------------------------------------------------------------------------------- analytics & digest
STOP = set("the a an and or of to in on for with from at by is are was were be been it its this that as into about how what why who new says say will can not you your we our their they more than over after out up has have had but may just also i vs via using use used ai s t".split())


def terms(items):
    c = Counter()
    for it in items:
        words = [w for w in re.findall(r"[A-Za-z][A-Za-z0-9\.\-]{2,}", it["title"]) if w.lower() not in STOP]
        c.update(set(w.lower() for w in words))
        lw = [w.lower() for w in words]
        c.update(set(f"{a} {b}" for a, b in zip(lw, lw[1:])))
    return c


def analytics(items):
    log("analytics…")
    now = NOW
    def age(it):
        return (now - parse_date(it["published"])).total_seconds() / 3600
    week = [i for i in items if age(i) <= 24 * 7]
    day2 = [i for i in items if age(i) <= 48]
    prev = [i for i in items if 48 < age(i) <= 24 * 9]
    topic_counts = Counter(t for i in week for t in i["topics"])
    region_counts = Counter(i["region"] for i in week)
    group_counts = Counter(i["group"] for i in week)
    recent, base = terms(day2), terms(prev)
    n_recent, n_base = max(len(day2), 1), max(len(prev), 1)
    rising = []
    for w, c in recent.items():
        if c >= 3 and len(w) > 3:
            rate = c / n_recent
            b = (base.get(w, 0) + 0.5) / n_base
            rising.append(dict(term=w, count=c, lift=round(rate / b, 1)))
    rising = sorted(rising, key=lambda x: (-x["lift"] * (x["count"] ** 0.5)))[:30]
    # product / model buzz
    buzz = {}
    for grp, names in C.HOSTED_WATCH.items():
        for n in names:
            rx = re.compile(r"\b" + re.escape(n) + r"\b", re.I)
            cur = sum(1 for i in week if rx.search(i["title"] + " " + i["summary"]))
            old = sum(1 for i in items if 24 * 7 < age(i) <= 24 * 14 and rx.search(i["title"] + " " + i["summary"]))
            buzz[n] = dict(group=grp, week=cur, prev_week=old)
    # top stories per topic (recent, weighted by source group + hn points)
    def score(i):
        w = {"lab": 1.4, "news": 1.2, "insight": 1.3, "community": 1.0, "china": 1.0, "research": 0.8}.get(i["group"], 1)
        return w * (1 + min(i.get("points", 0), 800) / 200) * (1 + len(i["topics"]) * 0.1) / (1 + age(i) / 36)
    top = {t: [i["id"] for i in sorted([x for x in week if t in x["topics"]], key=score, reverse=True)[:8]] for t in C.TOPICS}
    top["_all"] = [i["id"] for i in sorted(week, key=score, reverse=True)[:30]]
    meta = dict(generated=NOW.isoformat(), items_total=len(items), items_week=len(week), items_24h=sum(1 for i in items if age(i) <= 24),
                topics={k: dict(label=v[0], week=topic_counts.get(k, 0)) for k, v in C.TOPICS.items()},
                regions=dict(region_counts), groups=dict(group_counts), languages=dict(Counter(i.get("lang", "en") for i in week)), feed_languages=dict(Counter(f.get("lang", "en") for f in C.FEEDS)), rising_terms=rising, buzz=buzz, top=top,
                health=health, sources=len(C.FEEDS))
    save_json("meta.json", meta)
    hist = load_json("history.json", [])
    today = NOW.strftime("%Y-%m-%d")
    hist = [h for h in hist if h["date"] != today]
    hist.append(dict(date=today, total=meta["items_24h"], topics={k: sum(1 for i in items if age(i) <= 24 and k in i["topics"]) for k in C.TOPICS}))
    save_json("history.json", hist[-365:])
    return meta


def llm_digest(items, meta):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        log("digest skipped (no ANTHROPIC_API_KEY)")
        return
    log("llm digest…")
    top = {i["id"]: i for i in items}
    lines = [f"- [{','.join(top[i]['topics'][:3])}] {top[i]['title']} ({top[i]['source']})" for i in meta["top"]["_all"][:40] if i in top]
    prompt = ("You are an AI-industry analyst. From these headlines of the last 7 days write a tight briefing as JSON with keys: "
              "headline (1 sentence), bullets (6 strings, each <=30 words, concrete), watchlist (4 strings: things to watch next week), "
              "monetization (3 strings: money-making/business takeaways), china (2 strings), video_audio_image (3 strings). "
              "Only use facts from the headlines. Return JSON only.\n\n" + "\n".join(lines))
    body = json.dumps(dict(model=os.environ.get("DIGEST_MODEL", "claude-sonnet-5-5"), max_tokens=1500,
                           messages=[dict(role="user", content=prompt)])).encode()
    try:
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
            "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=90) as r:
            txt = json.loads(r.read())["content"][0]["text"]
        txt = txt[txt.index("{"): txt.rindex("}") + 1]
        d = json.loads(txt)
        d["generated"] = NOW.isoformat()
        save_json("digest.json", d)
        health["llm-digest"] = dict(name="LLM digest", ok=True, items=1)
    except Exception as e:
        health["llm-digest"] = dict(name="LLM digest", ok=False, error=str(e)[:100], items=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="feeds,github,hf,trends,community,agentreach,digest")
    only = set(ap.parse_args().only.split(","))
    # preserve previous health for steps we skip
    _feed_ids = {f["id"] for f in C.FEEDS}
    health.update({k: v for k, v in load_json("meta.json", {}).get("health", {}).items()
                   if k not in _feed_ids and k in ("hn", "hf-papers", "github", "huggingface", "google-trends", "bilibili", "v2ex", "llm-digest") or k.startswith("agent-reach")})
    steps = [("hf", collect_hf), ("github", collect_github), ("trends", collect_trends), ("community", collect_community), ("agentreach", collect_agentreach)]
    with cf.ThreadPoolExecutor(3) as ex:  # independent network steps in parallel
        futs = [ex.submit(fn) for name, fn in steps if name in only]
        items = collect_feeds() if "feeds" in only else load_json("feed.json", {}).get("items", [])
        for f in futs:
            try:
                f.result()
            except Exception as e:
                log("step failed:", e)
    meta = analytics(items)
    if "digest" in only:
        llm_digest(items, meta)
        save_json("meta.json", {**meta, "health": health})
    log("done", len(items), "items")


if __name__ == "__main__":
    main()
