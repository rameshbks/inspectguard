#!/bin/bash
# Per-second appliance state sampler for the targeted live session (F16 failover state, F21 overhead).
# Usage: sudo bash state_sampler.sh <out.jsonl>     (runs until killed)
# Writes one JSON object per second: kernel conntrack entries (total and per pair), conntrackd internal/external
# cache sizes, nft set sizes, CPU jiffies (total, idle, softirq), MemAvailable, and CPU time of the InspectGuard
# collector processes (conntrack -E, python sidecar, counter sampler loop).
OUT="$1"
APP=10.0.1.10; DB=10.0.3.10; ONPREM=192.168.50.10
while true; do
  T=$(date +%s.%N)
  CT=$(cat /proc/sys/net/netfilter/nf_conntrack_count 2>/dev/null || echo -1)
  PDB=$( { conntrack -L -s $APP -d $DB 2>/dev/null; conntrack -L -s $DB -d $APP 2>/dev/null; } | wc -l)
  PON=$( { conntrack -L -s $APP -d $ONPREM 2>/dev/null; conntrack -L -s $ONPREM -d $APP 2>/dev/null; } | wc -l)
  read -r INT EXT < <(conntrackd -s 2>/dev/null | awk '/cache internal/ {s="i"} /cache external/ {s="e"}
      /current active connections/ { if (s=="i" && i=="") i=$NF; if (s=="e" && e=="") e=$NF }
      END { print (i=="" ? "null" : i), (e=="" ? "null" : e) }')
  SDB=$(nft -j list set inet fw seen_app_db 2>/dev/null | python3 -c 'import json,sys
try:
  d=json.load(sys.stdin); print(sum(len(x["set"].get("elem",[])) for x in d["nftables"] if "set" in x))
except Exception: print(-1)')
  SON=$(nft -j list set inet fw seen_app_onprem 2>/dev/null | python3 -c 'import json,sys
try:
  d=json.load(sys.stdin); print(sum(len(x["set"].get("elem",[])) for x in d["nftables"] if "set" in x))
except Exception: print(-1)')
  read -r _ U N S I W IRQ SIRQ _ < /proc/stat
  MEM=$(awk '/MemAvailable/ {print $2}' /proc/meminfo)
  # CPU ticks of collector processes: conntrack -E, the python sidecar, the counter-sampler bash loop
  COL=$(for p in $(pgrep -f 'conntrack -E|nva_collect|arrival_' 2>/dev/null); do awk '{print $14+$15}' /proc/$p/stat 2>/dev/null; done | awk '{s+=$1} END {print s+0}')
  echo "{\"t\":$T,\"ct\":$CT,\"ct_app_db\":$PDB,\"ct_app_onprem\":$PON,\"cd_int\":$INT,\"cd_ext\":$EXT,\"set_db\":$SDB,\"set_onprem\":$SON,\"cpu\":[$U,$N,$S,$I,$W,$IRQ,$SIRQ],\"mem_avail_kb\":$MEM,\"collector_ticks\":$COL}" >> "$OUT"
  sleep 1
done
