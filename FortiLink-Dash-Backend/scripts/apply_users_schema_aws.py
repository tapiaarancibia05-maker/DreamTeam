#!/usr/bin/env python3
"""Crea tabla users + vista radcheck en RDS (AWS)."""
from __future__ import annotations

import os
from pathlib import Path

import pymysql
from dotenv import load_dotenv

for candidate in (
    Path.home() / "FortiLink-Dash-Backend" / ".env.local",
    Path(__file__).resolve().parents[1] / ".env.local",
):
    if candidate.is_file():
        load_dotenv(candidate)
        break

sql_path = Path("/tmp/create_users_radius_schema.sql")
if not sql_path.is_file():
    sql_path = ROOT / "scripts" / "create_users_radius_schema.sql"

conn = pymysql.connect(
    host=os.environ["DB_HOST"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    database=os.environ["DB_NAME"],
    charset="utf8mb4",
)
try:
    with conn.cursor() as cur:
        for stmt in sql_path.read_text(encoding="utf-8").split(";"):
            s = stmt.strip()
            if s and not s.upper().startswith("USE"):
                cur.execute(s)
        cur.execute(
            """
            INSERT IGNORE INTO users (Username, Password, Departamento, Cargo)
            VALUES (%s, %s, %s, %s), (%s, %s, %s, %s)
            """,
            (
                "cri.tapiaa@duocuc",
                "Duoc.2026",
                "Duoc",
                "Lab",
                "gi.borzone@duocuc",
                "Duoc.2026",
                "Duoc",
                "Lab",
            ),
        )
        cur.execute("SELECT COUNT(*) FROM users")
        users_n = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM traffic_sessions")
        ts_n = cur.fetchone()[0]
    conn.commit()
    print(f"OK users={users_n} traffic_sessions={ts_n}")
finally:
    conn.close()
