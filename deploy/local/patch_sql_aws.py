"""Parchea mods-available/sql de FreeRADIUS para RDS (credenciales desde env)."""
import os
import re
import shutil

db_host = os.environ.get("DB_HOST", "localhost")
db_user = os.environ.get("DB_USER", "admin")
db_pass = os.environ.get("DB_PASSWORD", "")

shutil.copy("/tmp/fr/etc/freeradius/3.0/mods-available/sql", "/etc/freeradius/3.0/mods-available/sql")
t = open("/etc/freeradius/3.0/mods-available/sql").read()
t = t.replace('dialect = "sqlite"', 'dialect = "mysql"')
t = t.replace('driver = "rlm_sql_null"', 'driver = "rlm_sql_mysql"')
t = t.replace('radius_db = "radius"', 'radius_db = "logs_seguridad"')
t = re.sub(r'(?m)^#\s*server\s*=\s*"localhost"\s*$', f'server = "{db_host}"', t)
t = re.sub(r'(?m)^#\s*port\s*=\s*3306\s*$', "port = 3306", t)
t = re.sub(r'(?m)^#\s*login\s*=\s*"radius"\s*$', f'login = "{db_user}"', t)
t = re.sub(r'(?m)^#\s*password\s*=\s*"radpass"\s*$', f'password = "{db_pass}"', t)
t = re.sub(
    r"\t\t# If any of the files below are set, TLS encryption is enabled\n\t\ttls \{.*?\n\t\t\}\n\n",
    "",
    t,
    count=1,
    flags=re.DOTALL,
)
open("/etc/freeradius/3.0/mods-available/sql", "w").write(t)
print("sql ok", db_host, db_user)
