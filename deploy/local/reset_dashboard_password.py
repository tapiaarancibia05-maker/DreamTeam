#!/usr/bin/env python3
"""Reset password for a dashboard_users row. Usage: reset_dashboard_password.py USER NEW_PASSWORD"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "FortiLink-Dash-Backend"))
from dotenv import load_dotenv

load_dotenv(Path.home() / "FortiLink-Dash-Backend/.env.local")
from app.config import load_env
from app.auth import hash_password, authenticate_user
from app.db import db_connection, get_db_config

load_env()
user = sys.argv[1]
pwd = sys.argv[2]
cfg = get_db_config()
with db_connection(cfg) as conn:
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE dashboard_users SET password_hash=%s WHERE username=%s",
            (hash_password(pwd), user),
        )
        if cur.rowcount == 0:
            print("Usuario no encontrado:", user)
            sys.exit(1)
    conn.commit()
ok = authenticate_user(user, pwd)
print("OK reset", user, "verify=", ok)
