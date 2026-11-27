#!/usr/bin/env bash
# Run on each firewall VM during an experiment:  sudo bash nva_collect.sh <run_id>   (Ctrl-C or kill to stop)
# Writes ~/runs/<run_id>/fw_$(hostname).log (session events) and counters_$(hostname).jsonl (1 s samples).
set -u
# write into the login user's home even when run with sudo, so scp as that user can fetch the files
U=${SUDO_USER:-$USER}; OUT=$(getent passwd "$U" | cut -d: -f6)/runs/$1; mkdir -p "$OUT"; chown "$U" "$OUT" "$(dirname "$OUT")"; H=$(hostname)
conntrack -E -e NEW,UPDATE,DESTROY -o timestamp,extended,id > "$OUT/fw_$H.log" 2>/dev/null &
CT=$!
# policy denies (N4) are logged by nftables to the kernel log; keep them so denied sessions count as inspected
journalctl -k -f -n 0 -o short-unix 2>/dev/null | grep --line-buffered 'IG-DENY' > "$OUT/deny_$H.log" &
DJ=$!
trap 'kill $CT $DJ 2>/dev/null; pkill -P $$ journalctl 2>/dev/null; chown -R "$U" "$OUT"; exit 0' INT TERM
while true; do
  python3 - "$H" >> "$OUT/counters_$H.jsonl" <<'EOF'
import json, subprocess, sys, time
r = json.loads(subprocess.run(["nft", "-j", "list", "counters"], capture_output=True, text=True).stdout or "{}")
c = {i["counter"]["name"]: i["counter"]["packets"] for i in r.get("nftables", []) if "counter" in i}
print(json.dumps({"t": round(time.time(), 3), sys.argv[1]: c}))
EOF
  sleep 1
done
