# Portfolio Analyzer

Multi-tenant SaaS for institutional-style portfolio risk analysis: allocation, correlation, volatility, Monte Carlo, and scenario stress tests.

## Monorepo layout

```text
portfolio_news/
├── apps/
│   ├── api/              # FastAPI — auth, portfolios, analysis jobs, Stripe
│   └── web/              # Next.js dashboard
├── packages/
│   └── quant_engine/     # Core pandas/yfinance math (tested)
├── alembic/              # Database migrations
├── jobs/                 # Weekly report worker (Phase 6)
├── tools/legacy/         # Original agentic cron pipeline (dev only)
├── docs/agent-skills/    # Legacy agent prompts (reference only)
├── pyproject.toml
├── requirements.lock     # Pinned Python deps (pip freeze)
└── docker-compose.yml
```

## Quick start (local MVP)

### Prerequisites

- Python **3.10+** (see `.python-version`)
- Node.js **20+** (`nvm use` reads `.nvmrc`)
- Docker (for Postgres)
- `greenlet` is required for SQLAlchemy async (listed in `pyproject.toml`)

### 1. Setup

```bash
cd portfolio_news
cp .env.example .env
pip install -e ".[dev]"

docker compose up -d postgres
```

Optional migrations (recommended for clean schema):

```bash
alembic upgrade head
```

### 2. API

```bash
make api
```

Health check: http://localhost:8000/health

With `AUTH_DISABLED=true` or `PERSONAL_MODE=true` in `.env`, a single owner user is created automatically (Pro tier, no usage limits).

**Personal mode (default):** Web password gate (`NEXT_PUBLIC_APP_PASSWORD`, default `094969` for local dev). Optional API gate: `APP_PASSWORD` + `X-App-Password` header.

### 3. Web

```bash
make install   # Python + npm deps
make web
```

Open http://localhost:3000 (password gate) → **Dashboard**. Use **Save portfolio** (creates a history snapshot), **Run analysis**, **Run Monte Carlo**, or **Email macro report**. View past saves at **History** (`/portfolios`).

### 4. Tests

```bash
make test
```

Integration tests need Postgres on `localhost:5432` (same as docker-compose).

### Automated macro email

Send the macro briefing from your **latest saved snapshot** (no API server required):

```bash
make macro-email
```

Requires Postgres, `.env` with `GMAIL_*`, and `QWEN_API_KEY`. Save at least one portfolio snapshot on the dashboard first.

Optional weekday cron (install locally):

```cron
0 7 * * 1-5 cd /path/to/portfolio_news && make macro-email
```

## API highlights

| Endpoint | Description |
|----------|-------------|
| `GET /health` | Liveness |
| `POST /analyze` | Stateless analysis (holdings JSON) |
| `POST /portfolios` | Create portfolio |
| `PUT /portfolios/{id}?create_snapshot=true` | Replace name + holdings; snapshot when `create_snapshot=true` |
| `DELETE /portfolios/{id}` | Delete portfolio |
| `POST /portfolios/{id}/analyze` | Persisted analysis; MC returns 202 + poll |
| `GET /analyses/{id}` | Poll async job |
| `POST /portfolio/macro-report/email` | On-demand institutional macro HTML briefing via Gmail |
| `GET /portfolios/{id}/snapshots` | List saved portfolio versions |
| `DELETE /portfolios/{id}/snapshots/{snapshot_id}` | Delete a saved snapshot |
| `POST /billing/checkout` | Stripe Pro checkout (disabled in personal mode) |

## Configuration

See [.env.example](.env.example):

- `PERSONAL_MODE=true` — single-user mode; no tier limits
- `AUTH_DISABLED=true` — local dev without Clerk (optional)
- `NEXT_PUBLIC_APP_PASSWORD` / `APP_PASSWORD` — web gate and optional API header
- `QWEN_API_KEY` — required for macro email briefings (Qwen 3.6 Flash)
- `QWEN_MODEL=qwen3.6-flash` — optional model override
- `QWEN_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1` — DashScope compatible endpoint
- `GMAIL_ADDRESS` / `GMAIL_APP_PASSWORD` — required for on-demand macro report email
- `GMAIL_RECIPIENT` — optional recipient (defaults to sender)
- `DATABASE_URL` — Postgres connection
- `NEXT_PUBLIC_API_URL=http://localhost:8000` — web → API
- `FREE_TIER_MONTHLY_RUNS=5` — free tier quota

## Legacy pipeline

The original **Mini-Aladdin** agentic cron lives under [`tools/legacy/`](tools/legacy/). Root copies of scout/editor/orchestrator were removed; use `tools/legacy/` only.

## License

Private / portfolio project.
