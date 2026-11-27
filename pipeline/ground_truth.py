"""Packet-level ground truth (protocol v2, Sec. 3) from tcpdump captures the detector never reads.

Inputs in a run folder: gt_nva1.log, gt_nva2.log (fw role), gt_app.log, gt_db.log, gt_onprem.log (endpoint role).
Output: gt_episodes.json with per-pair waypoint and continuity episodes, plus per-connection evidence counts.

  python3 -m pipeline.ground_truth runs_oci/<run>
"""
import json
import os
import re
import sys
from collections import defaultdict

HDR = re.compile(r"^(\d+\.\d+)\s+(\S+)\s+(In|Out|M|B|P)\s+IP \(.*?ttl (\d+),")
PKT = re.compile(r"^\s+(\d+\.\d+\.\d+\.\d+)\.(\d+) > (\d+\.\d+\.\d+\.\d+)\.(\d+): Flags \[([^\]]*)\]")
APP_NET, DB_NET, ONPREM_NET = "10.0.1.", "10.0.3.", "192.168.50."
MIN_CONN = 3          # violating connections needed for an episode
MERGE_GAP = 60.0
SYN_GROUP = 3.0       # SYN retransmissions within this many seconds belong to one connection attempt


def packets(path):
    """Yield (t, direction, ttl, src, sport, dst, dport, flags) from `tcpdump -nn -tt -v -l -i any`."""
    if not os.path.exists(path):
        return
    hdr = None
    with open(path, errors="replace") as fh:
        for line in fh:
            m = HDR.match(line)
            if m:
                hdr = (float(m.group(1)), m.group(3), int(m.group(4)))
                continue
            p = PKT.match(line)
            if p and hdr:
                yield hdr + (p.group(1), int(p.group(2)), p.group(3), int(p.group(4)), p.group(5))
                hdr = None


def pair_of(client, server):
    if not client.startswith(APP_NET):
        return None
    if server.startswith(DB_NET):
        return "app>db"
    if server.startswith(ONPREM_NET):
        return "app>onprem"
    return None


def analyse(run_dir):
    # conn key = (client ip, client port, server ip, server port); value = list of attempts (SYN time groups)
    seen = defaultdict(lambda: defaultdict(list))   # key -> (where, kind) -> [(t, direction, ttl)]
    for name in ("nva1", "nva2", "app", "db", "onprem"):
        for t, d, ttl, s, sp, dst, dp, fl in packets(os.path.join(run_dir, f"gt_{name}.log")):
            if "S" in fl and "." not in fl:          # SYN
                key, kind = (s, sp, dst, dp), "syn"
            elif "S" in fl and "." in fl:            # SYN-ACK (reply direction)
                key, kind = (dst, dp, s, sp), "synack"
            elif "P" in fl:                          # mid-session segment, either direction
                key = (s, sp, dst, dp) if s.startswith(APP_NET) else (dst, dp, s, sp)
                kind = "psh"
            else:
                continue
            if pair_of(key[0], key[2]):
                seen[key][(name, kind)].append((t, d, ttl))
    conns = []
    for key, ev in seen.items():
        syn_times = sorted(t for (w, k), v in ev.items() if k == "syn" for t, _, _ in v)
        if not syn_times:
            continue
        # split port reuse into attempts
        groups, cur = [], [syn_times[0]]
        for t in syn_times[1:]:
            if t - cur[-1] <= SYN_GROUP:
                cur.append(t)
            else:
                groups.append(cur)
                cur = [t]
        groups.append(cur)
        bounds = [g[0] for g in groups] + [float("inf")]
        for gi, g in enumerate(groups):
            lo, hi = g[0] - 1, bounds[gi + 1] - 1

            def got(w, k, d=None):
                return [x for x in ev.get((w, k), []) if lo <= x[0] < hi and (d is None or x[1] == d)]
            dst_ep = "db" if key[2].startswith(DB_NET) else "onprem"
            fw_syn = {n for n in ("nva1", "nva2") if got(n, "syn", "In")}
            fw_sa = {n for n in ("nva1", "nva2") if got(n, "synack", "In")}
            syn_delivered = bool(got(dst_ep, "syn"))
            sa_delivered = bool(got("app", "synack"))
            # waypoint: a packet reached its endpoint although no appliance saw it
            way = (syn_delivered and not fw_syn) or (sa_delivered and not fw_sa)
            # continuity: some appliance received a packet of this connection and did not forward it
            cont_sa = any(got(n, "synack", "In") and not got(n, "synack", "Out") for n in fw_sa - fw_syn)
            first_fw = min(fw_syn, key=lambda n: got(n, "syn", "In")[0][0]) if fw_syn else None
            cont_psh = False
            if first_fw:
                for n in ("nva1", "nva2"):
                    if n == first_fw:
                        continue
                    pin, pout = got(n, "psh", "In"), got(n, "psh", "Out")
                    if pin and len(pout) < len(pin):
                        cont_psh = True
            ttl_dst = [x[2] for x in got(dst_ep, "syn")]
            conns.append(dict(pair=pair_of(key[0], key[2]), t=g[0], waypoint=bool(way), continuity=bool(cont_sa or cont_psh),
                              fw=first_fw or "", ttl_dst=ttl_dst[0] if ttl_dst else None,
                              t_psh=min([x[0] for n in ("nva1", "nva2") for x in got(n, "psh", "In")], default=None)))
    return conns


def episodes(conns, prop):
    out = []
    for pair in sorted({c["pair"] for c in conns}):
        ts = sorted((c["t_psh"] if (prop == "continuity" and c["t_psh"] and c["t_psh"] > c["t"]) else c["t"])
                    for c in conns if c["pair"] == pair and c[prop])
        cur = []
        for t in ts:
            if cur and t - cur[-1] > MERGE_GAP:
                if len(cur) >= MIN_CONN:
                    out.append(dict(pair=pair, start=cur[0], end=cur[-1], property=prop, n=len(cur)))
                cur = []
            cur.append(t)
        if len(cur) >= MIN_CONN:
            out.append(dict(pair=pair, start=cur[0], end=cur[-1], property=prop, n=len(cur)))
    return out


def ttl_check(conns):
    """Healthy TTL per pair = most common TTL among connections that went through an appliance; bypassing SYNs should
    arrive one higher. Returns agreement rate of TTL with the capture-based waypoint verdict."""
    from collections import Counter
    agree = total = 0
    for pair in {c["pair"] for c in conns}:
        cs = [c for c in conns if c["pair"] == pair and c["ttl_dst"] is not None]
        base = Counter(c["ttl_dst"] for c in cs if c["fw"]).most_common(1)
        if not base:
            continue
        b = base[0][0]
        for c in cs:
            total += 1
            agree += (c["ttl_dst"] == b + 1) == (c["waypoint"] and not c["fw"])
    return agree / total if total else None


def main(run_dir):
    conns = analyse(run_dir)
    eps = episodes(conns, "waypoint") + episodes(conns, "continuity")
    res = dict(episodes=eps, connections=len(conns), waypoint_conns=sum(c["waypoint"] for c in conns),
               continuity_conns=sum(c["continuity"] for c in conns), ttl_agreement=ttl_check(conns))
    json.dump(res, open(os.path.join(run_dir, "gt_episodes.json"), "w"), indent=1)
    return res


if __name__ == "__main__":
    for d in sys.argv[1:]:
        r = main(d)
        print(d, {k: v for k, v in r.items() if k != "episodes"}, f"{len(r['episodes'])} episodes")
