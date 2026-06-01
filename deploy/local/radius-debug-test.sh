#!/bin/bash
systemctl stop freeradius
/usr/sbin/freeradius -X >/tmp/rx.log 2>&1 &
sleep 4
radtest cri.tapiaa@duocuc Duoc.2026 127.0.0.1 0 FortiLink_Radius_Lab_2025! 2>&1 | tail -3
sleep 1
pkill -f 'freeradius -X' || true
grep -E 'Access-Accept|Access-Reject|sql: User|not found|pap|Reject|Found|radcheck' /tmp/rx.log | tail -40
