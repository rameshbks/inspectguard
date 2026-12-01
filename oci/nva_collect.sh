#!/usr/bin/env bash
# Run on each firewall VM during an experiment:  sudo bash nva_collect.sh <run_id>   (Ctrl-C or kill to stop)
# Writes ~/runs/<run_id>/fw_$(hostname).log (session events) and counters_$(hostname).jsonl (1 s samples).
set -u
# write into the login user's home even when run with sudo, so scp as that user can fetch the files
U=${SUDO_USER:-$USER}; OUT=$(getent passwd "$U" | cut -d: -f6)/runs/$1; mkdir -p "$OUT"; chown "$U" "$OUT" "$(dirname "$OUT")"; H=$(hostname)
# session events; a sidecar records when each event reached the collector (arrival time vs kernel timestamp, P0-05)
conntrack -E -e NEW,UPDATE,DESTROY -o timestamp,extended,id 2>/dev/null | python3 -u -c '
import sys, time
fw, ar = open(sys.argv[1], "w", buffering=1), open(sys.argv[2], "w", buffering=1)
for line in sys.stdin:
    fw.write(line)
    ar.write("%.3f %s\n" % (time.time(), line[1:line.find("]")] if line.startswith("[") else "-"))
' "$OUT/fw_$H.log" "$OUT/arrival_$H.txt" &
CT=$!
# policy denies (N4) are logged by nftables to the kernel log; keep them so denied sessions count as inspected
journalctl -k -f -n 0 -o short-unix 2>/dev/null | grep --line-buffered 'IG-DENY' > "$OUT/deny_$H.log" &
DJ=$!
# v3 ground-truth evidence only (never read by the detector): invalid-state drops of policy pairs
journalctl -k -f -n 0 -o short-unix 2>/dev/null | grep --line-buffered 'IG-INV' > "$OUT/inv_$H.log" &
IJ=$!
trap 'kill $CT $DJ $IJ 2>/dev/null; pkill -P $$ conntrack 2>/dev/null; pkill -P $$ journalctl 2>/dev/null; chown -R "$U" "$OUT"; exit 0' INT TERM
while true; do
  python3 - "$H" >> "$OUT/counters_$H.jsonl" <<'EOF'
import json, subprocess, sys, time
r = json.loads(subprocess.run(["nft", "-j", "list", "counters"], capture_output=True, text=True).stdout or "{}")
c = {i["counter"]["name"]: i["counter"]["packets"] for i in r.get("nftables", []) if "counter" in i}
print(json.dumps({"t": round(time.time(), 3), sys.argv[1]: c}))
EOF
  sleep 1
done
