# Instructions for AI agents working on this repo

Goal: a self-refreshing AI-intelligence dashboard hosted on GitHub Pages.

- `collector/config.py` — all sources, topics, watchlists. **Add a source = add one dict to `FEEDS`.**
- `collector/collect.py` — fetches everything, writes `docs/data/*.json`. Every source must fail soft.
- `docs/` — static dashboard (no build step). Reads `docs/data/*.json`.
- `.github/workflows/collect.yml` — cron every 3h: collect → commit data → deploy Pages.
- Agent Reach (https://github.com/Panniantong/Agent-Reach) is installed in CI **from GitHub, never PyPI** and
  used via `agent-reach youtube|bilibili|github ...` for sources that need a dedicated tool.
- Never add scrapers that bypass logins/captchas or violate a site's terms; use public feeds/APIs.
