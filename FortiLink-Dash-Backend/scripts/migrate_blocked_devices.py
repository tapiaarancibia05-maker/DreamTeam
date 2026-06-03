#!/usr/bin/env python3
"""Crea tabla blocked_devices (auditoría de bloqueos SOC / analytics)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env
from app.db import db_connection, get_db_config

DDL = """
CREATE TABLE IF NOT EXISTS blocked_devices (
  id INT AUTO_INCREMENT PRIMARY KEY,
  block_type ENUM('ip','mac','url','user') NOT NULL,
  target_value VARCHAR(512) NOT NULL,
  status ENUM('active','released') NOT NULL DEFAULT 'active',
  reason VARCHAR(64) NOT NULL DEFAULT 'manual',
  comment VARCHAR(512) DEFAULT '',
  source VARCHAR(64) NOT NULL DEFAULT 'soc_panel',
  blocked_by VARCHAR(120) DEFAULT NULL,
  fortigate_applied TINYINT(1) NOT NULL DEFAULT 0,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  released_at TIMESTAMP NULL DEFAULT NULL,
  INDEX idx_status_type (status, block_type),
  INDEX idx_target (target_value(191)),
  INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
"""


def main() -> None:
    load_env()
    cfg = get_db_config()
    if not cfg:
        print("ERROR: DB no configurada")
        sys.exit(1)
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(DDL)
        conn.commit()
    print("OK: tabla blocked_devices lista.")


if __name__ == "__main__":
    main()
