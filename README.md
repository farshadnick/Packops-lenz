# PackOps PackTerm 1 v5.1.1 authenticated service

Deployable private course web app with a first-party WordPress bridge, WooCommerce product 9309 entitlement by default, optional exact TutorLMS course mode, short-lived one-use authorization codes, browser-bound state/PKCE, and server-side sessions. No production changes were performed.

**Full deployment, threat model, setup commands and staging checklist:** [README.fa.md](README.fa.md).

```bash
cp .env.example .env
chmod 600 .env
# Configure the real HTTPS origin, shared bridge key and verified entitlement policy.
docker compose config --quiet
docker compose up -d --build
curl -fsS http://127.0.0.1:8088/healthz
```

Install the included WordPress bridge plugin on staging, configure the same secret and resource ID in wp-config.php, and place a public TLS reverse proxy in front of loopback port 8088. Do not publish the offline preview or bypass the gate with public static files.


## Repository and licensed brand assets
This repository contains the authenticated service, not an anonymous HTML preview. The repository itself is public until its owner makes it private; HTTP access controls cannot prevent reading files from public Git history.
The proprietary IRANYekanX font binaries and PackOps mentor artwork are deliberately not committed here. Docker builds fetch the exact authorized owner-hosted assets over HTTPS from PackOps Lab and verify pinned SHA-256 digests. Only use the branded deployment under PackOps’ valid license. If the build host cannot access the Labs host, place your authorized copies in `static/assets/` (ignored by Git) before building; the same digest verification applies. For local Python tests, first run `python3 fetch_brand_assets.py`. Never push those binaries, the standalone offline file, `.env` or session databases to Git.
