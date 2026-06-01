import re
import shutil

shutil.copy("/tmp/fr/etc/freeradius/3.0/mods-available/sql", "/etc/freeradius/3.0/mods-available/sql")
t = open("/etc/freeradius/3.0/mods-available/sql").read()
t = t.replace('dialect = "sqlite"', 'dialect = "mysql"')
t = t.replace('driver = "rlm_sql_null"', 'driver = "rlm_sql_mysql"')
t = t.replace('radius_db = "radius"', 'radius_db = "logs_seguridad"')
t = re.sub(r'(?m)^#\s*server\s*=\s*"localhost"\s*$', 'server = "192.168.1.112"', t)
t = re.sub(r'(?m)^#\s*port\s*=\s*3306\s*$', 'port = 3306', t)
t = re.sub(r'(?m)^#\s*login\s*=\s*"radius"\s*$', 'login = "fortilink"', t)
t = re.sub(r'(?m)^#\s*password\s*=\s*"radpass"\s*$', 'password = "FortiLink_Lab_2025!"', t)
# Sin certificados TLS para MySQL lab
t = re.sub(
    r"\t\t# If any of the files below are set, TLS encryption is enabled\n\t\ttls \{.*?\n\t\t\}\n\n",
    "",
    t,
    count=1,
    flags=re.DOTALL,
)
open("/etc/freeradius/3.0/mods-available/sql", "w").write(t)
print("server" in t and "fortilink" in t)
