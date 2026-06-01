#!/bin/bash
set -euo pipefail
grep -v 'module(load="imtcp")' /etc/rsyslog.d/20-fortigate-tls.conf > /tmp/20-fortigate-tls.conf
mv /tmp/20-fortigate-tls.conf /etc/rsyslog.d/20-fortigate-tls.conf
rsyslogd -N1
systemctl restart rsyslog
systemctl start fortilink-ingest.service || true
systemctl enable --now fortilink-ingest.timer
ss -tulnp | grep -E '514|6514' || true
