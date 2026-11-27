#!/usr/bin/env bash
# Ground-truth packet capture (protocol v2). The detector never reads these files.
#   sudo bash gt_capture.sh <run_id> fw        on nva1/nva2: SYN, SYN-ACK and RST headers of app<->db and app<->on-prem
#                                              traffic, plus PSH segments on port 5432 (mid-session packets, to see
#                                              which appliance carries an established session and whether it forwards it)
#   sudo bash gt_capture.sh <run_id> endpoint  on app, db and the on-prem VM: TCP SYN / SYN-ACK headers with IP TTL
# Writes ~/runs/<run_id>/gt_$(hostname).log; stop with: sudo pkill -f '[g]t_capture'
set -u
U=${SUDO_USER:-$USER}; OUT=$(getent passwd "$U" | cut -d: -f6)/runs/$1; mkdir -p "$OUT"; chown "$U" "$OUT" "$(dirname "$OUT")"
H=$(hostname)
NETS='(net 10.0.1.0/24 or net 10.0.3.0/24 or net 192.168.50.0/24)'
FLAGS='tcp[tcpflags] & (tcp-syn|tcp-rst) != 0'
case "$2" in
  fw)       FILTER="($FLAGS or (port 5432 and tcp[tcpflags] & tcp-push != 0)) and $NETS and not port 22" ;;
  endpoint) FILTER="tcp[tcpflags] & tcp-syn != 0 and $NETS and not port 22" ;;
  *) echo "role must be fw or endpoint"; exit 1 ;;
esac
# -tt epoch timestamps, -v prints the IP TTL, -l line-buffered, -n no name lookups
exec tcpdump -i any -nn -tt -v -l "$FILTER" > "$OUT/gt_$H.log" 2>/dev/null
