#!/usr/bin/env bash
# VM MariaDB .112 — arranque automático tras reinicio
set -euo pipefail

if command -v systemctl >/dev/null 2>&1; then
  sudo systemctl enable mariadb 2>/dev/null || sudo systemctl enable mysql 2>/dev/null || true
  sudo systemctl start mariadb 2>/dev/null || sudo systemctl start mysql 2>/dev/null || true
  systemctl is-active mariadb 2>/dev/null || systemctl is-active mysql 2>/dev/null || true
  echo "OK: MariaDB/MySQL habilitado al boot"
else
  echo "systemctl no disponible"
  exit 1
fi
