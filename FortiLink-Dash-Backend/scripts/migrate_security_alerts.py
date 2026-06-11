#!/usr/bin/env python3
"""Crea tabla security_alerts (§9 alertas violación seguridad)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env
from app.db import db_connection, get_db_config

DDL = """
CREATE TABLE IF NOT EXISTS security_alerts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  alert_type VARCHAR(32) NOT NULL,
  rule_id VARCHAR(16) NOT NULL,
  severity ENUM('low','medium','high','critical') NOT NULL DEFAULT 'medium',
  user_label VARCHAR(120) DEFAULT NULL,
  src_ip VARCHAR(45) DEFAULT NULL,
  mac VARCHAR(32) DEFAULT NULL,
  target VARCHAR(512) DEFAULT NULL,
  message VARCHAR(1024) NOT NULL,
  source ENUM('evaluator','ingest','manual') NOT NULL DEFAULT 'evaluator',
  status ENUM('open','acked','resolved') NOT NULL DEFAULT 'open',
  note VARCHAR(512) DEFAULT '',
  resolved_by VARCHAR(120) DEFAULT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  acked_at TIMESTAMP NULL DEFAULT NULL,
  resolved_at TIMESTAMP NULL DEFAULT NULL,
  INDEX idx_status_severity (status, severity),
  INDEX idx_rule_dedup (rule_id, user_label(64), target(191), created_at),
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
    print("OK: tabla security_alerts lista.")


if __name__ == "__main__":
    main()
