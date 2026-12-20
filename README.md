# nthngworks.dev

A small corner of the internet for code, curiosity, and side quests.

- **Website:** https://nthngworks.dev/
- **Private VPS dashboard:** https://status.nthngworks.dev/
- **Skript Studio:** https://skript.nthngworks.dev/ (separate project)

## Source

`site/` contains the dependency-free website: dark by default, an optional remembered light theme, a browser-only mini terminal, a command palette (Ctrl/Cmd K), a pixel canvas with pointer and keyboard support, and four hidden discoveries. Terminal commands are a fixed set of browser interactions; they never execute on the server. Preferences and discoveries are stored only in local storage.

`monitor/` contains the private dashboard and host collector. It samples host and Docker metrics every 15 seconds, retains 24 hours of history, checks the websites every minute, and collects recent container logs and origin traffic summaries. Cloudflare cache hits and unique visitors are not measured.

## Publish a commission

The homepage's `/commissions` navigation link opens the client-work showcase. Published entries live in `site/commissions.json`, listed in the same order as that file. It starts empty rather than presenting invented client work.

Add an object to the JSON array with `title`, `client` (the approved public client name), `summary`, `year`, and optionally `category`, `tags`, `url`, `image`, and `imageAlt`. Use an HTTPS project URL. For a screenshot, put the image in `site/images/commissions/` and use its root-relative path, such as `/images/commissions/project-name.webp`. Without a screenshot, the card displays a code-themed cover. Projects can be showcased without a public URL.

For example, the shape of an entry is:

```json
{
  "title": "Project title",
  "client": "Approved client name",
  "summary": "What we built and what it does.",
  "year": 2026,
  "category": "WEBSITE / CUSTOM BUILD",
  "tags": ["Web development"],
  "url": "https://example.com"
}
```

Commit and push through the usual publish workflow. The VPS then publishes the updated gallery. This is a source-managed portfolio; no public upload form or new admin account is involved.

`deploy/` contains the GitHub-first deployment workflow. The VPS pulls the public repository directly; no GitHub token or SSH private key is stored here.

## Preview and check

```sh
python -m http.server 4173 --directory site
python tests/check.py
node --check site/app.js
```

Open http://localhost:4173/. No packages or build step are needed. The optional `/version.json` endpoint exists only on the deployed website.

## Publish

On Windows:

```powershell
./deploy/publish.ps1 -Message 'Describe the change'
```

This checks, commits, and pushes source to GitHub `main`. The VPS checks that branch every minute. It fetches the GitHub commit, requires a fast-forward from the previous deployed commit, validates it, backs up the current files, deploys, and checks public resources and dashboard authentication. A failed deployment restores the previous files. The same failed commit is skipped until a new commit is pushed or its failure marker is cleared.

The live `/version.json` records the deployed GitHub SHA; the short SHA appears in the footer. Source changes must reach GitHub before they reach the VPS. Changes to the deployment runner itself require reinstalling that runner from GitHub; normal site and dashboard updates are automatic.

The watcher also compares live files against content fingerprints from the deployed GitHub commit. If another tool overwrites the homepage, changes a tracked monitor file, or leaves stale site files behind, the next check restores the repository version. Matching commit metadata alone is not treated as proof that the live files are correct. Update both `sync.py` and `integrity.py` when reinstalling the runner.

Deployment adds the GitHub commit to local CSS and JavaScript URLs on every HTML page. This prevents a new page from using an old Cloudflare/browser-cached stylesheet. File fingerprints describe these deterministic deployment outputs, including their versioned asset URLs.

## VPS layout

Container names are pinned using Compose `container_name` settings. The map is in `deploy/container-names.json`: `nthng-proxy`, `nthng-website`, `nthng-dashboard`, `skript-studio`, `fps-portal`, `fps-discord-bot`, `fps-radio`, and `fps-autodj`. `deploy/rename-containers.py` validates each Compose configuration and can apply the migration without restarting existing containers. Project names, service names, volumes, and internal network aliases stay the same.

- Website: `/opt/nthngworks/site`
- Dashboard: `/opt/nthng-monitor`
- Monitor data: `/var/lib/nthng-monitor`
- GitHub checkout, backups, and deployment state: `/opt/nthngworks-deploy`
- GitHub watcher: `nthngworks-github-sync.timer` / `.service`
- Host collector: `nthng-monitor.service`

Useful commands:

```sh
sudo systemctl status nthngworks-github-sync.timer
sudo journalctl -u nthngworks-github-sync.service -n 40
sudo systemctl start nthngworks-github-sync.service
sudo cat /opt/nthngworks-deploy/deployed-commit
```

Existing Caddy routes and authentication are maintained on the VPS. They are intentionally not copied into this public repo because they contain runtime configuration and password hashes. The monitor web container has no public host port and no Docker socket. Only the separate host collector reads Docker state.

Credentials, live metrics, access logs, and databases are excluded from Git. Dashboard credentials remain root-only at `/opt/nthng-monitor/credentials.json`. Do not upload that file or the local login handout.

## Brand assets

The selected geometric wordmark and bracket-n symbol are in site/brand as transparent PNGs and outlined SVGs. The canonical download uses dark nthng, white works, and a peach dot. Website headers use the same outlined glyphs with theme-aware fills to remain readable on dark and light backgrounds. No visitor font installation is required.

