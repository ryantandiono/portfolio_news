#!/usr/bin/env bash
# Build and start the production bot stack on Oracle Cloud (or any VPS).
# Run from the repo root on the VM:
#   bash scripts/deploy-oracle.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT}"

COMPOSE_FILE="docker-compose.prod.yml"

if [[ ! -f .env ]]; then
  echo "Missing .env — copy and edit .env.production.example first:"
  echo "  cp .env.production.example .env"
  exit 1
fi

if ! grep -q 'TELEGRAM_BOT_TOKEN=.\+' .env 2>/dev/null; then
  echo "Set TELEGRAM_BOT_TOKEN in .env before deploying."
  exit 1
fi

if grep -q 'change-me-to-a-long-random-password' .env 2>/dev/null; then
  echo "Change POSTGRES_PASSWORD and DATABASE_URL in .env before deploying."
  exit 1
fi

echo "==> Building and starting production stack"
docker compose -f "${COMPOSE_FILE}" up -d --build

echo "==> Service status"
docker compose -f "${COMPOSE_FILE}" ps

echo
echo "Deploy complete. Useful commands:"
echo "  docker compose -f ${COMPOSE_FILE} logs -f bot"
echo "  docker compose -f ${COMPOSE_FILE} ps"
echo "  docker compose -f ${COMPOSE_FILE} restart bot"
