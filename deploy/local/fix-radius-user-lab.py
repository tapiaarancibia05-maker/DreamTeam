#!/usr/bin/env python3
"""Alinea usuario de red al formato que envía FortiGate (user@duocuc)."""
import pymysql

conn = pymysql.connect(
    host="192.168.1.112",
    user="fortilink",
    password="FortiLink_Lab_2025!",
    database="logs_seguridad",
)
with conn.cursor() as cur:
    cur.execute(
        "UPDATE users SET Username=%s WHERE Username=%s",
        ("cri.tapiaa@duocuc", "cri.tapiaa"),
    )
    conn.commit()
    cur.execute("SELECT username, attribute, value FROM radcheck")
    for row in cur.fetchall():
        print(row)
conn.close()
print("OK")
