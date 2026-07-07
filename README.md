# Portfolio Telegram Reporter

Telegram-controlled portfolio tracker with a Python quant engine, AI macro briefings, and Gmail delivery. Update holdings from your phone, then run `/report` to generate an institutional-style market briefing from live Yahoo Finance data and news.

**Tech stack:** Python 3.10+, FastAPI, python-telegram-bot, PostgreSQL, SQLAlchemy, Alembic, pandas/yfinance, GNews, Qwen (DashScope), Gmail SMTP, Docker

## Architecture

```text
Telegram bot (apps/bot)
    → shared DB services (apps/api)
        → quant engine (packages/quant_engine)
            → yfinance prices, GNews headlines, Qwen summarization
                → HTML macro report → Gmail SMTP
```

The bot imports shared services directly — it does not call the HTTP API. The FastAPI app is optional for tests and experimentation.

## Monorepo layout

```text
portfolio_news/
├── apps/
│   ├── api/              # DB models, services, optional FastAPI endpoints
│   └── bot/              # Telegram bot command interface
├── packages/
│   └── quant_engine/     # pandas/yfinance math, GNews, Qwen, Gmail send
├── alembic/              # Database migrations
├── jobs/                 # CLI macro email worker
├── tests/                # API, bot, job, integration, and quant tests
├── pyproject.toml
└── docker-compose.yml
```

## Features

- Stores live portfolio holdings in PostgreSQL
- Updates positions from Telegram with `/set`, `/buy`, and `/sell`
- Calculates mark-to-market values, weights, and risk context via yfinance
- Summarizes relevant market news with Qwen and GNews
- Delivers HTML macro reports through Gmail SMTP on `/report`
- Optional CLI job (`make macro-email`) for cron-based delivery

## Quick start

### Prerequisites

- Python **3.10+** (see `.python-version`)
- Docker (for Postgres)
- A Telegram bot token from [@BotFather](https://t.me/BotFather)
- Your Telegram chat ID, for example from [@userinfobot](https://t.me/userinfobot)
- DashScope API key for Qwen macro briefings
- Gmail app password for SMTP delivery

### 1. Setup

```bash
cd portfolio_news
cp .env.example .env
pip install -e ".[dev]"
docker compose up -d postgres
```

Optional migrations for a clean schema:

```bash
alembic upgrade head
```

Tables are also created at startup for local development.

### 2. Configure `.env`

```env
DATABASE_URL=postgresql+asyncpg://portfolio:portfolio@localhost:5432/portfolio_analyzer

TELEGRAM_BOT_TOKEN=your_botfather_token
TELEGRAM_ALLOWED_CHAT_ID=123456789

QWEN_API_KEY=your_dashscope_key
QWEN_MODEL=qwen3.6-flash
QWEN_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1

GMAIL_ADDRESS=you@gmail.com
GMAIL_APP_PASSWORD=your_gmail_app_password
GMAIL_RECIPIENT=you@gmail.com
```

`TELEGRAM_ALLOWED_CHAT_ID` locks the bot to your Telegram account. Messages from any other chat are rejected.

### 3. Run the bot

```bash
make bot
```

The bot uses long polling. For local dev, keep `make bot` running on your laptop. For **24/7 access from your phone**, deploy to Oracle Cloud — see [docs/oracle-cloud.md](docs/oracle-cloud.md).

```bash
make prod-up    # on the VM after configuring .env
```

## Deploy 24/7 on Oracle Cloud (free tier)

1. Create an Oracle Always Free Ubuntu VM.
2. Run `sudo bash scripts/oracle-setup.sh` on the VM.
3. Copy `.env.production.example` → `.env` and fill in secrets.
4. Run `bash scripts/deploy-oracle.sh` or `make prod-up`.

Full step-by-step: **[docs/oracle-cloud.md](docs/oracle-cloud.md)**

Stop `make bot` on your laptop once Oracle is live — Telegram allows only one polling connection per bot token.

## Telegram commands

| Command | Example | What it does |
|---------|---------|--------------|
| `/start` | `/start` | Shows available commands |
| `/holdings` | `/holdings` | Live USD values, share/lot counts, and portfolio weights |
| `/set` | `/set AAPL 10, MSFT 5, VTI 20` | Replace the full portfolio (quantities are shares/lots, not dollars) |
| `/buy` | `/buy AAPL 5` | Add shares/lots to a position |
| `/sell` | `/sell MSFT 2` | Reduce shares/lots; removes the row if quantity reaches zero |
| `/report` | `/report` | Runs the macro report and sends it to Gmail |

Trade commands only update holdings. They do not email a report. Use `/report` when you want the Gmail briefing.

**Important:** `/set`, `/buy`, and `/sell` store **share or lot counts**, not dollar amounts. For Indonesian `.JK` tickers, quantity means lots (100 shares each). Use `/holdings` to see live USD values and weights.

## Macro email job

Send the macro briefing from your current live holdings without Telegram:

```bash
make macro-email
```

Optional weekday cron:

```cron
0 7 * * 1-5 cd /path/to/portfolio_news && make macro-email
```

## Optional API

```bash
make api
```

Health check: http://localhost:8000/health

## Tests

```bash
make test
```

Integration tests need Postgres on `localhost:5432` with the dev credentials from `docker-compose.yml`.

## Configuration reference

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `TELEGRAM_BOT_TOKEN` | Yes (bot) | Token from BotFather |
| `TELEGRAM_ALLOWED_CHAT_ID` | Yes (bot) | Your Telegram chat ID; all other chats blocked |
| `QWEN_API_KEY` | Yes (reports) | DashScope key from Alibaba Cloud Model Studio |
| `QWEN_MODEL` | No | Defaults to `qwen3.6-flash` |
| `QWEN_BASE_URL` | No | DashScope endpoint — do **not** use `api.openai.com` |
| `GMAIL_ADDRESS` | Yes (reports) | Gmail sender address |
| `GMAIL_APP_PASSWORD` | Yes (reports) | Gmail app password (not your login password) |
| `GMAIL_RECIPIENT` | No | Recipient; defaults to sender when blank |
| `BENCHMARK_VOLATILITY_PCT` | No | Benchmark vol for report context (default `16.0`) |

## Security

- **Never commit `.env`** — it holds your bot token, API keys, and Gmail credentials.
- **Dev Docker credentials** (`portfolio` / `portfolio`) in `docker-compose.yml` are for local use only. Do not expose that compose stack to the internet.
- **Production:** use strong passwords in `.env` on your VM (see `.env.production.example`).

## License

MIT — see [LICENSE](LICENSE).
