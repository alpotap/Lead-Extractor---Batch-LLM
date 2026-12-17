# Deploying Lead Extractor online

This covers taking the app from local/LAN use to a real host reachable over the internet:
login, secrets, Docker, automatic HTTPS, the one setting to change for your domain, and backups.

If you just want to run it locally or on your LAN, none of this is needed — see the main
[README](../README.md) instead.

## 1. Login

Nothing requires a login by default (same as always, for local/LAN use). Set
`LEAD_EXTRACTOR_AUTH_PASSWORD` in `.env` to turn it on — every route then requires a signed
session cookie, issued by posting the password to `/login`. It's a single shared password, not
per-user accounts, since this is a single-user app. **Set this before you expose the app to the
internet** — without it, anyone who finds the URL can read, edit, or delete every record.

Also set `LEAD_EXTRACTOR_SESSION_SECRET` (generate one with
`python -c "import secrets; print(secrets.token_hex(32))"`) and keep it the same across
restarts/redeploys — if it changes, everyone's session cookie stops verifying and they're logged
out. Without it, the app generates and persists a random one to `config/.session_secret`, which
only survives restarts if that path is actually on a persistent volume; a plain Docker container
rebuild would otherwise generate a new one, logging everyone out, which is exactly why you
should set this explicitly once you're not just testing locally.

Log out from Settings → the "Log out" link next to "Rebuild from saved data" (only shown once
login is enabled).

## 2. Where to put the secret (Oracle Cloud / Render / Railway / Fly.io)

**Don't put your AI endpoint's API key in `config/secrets.json` on a hosted box.** That file is
plaintext on disk; on any of these platforms you set environment variables instead, through
their dashboard or CLI, and the app reads them directly — nothing is ever written to a file:

- `LEAD_EXTRACTOR_API_KEY` — overrides `config/secrets.json`'s key for your AI endpoint (NVIDIA,
  Groq, OpenAI-compatible, etc.)
- `LEAD_EXTRACTOR_AUTH_PASSWORD` / `LEAD_EXTRACTOR_SESSION_SECRET` — see above

Where to set them per platform:
- **Oracle Cloud** (a plain VM, not a PaaS): there's no platform-level secret store — put them
  in `.env` next to `docker-compose.yml` on the VM itself (root-only permissions), which is what
  this repo's Docker setup already expects. `chmod 600 .env`.
- **Render**: Dashboard → your service → **Environment** → Add Environment Variable.
- **Railway**: Project → your service → **Variables** tab.
- **Fly.io**: `fly secrets set LEAD_EXTRACTOR_API_KEY=... LEAD_EXTRACTOR_AUTH_PASSWORD=...`
  (these become environment variables inside the machine; they're encrypted at rest on Fly's
  side, which is a bit better than a `.env` file sitting on a VM's disk).

All of them land in the container as plain environment variables either way — `os.environ` is
the one interface `services/storage.py` and `services/auth.py` read from, regardless of which
platform set it.

## 3. Docker

Everything runs in Docker now — the `Dockerfile` builds from the official Playwright Python
image (so headless Chromium, used for fetching profile/company pages, works without hand-rolling
system dependencies), installs `requirements.txt`, and reinstalls the matching Chromium build
afterward in case pip resolved a newer Playwright than the base image shipped with.

```bash
docker compose up --build        # local test: http://localhost:8502
```

This alone is enough to try the whole thing locally. Data persists in the `leaddata` named
volume (mounted at `/data`, which `LEAD_EXTRACTOR_DATA_PATH` in the compose file points the app
at) — `docker compose down` doesn't lose it; `docker compose down -v` would.

To edit anything by hand inside the data volume, or to migrate an existing local `~/LeadData`
folder in: copy it into the volume (`docker cp ./LeadData/. <container>:/data`), or point
`LEAD_EXTRACTOR_DATA_PATH` at a bind mount of your existing folder instead of the named volume.

## 4. Automatic HTTPS (Caddy)

The `caddy` service in `docker-compose.yml` fronts the app and gets a Let's Encrypt certificate
by itself — no certbot, no manual renewal, nothing to click through. It only runs with the `prod`
profile, once you actually have a domain:

```bash
docker compose --profile prod up --build -d
```

For this to work:
1. `LEAD_EXTRACTOR_DOMAIN` is set in `.env` (see #5 below).
2. That domain's DNS A/AAAA record points at this machine's public IP.
3. Ports 80 and 443 are open to the internet (your cloud provider's firewall/security group,
   not just the OS firewall).

`deploy/Caddyfile` is the entire config — one domain, one `reverse_proxy` line. Caddy requests
the cert on first request to that domain and renews it automatically from then on.

Until you have a domain, just use `docker compose up` (no `--profile prod`) and reach the app
directly at `http://<server-ip>:8502` for testing — that port is bound to `127.0.0.1` only in
the compose file, though, so from a cloud VM you'd need an SSH tunnel
(`ssh -L 8502:localhost:8502 user@server`) rather than hitting it directly; it's intentionally
not exposed publicly, since the point of Caddy is to be the only thing the internet reaches.

## 5. The domain / subdomain setting

**One line to edit before you deploy for real:** `LEAD_EXTRACTOR_DOMAIN` in `.env`, e.g.:

```
LEAD_EXTRACTOR_DOMAIN=leads.example.com
```

This single value does three things at once:
- Caddy requests its Let's Encrypt certificate for exactly this domain (see #4).
- The app restricts CORS to `https://<this domain>` instead of the permissive wildcard it uses
  for local/LAN use — needed once a login cookie exists, since wildcard-origin CORS plus
  credentialed requests would otherwise let any site a logged-in user visits read this app's API
  responses.
- It's the URL you'll actually use day to day.

Leave it blank for local Docker testing; nothing else needs to change elsewhere in the repo when
you do set it.

## 6. Backups

`scripts/backup.py` writes a single timestamped zip in the exact same format as Settings → Data
archive → "Download data archive" — meaning a backup from this script can be restored from that
same Settings panel, no separate tooling needed.

**One-off, by hand:**
```bash
python scripts/backup.py              # keeps the last 14 by default
python scripts/backup.py --keep 30    # override retention for this run
```

**Automatic, no interference needed:** `docker-compose.yml`'s `backup` service runs
`scripts/backup_scheduler.py`, a small loop with no cron/systemd dependency — it just sleeps
until the next scheduled time and runs the backup, logging each attempt to stdout
(`docker compose logs backup`). It's part of the `prod` profile, so it starts automatically
alongside Caddy:
```bash
docker compose --profile prod up -d
```
Schedule it via `.env`:
```
LEAD_EXTRACTOR_BACKUP_HOUR_UTC=3    # time of day, UTC
LEAD_EXTRACTOR_BACKUP_KEEP=14       # how many archives to keep
```

Backups land in their own `backups` Docker volume (`/backups` inside the container) — a
*separate* volume from the data itself (`leaddata`), so losing one doesn't take out the other.

**Not using Docker?** Run `scripts/backup_scheduler.py` as a background process, or wire
`scripts/backup.py` to cron/systemd instead:
```cron
0 3 * * * cd /path/to/Lead-Extractor---Batch-LLM && python scripts/backup.py
```
or a systemd timer (`backup.service` running `ExecStart=python /path/scripts/backup.py`, paired
with a `backup.timer` set to `OnCalendar=daily`).

**Restoring:** open Settings → Data archive → **Restore from archive**, and pick the backup zip
(`<data folder>/../lead-extractor-backups/lead-extractor-backup-*.zip` locally, or copy one out
of the `backups` volume: `docker cp <container>:/backups/<file>.zip .`).

## Env var reference

| Variable | Purpose | Default |
|---|---|---|
| `LEAD_EXTRACTOR_AUTH_PASSWORD` | Enables login when set | unset (no login) |
| `LEAD_EXTRACTOR_SESSION_SECRET` | Signs the session cookie | random, persisted to `config/.session_secret` |
| `LEAD_EXTRACTOR_DOMAIN` | Your production domain; drives Caddy's TLS cert and CORS | unset (permissive CORS, no TLS config) |
| `LEAD_EXTRACTOR_API_KEY` | AI endpoint key; overrides `config/secrets.json` | unset |
| `LEAD_EXTRACTOR_DATA_PATH` | Where `LeadData` lives; overrides the Settings UI value | unset (falls back to Settings) |
| `LEAD_EXTRACTOR_BACKUP_DIR` | Where scheduled/manual backups are written | sibling folder of the data path |
| `LEAD_EXTRACTOR_BACKUP_HOUR_UTC` | Hour of day (UTC) the scheduler runs | `3` |
| `LEAD_EXTRACTOR_BACKUP_KEEP` | How many backup archives to retain | `14` |

See `.env.example` for a ready-to-copy template.
