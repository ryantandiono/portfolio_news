# Deploy on Oracle Cloud Always Free (24/7 Telegram bot)

Run the portfolio Telegram bot on a free Oracle Cloud VM so it stays up when your laptop is off. The bot uses **outbound** Telegram polling — you do not need to open HTTP ports for Telegram.

## What runs on the VM

| Service | Purpose |
|---------|---------|
| `postgres` | Stores your holdings |
| `bot` | Telegram commands (`/holdings`, `/buy`, `/report`, etc.) |

Both restart automatically after reboot or crash (`restart: unless-stopped`).

## 1. Create the Oracle VM

1. Sign up at [Oracle Cloud](https://www.oracle.com/cloud/free/) (Always Free tier).
2. Create a **Compute Instance**:
   - Shape: **Ampere A1** (ARM) or AMD — Always Free eligible
   - OS: **Ubuntu 22.04**
   - Add your SSH public key
   - Assign a public IP
3. In **Networking → Security List**, ensure **SSH (port 22)** is allowed from your IP (or temporarily `0.0.0.0/0` for setup, then lock down).
4. No other inbound ports are required for the bot.

SSH in:

```bash
ssh ubuntu@YOUR_VM_PUBLIC_IP
```

## 2. Bootstrap the VM (one time)

On the VM:

```bash
git clone <your-repo-url> ~/portfolio_news
cd ~/portfolio_news
sudo bash scripts/oracle-setup.sh
```

Log out and back in (or `newgrp docker`) so your user can run Docker without `sudo`.

## 3. Configure secrets

```bash
cd ~/portfolio_news
cp .env.production.example .env
nano .env
```

Set at minimum:

- `POSTGRES_PASSWORD` — long random password
- `DATABASE_URL` — same password, host must be `postgres` (not `localhost`)
- `TELEGRAM_BOT_TOKEN` — from [@BotFather](https://t.me/BotFather)
- `TELEGRAM_ALLOWED_CHAT_ID` — from [@userinfobot](https://t.me/userinfobot)
- `QWEN_API_KEY`, `GMAIL_*` — for `/report` emails

Example `DATABASE_URL`:

```env
DATABASE_URL=postgresql+asyncpg://portfolio:YOUR_STRONG_PASSWORD@postgres:5432/portfolio_analyzer
```

## 4. Deploy

```bash
bash scripts/deploy-oracle.sh
```

Or via Makefile:

```bash
make prod-up
```

Check logs:

```bash
make prod-logs
```

## 5. Use from your phone

Open Telegram and message your bot:

- `/start` — confirm it responds
- `/holdings` — live portfolio view
- `/report` — Gmail macro briefing on demand

The bot runs 24/7 as long as the VM is up.

**Important:** Stop the local bot on your laptop (`Ctrl+C` on `make bot`) before using the Oracle deployment. Telegram allows only one active polling connection per bot token.

## Updating after code changes

On the VM:

```bash
cd ~/portfolio_news
git pull
make prod-up
```

## Useful commands

```bash
make prod-ps        # container status
make prod-logs      # follow bot logs
make prod-restart   # restart bot only
make prod-down      # stop stack (holdings stay in Docker volume)
```

## Move holdings from your laptop

Holdings on your laptop Postgres are **not** on Oracle automatically. Options:

**A. Re-enter via Telegram (easiest)**  
Send `/set ...` once from your phone on the new bot.

**B. Copy the database (keeps exact data)**  
On your laptop:

```bash
docker compose exec -T postgres pg_dump -U portfolio portfolio_analyzer > holdings_backup.sql
scp holdings_backup.sql ubuntu@YOUR_VM_IP:~/portfolio_news/
```

On the VM (after first `make prod-up`):

```bash
docker compose -f docker-compose.prod.yml exec -T postgres \
  psql -U portfolio portfolio_analyzer < holdings_backup.sql
```

## Costs and limits

- Oracle **Always Free** ARM VM: $0/month if you stay within free tier limits.
- Outbound bandwidth for Telegram, Yahoo Finance, GNews, Qwen, and Gmail is typically small for personal use.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Bot not responding | `make prod-logs` — check for token/DB errors |
| `/report` fails on Qwen | Use DashScope URL/key, not OpenAI |
| Permission denied on Docker | `newgrp docker` or log out/in after `oracle-setup.sh` |
| Lost holdings after `prod-down` | Data is in Docker volume `pgdata`; don't run `docker volume rm` |

## Security notes

- Change the default Postgres password in `.env`.
- Do not commit `.env` to git.
- Restrict Oracle security list SSH to your home IP when possible.
- Postgres is **not** exposed to the public internet in `docker-compose.prod.yml`.
