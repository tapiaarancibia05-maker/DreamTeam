#!/usr/bin/env python3
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "FortiLink-Dash-Backend"))
from dotenv import load_dotenv

load_dotenv(Path.home() / "FortiLink-Dash-Backend/.env.local")

from app.config import load_env
from app.auth import authenticate_user, verify_password
import pymysql
import os

load_env()
c = pymysql.connect(
    host=os.environ["DB_HOST"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    database=os.environ["DB_NAME"],
)
cur = c.cursor(pymysql.cursors.DictCursor)
cur.execute(
    "SELECT username, password_hash, is_active, role FROM dashboard_users WHERE username='test'"
)
row = cur.fetchone()
print("row:", {**row, "password_hash": (row["password_hash"] or "")[:20] + "..."})
ph = row["password_hash"] or ""
print("looks_bcrypt:", ph.startswith("$2"))
for pwd in ["test", "Test123", "Test123!", "Duoc.2026", "FortiLink_Admin_2026!", "admin", "password"]:
    print(" try", pwd, verify_password(pwd, ph), authenticate_user("test", pwd) is not None)
c.close()
