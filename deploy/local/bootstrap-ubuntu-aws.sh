#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
sudo apt-get update -qq
sudo apt-get install -y -qq python3-venv python3-pip default-mysql-client curl ca-certificates gnupg
if ! command -v node >/dev/null 2>&1 || [[ "$(node -v 2>/dev/null || echo 0)" != v20* ]]; then
  curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
  sudo apt-get install -y -qq nodejs
fi
echo "OK bootstrap ubuntu: python3 node=$(node -v) npm=$(npm -v)"
