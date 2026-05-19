#!/usr/bin/env python3
from __future__ import annotations

import os
import sys
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env

load_env()

sql_path = Path(__file__).with_name("create_analytics_tables.sql")
sql = sql_path.read_text(encoding="utf-8")

conn = pymysql.connect(
    host=os.environ["DB_HOST"],
    port=int(os.environ.get("DB_PORT", 3306)),
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    database=os.environ["DB_NAME"],
    charset="utf8mb4",
)
cur = conn.cursor()
for stmt in sql.split(";"):
    s = stmt.strip()
    if not s or s.upper().startswith("USE "):
        continue
    cur.execute(s)
conn.commit()
cur.execute("SHOW TABLES LIKE 'traffic_sessions'")
print("traffic_sessions:", cur.fetchone())
conn.close()
print("SQL OK")
