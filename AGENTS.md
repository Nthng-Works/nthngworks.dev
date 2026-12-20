# Project workflow

This repository is the source of truth for nthngworks.dev and its private VPS dashboard.

- Change the source here, run `python tests/check.py` and `node --check site/app.js` when that file exists, commit, and push to GitHub `main` BEFORE deploying any source to the VPS.
- The VPS fetches and deploys GitHub `main` automatically. Do not copy uncommitted source directly to live application directories.
- Never commit dashboard credentials, API tokens, SSH keys, live metrics, access logs, or databases. Runtime credentials remain on the VPS.
- Preserve the existing Caddy routes and authentication. Homepage deployment must not expose the dashboard's private metrics.
- Preserve the support@nthngworks.dev contact, GitHub/Discord links, and legal pages unless explicitly asked to change them.
- Use buildless HTML/CSS/JavaScript for the homepage and standard-library Python for monitoring. Keep the public site dependency-free.
