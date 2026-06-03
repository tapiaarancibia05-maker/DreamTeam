#!/usr/bin/env python3
import pymysql
conn = pymysql.connect(
    host="127.0.0.1",
    user="fortilink",
    password="FortiLink_Lab_2025!",
    database="logs_seguridad",
)
with conn.cursor() as cur:
    cur.execute(
        "UPDATE users SET Username=%s WHERE Username=%s",
        ("gi.borzone@duocuc", "gi.borzone"),
    )
    conn.commit()
    cur.execute("SELECT ID, Username FROM users")
    for row in cur.fetchall():
        print(row)
    cur.execute("SELECT username, value FROM radcheck")
    for row in cur.fetchall():
        print("radcheck:", row)
conn.close()
print("OK")
