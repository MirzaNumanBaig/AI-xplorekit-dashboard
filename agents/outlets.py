"""Outlet normalisation + the coverage gate.

A brief looks like (see briefs/README.md):
  {"topic": ..., "stories": [{"headline": ..., "outlets": [{"name": "Reuters", "url": "https://..."}, ...]}, ...]}
Outlets are compared by a normalised key: the registrable domain's first label when a URL is known
(`www.reuters.com` -> `reuters`, `bbc.co.uk` -> `bbc`), otherwise the lower-cased alphanumeric name with a few aliases.
"""
import re
from urllib.parse import urlparse

_SECOND_LEVEL = {"co", "com", "org", "net", "gov", "ac", "edu"}
_ALIASES = {"bbcnews": "bbc", "nyt": "nytimes", "newyorktimes": "nytimes", "thenewyorktimes": "nytimes",
            "wsj": "wsj", "wallstreetjournal": "wsj", "thewallstreetjournal": "wsj", "ft": "ft", "financialtimes": "ft",
            "theverge": "verge", "thenextweb": "tnw", "thewashingtonpost": "washingtonpost", "wapo": "washingtonpost",
            "theguardian": "guardian", "thetimes": "thetimes", "associatedpress": "apnews", "ap": "apnews", "apnews": "apnews"}


def _host_key(host):
    host = host.lower().split(":")[0]
    labels = [l for l in host.split(".") if l and l not in ("www", "m", "amp", "edition", "mobile")]
    if len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in _SECOND_LEVEL:
        return labels[-3]
    if len(labels) >= 2:
        return labels[-2]
    return labels[0] if labels else ""


def outlet_key(outlet):
    """outlet: dict(name,url) | url string | name string."""
    name, url = "", ""
    if isinstance(outlet, dict):
        name, url = str(outlet.get("name") or outlet.get("outlet") or ""), str(outlet.get("url") or "")
    else:
        s = str(outlet).strip()
        if re.match(r"^(https?://|www\.)", s) or re.fullmatch(r"[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)+(/.*)?", s):
            url = s if "//" in s else "//" + s
        else:
            name = s
    if url:
        host = urlparse(url if "//" in url else "//" + url).netloc
        k = _host_key(host)
        if k:
            return _ALIASES.get(k, k)
    k = re.sub(r"[^a-z0-9]+", "", name.lower())
    return _ALIASES.get(k, k)


def story_outlets(story):
    return {k for k in (outlet_key(o) for o in story.get("outlets", [])) if k}


def best_story_count(brief):
    return max((len(story_outlets(s)) for s in brief.get("stories", [])), default=0)


def brief_outlets(brief):
    out = set()
    for s in brief.get("stories", []):
        out |= story_outlets(s)
    return out


def qualifies(brief, min_outlets=2, single_source_ok=()):
    """True when one story was covered by >= min_outlets distinct outlets, or by a trusted (allow-listed) outlet."""
    if best_story_count(brief) >= int(min_outlets):
        return True
    trusted = {outlet_key(x) for x in single_source_ok}
    trusted.discard("")
    return any(story_outlets(s) & trusted for s in brief.get("stories", []))
