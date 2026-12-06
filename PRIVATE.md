# Keeping the dashboard private

GitHub Pages sites are always public (private Pages needs GitHub Enterprise Cloud), so this repo does **not** deploy to Pages.
The workflows only collect data and commit `docs/data/*.json`. Serve `docs/` privately instead:

1. Make the repo **private** (Settings → General → Danger Zone → Change visibility). Actions minutes on free private repos are limited (2,000/month); if you run low, lower the cron frequency in `.github/workflows/collect.yml`.
2. Settings → Pages → **Unpublish site** (removes the old public URL).
3. Cloudflare → Workers & Pages → Create → Pages → Connect to Git → this repo. Build command: *(none)*, output directory: `docs`.
4. Cloudflare Zero Trust → Access → Applications → Self-hosted → protect that Pages domain (and `*.pages.dev` previews) with a policy that allows only your email(s).
