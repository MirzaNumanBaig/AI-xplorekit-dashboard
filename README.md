# AI-xplorekit Dashboard

Live AI intelligence dashboard — news, Google Trends, GitHub & Hugging Face activity, models (video / image / audio /
captions / lip-sync / open vs hosted), China, NVIDIA, mobile AI and monetization. Refreshed every 3 hours by GitHub Actions.

**Dashboard:** private — served from `docs/` by Cloudflare Pages behind Cloudflare Access (see PRIVATE.md). Not published on GitHub Pages.  
**Run history / live scraping logs:** the *Actions* tab → *Collect & Deploy*  
**Raw data:** `docs/data/*.json` (committed on every run, so `git log` shows the data history)

## How it works
`collector/collect.py` → `docs/data/*.json` → static page in `docs/` → GitHub Pages. See `AGENTS.md` and `collector/config.py`.

## Blog pipeline (Claude → website repo → Cloudflare)
`Write Blog` workflow: stories (any language) → Claude (account-token pool) → English drafts → website repo → Cloudflare Pages.
Dashboard tab **Pipeline** shows each stage live + a setup checklist; **Blog** lists the drafts.

| What | Where | Value |
|---|---|---|
| Claude accounts (1-5) | Secrets `CLAUDE_TOKEN_1…5` | output of `claude setup-token` for each account |
| Website repo | Variable `TARGET_REPO` | `owner/name` |
| Website repo write access | Secret `TARGET_REPO_TOKEN` | fine-grained PAT, *Contents: read & write* on that repo |
| Live URL (for the board) | Variable `SITE_URL` | `https://yourdomain.com` |
| Publish mode | Variable `PUBLISH_MODE` | `draft` (default) or `publish` |

Website repo starter: `site-template/` (see its README for the Cloudflare Pages settings).

## One-time setup
1. Settings → Pages → Source: **GitHub Actions**
2. (optional) Settings → Secrets → `ANTHROPIC_API_KEY` to enable the AI-written weekly briefing.
