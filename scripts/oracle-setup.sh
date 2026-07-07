#!/usr/bin/env bash
# One-time bootstrap for a fresh Oracle Cloud Always Free Ubuntu VM.
# Run on the VM after SSH login:
#   curl -fsSL <raw-url>/scripts/oracle-setup.sh | bash
# Or clone the repo and run:
#   bash scripts/oracle-setup.sh

set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run as root: sudo bash scripts/oracle-setup.sh"
  exit 1
fi

echo "==> Updating packages"
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get upgrade -y

echo "==> Installing Docker"
if ! command -v docker >/dev/null 2>&1; then
  apt-get install -y ca-certificates curl gnupg
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  echo \
    "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
    $(. /etc/os-release && echo "${VERSION_CODENAME}") stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update
  apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
fi

echo "==> Enabling Docker on boot"
systemctl enable docker
systemctl start docker

echo "==> Adding current login user to docker group (if not root session user)"
TARGET_USER="${SUDO_USER:-ubuntu}"
if id "${TARGET_USER}" >/dev/null 2>&1; then
  usermod -aG docker "${TARGET_USER}" || true
fi

echo "==> Firewall: allow SSH only (bot uses outbound Telegram polling)"
if command -v ufw >/dev/null 2>&1; then
  ufw allow OpenSSH
  ufw --force enable
fi

cat <<'EOF'

Oracle VM bootstrap complete.

Next steps:
1. Log out and back in (docker group), or run: newgrp docker
2. Clone your repo, e.g.:
     git clone <your-repo-url> ~/portfolio_news
     cd ~/portfolio_news
3. Create production env:
     cp .env.production.example .env
     nano .env
   Set TELEGRAM_*, GMAIL_*, QWEN_*, and a strong POSTGRES_PASSWORD.
   Make DATABASE_URL password match POSTGRES_PASSWORD.
4. Deploy:
     bash scripts/deploy-oracle.sh
5. On your phone, message your bot: /start

No inbound ports are required for Telegram. Keep SSH (22) restricted to your IP in Oracle Cloud if possible.

EOF
