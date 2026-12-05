# Website repo template (Cloudflare Pages)

Copy everything in this folder into your **website repository** (the one AI-xplorekit pushes drafts to).

1. Cloudflare dashboard → **Workers & Pages → Create → Pages → Connect to Git** → pick the website repo.
2. Build command: `pip install -r requirements.txt && python build.py` · Output directory: `dist`
3. Environment variables: `SITE_URL` = your final URL, `SITE_NAME` = blog name, `PYTHON_VERSION` = `3.12`
   (and `INCLUDE_DRAFTS=1` for *Preview* only, so you can read drafts on preview URLs but not on production).
4. Posts arrive in `content/posts/*.md` with `draft: true`. Change it to `false` (or set the writer to `publish` mode) to go live.
