# Instructions for AI agents working on this repo

Goal: a self-refreshing AI-intelligence dashboard hosted on GitHub Pages.

- `collector/config.py` — all sources, topics, watchlists. **Add a source = add one dict to `FEEDS`.**
- `collector/collect.py` — fetches everything, writes `docs/data/*.json`. Every source must fail soft.
- `docs/` — static dashboard (no build step). Reads `docs/data/*.json`.
- `.github/workflows/collect.yml` — cron every 3h: collect → commit data → deploy Pages.
- Agent Reach (https://github.com/Panniantong/Agent-Reach) is installed in CI **from GitHub, never PyPI** and
  used via `agent-reach youtube|bilibili|github ...` for sources that need a dedicated tool.
- Never add scrapers that bypass logins/captchas or violate a site's terms; use public feeds/APIs.
- `writer/write_posts.py` — picks top stories (any language), asks the Claude Code CLI (OAuth tokens from the account pool
  `CLAUDE_TOKEN_1..5`, never API keys) for ORIGINAL English drafts that cite their sources, writes markdown to the website repo.
  Rules: facts only from supplied material, no copying, always list sources, default `draft: true`.
- `.github/workflows/write-blog.yml` — runs right after every successful Collect & Deploy (every 3 h; switch to a cron later): write → push to the website repo (`TARGET_REPO` var + `TARGET_REPO_TOKEN` secret)
  → Cloudflare Pages builds it. `site-template/` is the starter for that website repo.
- Never print or commit tokens. Status files in `docs/data/pipeline.json` must contain account *labels* only (account-1…).
- **Article writer (brief -> article)** — `briefs/<batch>/<topic>.json` → `agents/*.py` → `articles/<batch>-<topic>.md` (`status: pending|skipped` only; publishing is NOT part of this repo's writer).
  Workflow `.github/workflows/write-articles.yml`; settings in `config.json`; house rules in `prompts/article.md`; style skills in `.claude/skills/*/SKILL.md`; schema in `briefs/README.md`.
  Uses `anthropics/claude-code-action` with the same OAuth secrets as the blog writer (`CLAUDE_TOKEN_1..3`; `CLAUDE_CODE_OAUTH_TOKEN[_2/_3]` also accepted) — never API keys. Tests: `python -m unittest discover -s tests`.
- Collection uses ONLY free public sources (RSS, public APIs, GitHub); never Claude tokens or paid APIs. Claude tokens are for the writer only.
- Pipeline tab (`docs/app.js`) is a Make-style board fed by `meta.json` (runs, timings), `pipeline.json` (writer runs, posts with `url`/`live`/`category`).
