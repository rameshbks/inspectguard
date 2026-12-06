#!/bin/bash
# Per-connection packet accounting sampler (review F17, rule v3.2 established-session test).
# Usage: sudo bash acct_sampler.sh <out.log> [app_prefix]    (runs until killed; needs net.netfilter.nf_conntrack_acct=1)
# Every 10 s: a line "### <epoch>" followed by one line per ESTABLISHED TCP entry originated in the app subnet:
#   <src> <sport> <dst> <dport> <orig_packets> <reply_packets>
OUT="$1"; PFX="${2:-10.0.1.}"
while true; do
  T=$(date +%s.%N)
  { echo "### $T"
    conntrack -L -p tcp -o extended 2>/dev/null | awk -v pfx="$PFX" '
      / ESTABLISHED / {
        n = 0; delete v
        for (i = 1; i <= NF; i++) {
          split($i, kv, "=")
          if (kv[1] == "src" || kv[1] == "dst" || kv[1] == "sport" || kv[1] == "dport" || kv[1] == "packets") {
            n++; v[kv[1] n] = kv[2]
          }
        }
        # order in the line: src dst sport dport packets (orig) then src dst sport dport packets (reply)
        if (index(v["src1"], pfx) == 1) print v["src1"], v["sport3"], v["dst2"], v["dport4"], v["packets5"], v["packets10"]
      }'
  } >> "$OUT"
  sleep 10
done
