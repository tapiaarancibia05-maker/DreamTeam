#!/bin/bash
set -euo pipefail
FE=/home/ubuntu/FortiLink-Dash/FortiLink-Dash-Frontend
sudo apt-get update -qq
sudo apt-get install -y nginx
sudo mkdir -p "$FE/certs"
sudo cp /tmp/frontend.crt /tmp/frontend.key "$FE/certs/"
sudo chmod 600 "$FE/certs/frontend.key"
sudo cp "$FE/deploy/nginx-fortilink.conf" /etc/nginx/sites-available/fortilink-dash
sudo ln -sf /etc/nginx/sites-available/fortilink-dash /etc/nginx/sites-enabled/fortilink-dash
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl enable nginx
sudo systemctl restart nginx
echo "NGINX HTTPS OK on 443"
