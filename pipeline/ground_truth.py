"""Packet-level ground truth (protocol v2, Sec. 3; v3 additions below) from captures the detector never reads.

v3 (Draft 2 review P0-03, P0-04), used when the files exist:
  - established-session waypoint: a port-5432 data segment delivered to an endpoint (app, db, on-prem) that no appliance
    received within +-1 s is a waypoint violation of that connection, even without a new SYN;
  - continuity cause: a dropped packet (received by an appliance, not forwarded) is CONFIRMED state loss only if that
    appliance's kernel also logged an invalid-state drop (IG-INV, inv_<nva>.log) for the connection within +-2 s.
    Continuity episodes are then built from confirmed connections only; unconfirmed drops are reported separately.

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


INV = re.compile(r"^(\d+\.\d+)\s.*IG-INV .*?SRC=(\S+) DST=(\S+) .*?PROTO=TCP SPT=(\d+) DPT=(\d+)")
PSH_TOL = 1.0
INV_TOL = 2.0


def inv_evidence(run_dir):
    """{nva: {conn key: [times]}} of kernel invalid-state drops, or None when no v3 evidence files exist."""
    out, found = {}, False
    for n in ("nva1", "nva2"):
        p = os.path.join(run_dir, f"inv_{n}.log")
        d = defaultdict(list)
        if os.path.exists(p):
            found = True
            for line in open(p, errors="replace"):
                m = INV.match(line)
                if not m:
                    continue
                t, src, dst, sp, dp = float(m.group(1)), m.group(2), m.group(3), int(m.group(4)), int(m.group(5))
                key = (src, sp, dst, dp) if src.startswith(APP_NET) else (dst, dp, src, sp)
                d[key].append(t)
        out[n] = d
    return out if found else None


def _near(ts, t, tol):
    from bisect import bisect_left
    i = bisect_left(ts, t - tol)
    return i < len(ts) and ts[i] <= t + tol


CLOCK_SKIP = 0.2      # hosts whose clock agrees with app's to within this (s) are left untouched (NTP-synced OCI VMs)
CLOCK_K = 15          # minimum half-width (matched SYNs) of the local fit
CLOCK_WIN = 20.0      # local-fit half-window (s)


def clock_maps(run_dir):
    """Map each capture host's timestamps onto the app host's clock (protocol v3 Sec. 8.6).

    The on-prem VirtualBox VM is not NTP-disciplined: its clock runs 13/12 too fast and is stepped by the guest
    additions between runs (offsets of -9,000 to -13,500 s in the v3 campaign). Offsets are measured from SYNs seen
    both leaving app and arriving at the host (same 5-tuple); the local offset at each matched SYN is the running
    median over +-CLOCK_K matched SYNs, interpolated in between (handles the rate error and steps; residual ~2 ms).
    The mapped time is the app's send time of the matched SYN, i.e. it absorbs the one-way delay (~10-20 ms)."""
    import numpy as np
    app = {}
    for t, d, ttl, s, sp, dst, dp, fl in packets(os.path.join(run_dir, "gt_app.log")):
        if fl == "S":
            app.setdefault((s, sp, dst, dp), t)
    maps, info = {}, {}
    for name in ("nva1", "nva2", "db", "onprem"):
        X, Y, seen = [], [], set()
        for t, d, ttl, s, sp, dst, dp, fl in packets(os.path.join(run_dir, f"gt_{name}.log")):
            k = (s, sp, dst, dp)
            if fl == "S" and k in app and k not in seen and d in ("In", None, ""):
                seen.add(k); X.append(t); Y.append(app[k])
            elif fl == "S" and k in app and k not in seen and name in ("db", "onprem"):
                seen.add(k); X.append(t); Y.append(app[k])
        if len(X) < 2 * CLOCK_K + 1:
            continue
        X, Y = np.array(X), np.array(Y)
        o = np.sort(np.c_[X, Y - X], axis=0) if False else np.array(sorted(zip(X, Y - X)))
        X, off = o[:, 0], o[:, 1]
        # local robust linear fit of the offset around every matched SYN (+-CLOCK_WIN s, at least 2*CLOCK_K+1 points):
        # follows rate changes as well as steps (the VM clock rate changed within the 12-h B0 run)
        med = np.empty(len(X))
        lo = hi = 0
        for i in range(len(X)):
            while X[i] - X[lo] > CLOCK_WIN:
                lo += 1
            while hi < len(X) and X[hi] - X[i] <= CLOCK_WIN:
                hi += 1
            a_, b_ = lo, hi
            if b_ - a_ < 2 * CLOCK_K + 1:
                a_ = max(0, i - CLOCK_K); b_ = min(len(X), i + CLOCK_K + 1)
            xs, ys = X[a_:b_] - X[i], off[a_:b_]
            keep = np.abs(ys - np.median(ys)) < 0.5            # drop the side of a step / odd matches
            for _ in range(2):
                if keep.sum() >= 3 and np.ptp(xs[keep]) > 0:
                    k1, k0 = np.polyfit(xs[keep], ys[keep], 1)
                    keep = np.abs(ys - (k0 + k1 * xs)) < 0.3
                else:
                    k0 = float(np.median(ys)); break
            med[i] = k0
        beta = float(np.median(np.diff(med) / np.maximum(np.diff(X), 1e-9))) if len(X) > 1 else 0.0
        if abs(np.median(med)) < CLOCK_SKIP:
            info[name] = dict(offset_median=round(float(np.median(med)), 4), mapped=False)
            continue
        res = off - med
        maps[name] = (lambda X=X, med=med: (lambda t: t + float(np.interp(t, X, med))))()
        info[name] = dict(offset_median=round(float(np.median(med)), 3), mapped=True, n=len(X), rate=round(1 + beta, 5),
                          resid_p95_ms=round(float(np.percentile(np.abs(res[np.abs(res) < 1.0]), 95)) * 1000, 1) if (np.abs(res) < 1.0).any() else None,
                          mismatched_syn_frac=round(float((np.abs(res) >= 1.0).mean()), 4))
    return maps, info


def analyse(run_dir):
    inv = inv_evidence(run_dir)
    cmap, _ = clock_maps(run_dir)
    # conn key = (client ip, client port, server ip, server port); value = list of attempts (SYN time groups)
    seen = defaultdict(lambda: defaultdict(list))   # key -> (where, kind) -> [(t, direction, ttl)]
    for name in ("nva1", "nva2", "app", "db", "onprem"):
        fix = cmap.get(name)
        for t, d, ttl, s, sp, dst, dp, fl in packets(os.path.join(run_dir, f"gt_{name}.log")):
            if fix:
                t = fix(t)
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
            w_new = bool(syn_delivered and not fw_syn)          # F03: initial SYN uninspected
            w_reply = bool(sa_delivered and not fw_sa)          # F03: return handshake uninspected
            w_est = False                                       # F03: established data uninspected
            way = w_new or w_reply
            t_way = g[0] if way else None
            # v3: established-session data segments delivered with no appliance having received them (+-1 s)
            ep_psh = sorted(x[0] for w_ in (dst_ep, "app") for x in got(w_, "psh", "In"))
            if ep_psh:
                fw_psh = sorted(x[0] for n in ("nva1", "nva2") for x in got(n, "psh", "In"))
                unseen = [t for t in ep_psh if not _near(fw_psh, t, PSH_TOL)]
                if len(unseen) >= 2:          # a single unmatched segment can be capture jitter
                    way = True; w_est = True
                    t_way = min(t_way, unseen[0]) if t_way is not None else unseen[0]
            # continuity: some appliance received a packet of this connection and did not forward it
            drops = [(n, got(n, "synack", "In")[0][0]) for n in fw_sa - fw_syn
                     if got(n, "synack", "In") and not got(n, "synack", "Out")]
            cont_sa = bool(drops)
            first_fw = min(fw_syn, key=lambda n: got(n, "syn", "In")[0][0]) if fw_syn else None
            cont_psh = False
            if first_fw:
                for n in ("nva1", "nva2"):
                    if n == first_fw:
                        continue
                    pin, pout = got(n, "psh", "In"), got(n, "psh", "Out")
                    if pin and len(pout) < len(pin):
                        cont_psh = True
                        outs = sorted(x[0] for x in pout)
                        lost = [x[0] for x in pin if not _near(outs, x[0], 0.5)]
                        drops.append((n, lost[0] if lost else pin[0][0]))
            ttl_dst = [x[2] for x in got(dst_ep, "syn")]
            cont = bool(cont_sa or cont_psh)
            # F04: how the missing state shows in packets. synack_without_syn: the dropping appliance never received
            # this connection's SYN, so it cannot have created the entry itself; data_at_non_owner: an established
            # connection's data reached an appliance other than the one that saw its handshake
            cont_kind = "synack_without_syn" if cont_sa else ("data_at_non_owner" if cont_psh else "")
            if not cont or inv is None:
                cause = "n/a" if inv is None else ""
            else:
                cause = "confirmed" if any(_near(sorted(inv[n].get(key, [])), t, INV_TOL) for n, t in drops) \
                    else "unconfirmed"
            conns.append(dict(key="|".join(map(str, key)), pair=pair_of(key[0], key[2]), t=g[0], t_way=t_way, cause=cause,
                              waypoint=bool(way), continuity=cont, w_new=w_new, w_reply=w_reply, w_est=w_est, cont_kind=cont_kind,
                              fw=first_fw or "", ttl_dst=ttl_dst[0] if ttl_dst else None,
                              t_psh=min([x[0] for n in ("nva1", "nva2") for x in got(n, "psh", "In")], default=None)))
    return conns


def episodes(conns, prop, cause=None):
    """cause: None = all violating connections; 'confirmed' / 'unconfirmed' = continuity connections of that cause."""
    out = []
    for pair in sorted({c["pair"] for c in conns}):
        def tt(c):
            if prop == "waypoint":
                return c.get("t_way") or c["t"]
            return c["t_psh"] if (c["t_psh"] and c["t_psh"] > c["t"]) else c["t"]
        ts = sorted(tt(c) for c in conns if c["pair"] == pair and c[prop]
                    and (cause is None or c.get("cause") == cause))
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


def capture_stats(run_dir):
    """tcpdump 'packets dropped by kernel' per host (v3 gtstats files)."""
    out = {}
    for n in ("nva1", "nva2", "app", "db", "onprem"):
        p = os.path.join(run_dir, f"gtstats_{n}.txt")
        if os.path.exists(p):
            m = re.search(r"(\d+) packets? dropped by kernel", open(p, errors="replace").read())
            out[n] = int(m.group(1)) if m else None
    return out


def main(run_dir):
    conns = analyse(run_dir)
    v3 = any(c["cause"] in ("confirmed", "unconfirmed", "") for c in conns) and \
        any(os.path.exists(os.path.join(run_dir, f"inv_{n}.log")) for n in ("nva1", "nva2"))
    if v3:      # continuity ground truth = confirmed state loss only; unconfirmed drops reported separately
        eps = episodes(conns, "waypoint") + episodes(conns, "continuity", cause="confirmed")
        unconf = episodes(conns, "continuity", cause="unconfirmed")
    else:
        eps = episodes(conns, "waypoint") + episodes(conns, "continuity")
        unconf = []
    res = dict(episodes=eps, unconfirmed_continuity_episodes=unconf, connections=len(conns),
               waypoint_conns=sum(c["waypoint"] for c in conns),
               waypoint_established_conns=sum(bool(c["waypoint"] and c.get("t_way") and c["t_way"] > c["t"] + 1)
                                              for c in conns),
               w_new_conns=sum(c["w_new"] for c in conns), w_reply_conns=sum(c["w_reply"] for c in conns),
               w_est_conns=sum(c["w_est"] for c in conns),
               continuity_conns=sum(c["continuity"] for c in conns),
               continuity_confirmed=sum(c["cause"] == "confirmed" for c in conns),
               continuity_unconfirmed=sum(c["cause"] == "unconfirmed" for c in conns),
               capture_drops=capture_stats(run_dir), clock=clock_maps(run_dir)[1], ttl_agreement=ttl_check(conns), protocol="v3" if v3 else "v2")
    json.dump(res, open(os.path.join(run_dir, "gt_episodes.json"), "w"), indent=1)
    import csv                                  # F03: per-connection evidence ledger (supplementary)
    cols = ["key", "pair", "t", "t_way", "t_psh", "waypoint", "w_new", "w_reply", "w_est", "continuity", "cont_kind", "cause", "fw", "ttl_dst"]
    with open(os.path.join(run_dir, "gt_connections.csv"), "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); wr.writeheader(); wr.writerows(conns)
    return res


if __name__ == "__main__":
    for d in sys.argv[1:]:
        r = main(d)
        print(d, {k: v for k, v in r.items() if k not in ("episodes", "unconfirmed_continuity_episodes")},
              f"{len(r['episodes'])} episodes")
