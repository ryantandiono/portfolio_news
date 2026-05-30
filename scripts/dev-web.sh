#!/usr/bin/env bash
# Use Node 20+ for Next.js 15 (avoids conda/base Node 16 on PATH).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/apps/web"

if [ -s "${NVM_DIR:-$HOME/.nvm}/nvm.sh" ]; then
  export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
  # shellcheck source=/dev/null
  . "$NVM_DIR/nvm.sh"
  nvm use 2>/dev/null || nvm install 20
fi

NODE_MAJOR="$(node -p "process.versions.node.split('.')[0]")"
if [ "$NODE_MAJOR" -lt 18 ]; then
  echo "Error: Node.js 18+ required for Next.js (found $(node -v))."
  echo "If you use nvm, run from the project root:"
  echo "  nvm install 20"
  echo "  nvm use 20"
  echo "Then run: make web"
  exit 1
fi

if [ "${1:-}" = "install" ]; then
  exec npm install
fi

exec npm run dev
