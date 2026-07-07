# AGENTS.md

## Cursor Cloud specific instructions

This is a Python monorepo (`portfolio-analyzer`) — a Telegram-controlled portfolio reporter.
Components: `apps/api` (FastAPI + DB models/services, port 8000), `apps/bot` (Telegram bot),
`packages/quant_engine` (quant/news/email logic), `jobs/` (CLI macro-email worker).
Standard dev commands live in the `Makefile` and `README.md` — use those; notes below cover only
non-obvious environment caveats for this cloud VM.

### Services

| Service | Command | Notes |
|---------|---------|-------|
| PostgreSQL | `sudo pg_ctlcluster 16 main start` | Required by API, bot, jobs, and integration tests. See DB note below. |
| FastAPI API (optional) | `make api` (port 8000, `/health`, `/docs`) | Personal mode — no auth header needed; requests auto-create a `dev-user`. |
| Telegram bot (primary) | `make bot` | Needs real `TELEGRAM_BOT_TOKEN` + `TELEGRAM_ALLOWED_CHAT_ID`; external creds, not set here. |
| Macro-email job (optional) | `python3 jobs/send_macro_report.py` | Needs Qwen + Gmail creds + outbound internet. |

### PostgreSQL (no Docker in this VM)

Docker is not available, so Postgres runs natively instead of via `docker-compose.yml`.
It is NOT auto-started on boot — start it each session with `sudo pg_ctlcluster 16 main start`.
The dev role/database (`portfolio` / `portfolio`, db `portfolio_analyzer`, matching
`docker-compose.yml`) already exist in the persisted data dir. If ever missing, recreate idempotently:

```bash
sudo -u postgres psql -tc "SELECT 1 FROM pg_roles WHERE rolname='portfolio'" | grep -q 1 || sudo -u postgres psql -c "CREATE ROLE portfolio LOGIN PASSWORD 'portfolio'"
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname='portfolio_analyzer'" | grep -q 1 || sudo -u postgres createdb -O portfolio portfolio_analyzer
```

### Gotchas

- `python` is not on PATH (only `python3`). The `Makefile` `bot` and `macro-email` targets call
  bare `python` — run the module with `python3` directly, or add a `python`→`python3` shim.
- pip installs console scripts (`pytest`, `ruff`, `uvicorn`, `alembic`) to `~/.local/bin`, which is
  added to PATH in `~/.bashrc`.
- `.env` is git-ignored; `cp .env.example .env` if it is missing. Tests do not require it (the
  DB URL default already matches the dev credentials), but the bot/reports read it.
- The `.env.example` ships a placeholder `GMAIL_RECIPIENT=you@gmail.com`. If you fill in real Gmail
  creds but leave that placeholder, reports are emailed to `you@gmail.com`. Remove the line (it
  falls back to `GMAIL_ADDRESS`) or set it to a real recipient.
- Tables are auto-created at API/bot startup (`init_db`); `alembic upgrade head` is optional.
- External network is required for real report generation (yfinance, GNews, Qwen/DashScope, Gmail).
