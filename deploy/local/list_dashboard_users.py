#!/usr/bin/env python3
from pathlib import Path
import os
import pymysql
from dotenv import load_dotenv

load_dotenv(Path.home() / "FortiLink-Dash-Backend/.env.local")
c = pymysql.connect(
    host=os.environ["DB_HOST"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    database=os.environ["DB_NAME"],
)
cur = c.cursor(pymysql.cursors.DictCursor)
cur.execute("SHOW TABLES LIKE 'dashboard_users'")
print("dashboard_users table:", cur.fetchone())
cur.execute("SELECT id, username, role, is_active FROM dashboard_users ORDER BY id")
rows = cur.fetchall()
print("count:", len(rows))
for r in rows:
    print(r)
c.close()
