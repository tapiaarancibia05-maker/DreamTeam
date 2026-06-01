#!/bin/bash
# MariaDB en VM lab para réplica de RDS logs_seguridad
set -euo pipefail

LAB_DB_PASS="${FORTILINK_LAB_DB_PASS:-FortiLink_Lab_2025!}"
DUMP="${1:-}"

export DEBIAN_FRONTEND=noninteractive
sudo apt-get update -qq
sudo apt-get install -y -qq mariadb-server mariadb-client

sudo systemctl enable --now mariadb

sudo mysql -e "CREATE DATABASE IF NOT EXISTS logs_seguridad CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
sudo mysql -e "CREATE USER IF NOT EXISTS 'fortilink'@'localhost' IDENTIFIED BY '${LAB_DB_PASS}';"
sudo mysql -e "CREATE USER IF NOT EXISTS 'fortilink'@'192.168.1.110' IDENTIFIED BY '${LAB_DB_PASS}';"
sudo mysql -e "CREATE USER IF NOT EXISTS 'fortilink'@'192.168.1.111' IDENTIFIED BY '${LAB_DB_PASS}';"
sudo mysql -e "CREATE USER IF NOT EXISTS 'fortilink'@'%' IDENTIFIED BY '${LAB_DB_PASS}';"
sudo mysql -e "GRANT ALL PRIVILEGES ON logs_seguridad.* TO 'fortilink'@'localhost';"
sudo mysql -e "GRANT ALL PRIVILEGES ON logs_seguridad.* TO 'fortilink'@'192.168.1.110';"
sudo mysql -e "GRANT ALL PRIVILEGES ON logs_seguridad.* TO 'fortilink'@'192.168.1.111';"
sudo mysql -e "GRANT ALL PRIVILEGES ON logs_seguridad.* TO 'fortilink'@'%';"
sudo mysql -e "FLUSH PRIVILEGES;"

if [[ -f /etc/mysql/mariadb.conf.d/50-server.cnf ]]; then
  sudo sed -i 's/^bind-address.*/bind-address = 0.0.0.0/' /etc/mysql/mariadb.conf.d/50-server.cnf || true
  grep -q '^bind-address' /etc/mysql/mariadb.conf.d/50-server.cnf || \
    echo 'bind-address = 0.0.0.0' | sudo tee -a /etc/mysql/mariadb.conf.d/50-server.cnf >/dev/null
fi
sudo systemctl restart mariadb

if [[ -n "$DUMP" && -f "$DUMP" ]]; then
  echo "Restaurando $DUMP ..."
  mysql -u fortilink -p"${LAB_DB_PASS}" logs_seguridad < "$DUMP"
fi

mysql -u fortilink -p"${LAB_DB_PASS}" -e "SHOW TABLES IN logs_seguridad; SELECT COUNT(*) users FROM users; SELECT COUNT(*) ts FROM traffic_sessions;" 2>/dev/null || true
echo "OK MariaDB lab $(hostname -I | awk '{print $1}')"
