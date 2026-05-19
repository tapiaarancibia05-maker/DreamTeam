#!/bin/bash
set -euo pipefail
cd /home/ubuntu/FortiLink-Dash/FortiLink-Dash-Backend/certs
openssl req -new -nodes -keyout frontend.key -out frontend.csr \
  -subj "/CN=fortilink-frontend" \
  -addext "subjectAltName=IP:10.0.100.243,IP:54.243.81.170,DNS:fortilink-frontend.local"
openssl x509 -req -in frontend.csr -CA internal-ca.crt -CAkey internal-ca.key \
  -CAcreateserial -out frontend.crt -days 825 -sha256
chmod 600 frontend.key
echo "OK frontend.crt"
