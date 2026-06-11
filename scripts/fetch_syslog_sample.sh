#!/usr/bin/env bash
LOG=/var/log/fortigate/fortigate.log
OUT=/tmp/fortilink_syslog_report
mkdir -p "$OUT"
grep 'subtype="forward"' "$LOG" | tail -n 60 > "$OUT/muestra_forward.txt"
grep 'subtype="forward"' "$LOG" | head -n 20 > "$OUT/muestra_forward_inicio.txt"
grep devname= "$LOG" | tail -n 30 > "$OUT/muestra_reciente.txt"
echo "OK $(wc -l < "$OUT/muestra_forward.txt") forward lines"
