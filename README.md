# AI-xplorekit Dashboard

Live AI intelligence dashboard — news, Google Trends, GitHub & Hugging Face activity, models (video / image / audio /
captions / lip-sync / open vs hosted), China, NVIDIA, mobile AI and monetization. Refreshed every 3 hours by GitHub Actions.

**Dashboard:** https://mirzanumanbaig.github.io/AI-xplorekit-dashboard/  
**Run history / live scraping logs:** the *Actions* tab → *Collect & Deploy*  
**Raw data:** `docs/data/*.json` (committed on every run, so `git log` shows the data history)

## How it works
`collector/collect.py` → `docs/data/*.json` → static page in `docs/` → GitHub Pages. See `AGENTS.md` and `collector/config.py`.

## One-time setup
1. Settings → Pages → Source: **GitHub Actions**
2. (optional) Settings → Secrets → `ANTHROPIC_API_KEY` to enable the AI-written weekly briefing.
