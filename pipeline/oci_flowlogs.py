"""Convert OCI VCN flow log records (Tier A) into the conntrack-event format the pipeline already parses.

OCI flow log records are one-minute, one-direction summaries (data.sourceAddress -> data.destinationAddress,
data.startTime/endTime in epoch seconds, data.bytesOut, data.packets; no TCP flags). For each flow that
starts in the app subnet we emit:
  NEW      at the first startTime seen for the forward 5-tuple
  UPDATE   ESTABLISHED [ASSURED] if any reverse-direction record exists (the peer answered)
  DESTROY  at the last endTime, with forward and reverse byte totals
so pipeline/parse.py and pipeline/features.py run unchanged on Tier A data.

  python3 -m pipeline.oci_flowlogs flowlogs.json --spoke-cidr 10.0.1.0/24 > runs/<id>/flow_spoke.log
"""
import argparse
import ipaddress
import json
import sys
from collections import defaultdict

PROTO = {6: "tcp", 17: "udp"}


def records(path):
    raw = json.load(open(path))
    items = raw.get("data", {}).get("results", raw if isinstance(raw, list) else [])
    for it in items:
        d = it.get("data", it)
        d = d.get("logContent", d).get("data", d)
        if d.get("status", "OK") != "OK" or d.get("protocol") not in PROTO:
            continue
        yield d


def convert(path, spoke_cidr):
    spoke = ipaddress.ip_network(spoke_cidr)
    fwd, rev = defaultdict(list), defaultdict(list)
    for d in records(path):
        k = (d["sourceAddress"], d["destinationAddress"], int(d["sourcePort"]), int(d["destinationPort"]), PROTO[d["protocol"]])
        if ipaddress.ip_address(k[0]) in spoke:
            fwd[k].append(d)
        elif d.get("action", "ACCEPT") == "ACCEPT":      # a REJECTed reply never reached the app
            rev[(k[1], k[0], k[3], k[2], k[4])].append(d)
    out, fid = [], 0
    for k, recs in fwd.items():
        fid += 1
        t0 = min(r["startTime"] for r in recs); t1 = max(r["endTime"] for r in recs)
        b_f = sum(r.get("bytesOut", 0) for r in recs); b_r = sum(r.get("bytesOut", 0) for r in rev.get(k, []))
        s, d_, sp, dp, p = k
        tup = f"src={s} dst={d_} sport={sp} dport={dp}"
        rtup = f"src={d_} dst={s} sport={dp} dport={sp}"
        out.append((t0, f"[{t0:.6f}]\t    [NEW] ipv4     2 {p}      6 120 SYN_SENT {tup} [UNREPLIED] {rtup} id={fid}"))
        if k in rev:
            out.append((t0 + 1e-3, f"[{t0 + 1e-3:.6f}]\t [UPDATE] ipv4     2 {p}      6 432000 ESTABLISHED {tup} {rtup} [ASSURED] id={fid}"))
        out.append((t1, f"[{t1:.6f}]\t[DESTROY] ipv4     2 {p}      6 0 CLOSE {tup} bytes={b_f} {rtup} bytes={b_r} id={fid}"))
    return [l for _, l in sorted(out)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("path"); ap.add_argument("--spoke-cidr", required=True)
    a = ap.parse_args()
    sys.stdout.write("\n".join(convert(a.path, a.spoke_cidr)) + "\n")
