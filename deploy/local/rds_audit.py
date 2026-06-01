#!/usr/bin/env python3
import os
import pymysql

c = pymysql.connect(
    host=os.environ["DB_HOST"],
    port=int(os.environ.get("DB_PORT", "3306")),
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    database=os.environ["DB_NAME"],
    connect_timeout=20,
)
cur = c.cursor()
cur.execute("SELECT VERSION()")
print("version:", cur.fetchone()[0])
cur.execute("SHOW FULL TABLES")
rows = cur.fetchall()
print("tables_views:", len(rows))
for name, kind in sorted(rows, key=lambda x: x[0]):
    cur.execute(f"SELECT COUNT(*) FROM `{name}`")
    cnt = cur.fetchone()[0]
    print(f"  {name} ({kind}): {cnt}")
cur.execute(
    "SELECT ROUND(SUM(data_length+index_length)/1024/1024,1) "
    "FROM information_schema.tables WHERE table_schema=%s",
    (os.environ["DB_NAME"],),
)
print("size_mb:", cur.fetchone()[0])
c.close()
