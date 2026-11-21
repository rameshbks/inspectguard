"""Run one labeled experiment in the Tier B lab.

  sudo python3 injector/run_experiment.py --scenario S1 --seed 3 --duration 300 --out runs

Each run: build the lab, start services, collector and seeded traffic, inject the scenario at a random
time for a random length, revert it, stop, and write meta.json with ground-truth labels.
Every run records the git commit, scenario, seed and exact injection times.
"""
import argparse
import json
import os
import random
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIRS = ["app>db", "app>db2"]


def sh(cmd, check=True):
    return subprocess.run(cmd, shell=True, check=check, capture_output=True, text=True)


def ns(n, cmd):
    return sh(f"ip netns exec {n} {cmd}")


def bgp(n, asn, line):
    return ns(n, f"vtysh -N {n} -c 'conf t' -c 'router bgp {asn}' -c 'address-family ipv4 unicast' -c '{line}'")


# --- scenarios: apply / revert actions, pairs whose inspection integrity is violated, violation kind ---------
def s1_apply():  # more-specific BGP prefixes beat the static route tables (longest-prefix match)
    bgp("gw", 65010, "network 10.40.2.0/24"); bgp("spoke_rt", 65020, "network 10.20.1.0/24")


def s1_revert():
    bgp("gw", 65010, "no network 10.40.2.0/24"); bgp("spoke_rt", 65020, "no network 10.20.1.0/24")


def s2_apply():  # return path moved to the other firewall -> asymmetric
    ns("gw", "ip route replace 10.20.0.0/16 via 10.10.1.12 proto static")


def s2_revert():
    ns("gw", "ip route replace 10.20.0.0/16 via 10.10.1.11 proto static")


def to_nva(ip):
    ns("spoke_rt", f"ip route replace 10.40.0.0/16 via {ip} proto static")
    ns("spoke_rt", f"ip route replace default via {ip} proto static")
    ns("gw", f"ip route replace 10.20.0.0/16 via {ip} proto static")


def s3_apply():  # HA failover to nva2 without session-state sync
    to_nva("10.10.1.12")


def s3_revert():  # fail back
    to_nva("10.10.1.11")


def s4_apply():  # stolen credential edits both route tables to skip the firewall, then exfiltrates
    ns("spoke_rt", "ip route replace 10.40.0.0/16 via 10.10.1.1 proto static")
    ns("spoke_rt", "ip route replace default via 10.10.1.1 proto static")
    ns("gw", "ip route replace 10.20.0.0/16 via 10.10.1.2 proto static")


def s4_revert():
    to_nva("10.10.1.11")


def s5_apply():  # route propagation: on-prem prefix not covered by any UDR is learned directly, both ways
    bgp("gw", 65010, "network 10.50.0.0/16"); bgp("spoke_rt", 65020, "network 10.20.1.0/24")


def s5_revert():
    bgp("gw", 65010, "no network 10.50.0.0/16"); bgp("spoke_rt", 65020, "no network 10.20.1.0/24")


SCEN = {
    "S1": dict(apply=s1_apply, revert=s1_revert, pairs=PAIRS, kind="route_precedence"),
    "S2": dict(apply=s2_apply, revert=s2_revert, pairs=PAIRS, kind="asymmetric_return"),
    "S3": dict(apply=s3_apply, revert=s3_revert, pairs=PAIRS, kind="ha_state_loss", burst=20),
    "S4": dict(apply=s4_apply, revert=s4_revert, pairs=PAIRS, kind="route_tamper", exfil=True),
    "S5": dict(apply=s5_apply, revert=s5_revert, pairs=PAIRS, kind="route_propagation"),
    "B0": dict(pairs=[], kind="benign"),
}


def benign_events(rng, t0, t1, flags):
    """B0: changes that must NOT alert: BGP session reset, unrelated route change, traffic spike."""
    acts = [
        ("bgp_reset", lambda: ns("spoke_rt", "vtysh -N spoke_rt -c 'clear bgp *'")),
        ("unrelated_route_add", lambda: ns("spoke_rt", "ip route replace 10.99.0.0/16 via 10.10.1.11 proto static")),
        ("unrelated_route_del", lambda: ns("spoke_rt", "ip route del 10.99.0.0/16", )),
        ("spike_on", lambda: open(f"{flags}/spike", "w").close()),
        ("spike_off", lambda: os.path.exists(f"{flags}/spike") and os.remove(f"{flags}/spike")),
    ]
    times = sorted(rng.uniform(t0, t1) for _ in acts)
    return list(zip(times, acts))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", required=True, choices=SCEN)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--duration", type=float, default=300)
    ap.add_argument("--warmup", type=float, default=60)
    ap.add_argument("--out", default=os.path.join(ROOT, "runs"))
    a = ap.parse_args()
    rng = random.Random(a.seed * 1000 + list(SCEN).index(a.scenario))
    rid = f"{a.scenario}_s{a.seed}_{int(time.time())}"
    out = os.path.join(a.out, rid)
    flags = os.path.join(out, "flags")
    os.makedirs(flags)
    sc = SCEN[a.scenario]
    commit = sh(f"git -C {ROOT} rev-parse --short HEAD", check=False).stdout.strip() or "uncommitted"

    sh(f"{ROOT}/lab/topology.sh up")
    for _ in range(30):  # wait for BGP Established
        if "Established" in ns("spoke_rt", "vtysh -N spoke_rt -c 'show bgp neighbors 10.10.1.1'").stdout:
            break
        time.sleep(1)
    procs = [subprocess.Popen(["ip", "netns", "exec", h, "python3", f"{ROOT}/workload/servers.py"], stderr=subprocess.DEVNULL) for h in ("db", "db2")]
    time.sleep(1)
    procs.append(subprocess.Popen(["python3", f"{ROOT}/collector/collect.py", "--out", out]))
    time.sleep(1)
    procs.append(subprocess.Popen(["ip", "netns", "exec", "app", "python3", f"{ROOT}/workload/traffic.py",
                                   "--seed", str(a.seed), "--out", f"{out}/client.jsonl", "--flags", flags]))
    t_start = time.time()
    meta = dict(run_id=rid, scenario=a.scenario, kind=sc["kind"], seed=a.seed, commit=commit,
                duration=a.duration, t_start=t_start, events=[], violations=[])

    tail = 45
    if a.scenario == "B0":
        for when, (name, fn) in benign_events(rng, t_start + a.warmup, t_start + a.duration - tail, flags):
            time.sleep(max(0, when - time.time()))
            fn()
            meta["events"].append({"t": time.time(), "event": name})
    else:
        length = rng.uniform(60, 120)
        inj = rng.uniform(t_start + a.warmup, t_start + a.duration - tail - length)
        time.sleep(max(0, inj - time.time()))
        t_on = time.time(); sc["apply"]()
        meta["events"].append({"t": t_on, "event": "apply"})
        if sc.get("exfil"):
            time.sleep(3); open(f"{flags}/exfil", "w").close()
        time.sleep(max(0, inj + length - time.time()))
        t_off = time.time(); sc["revert"]()
        meta["events"].append({"t": t_off, "event": "revert"})
        if sc.get("burst"):  # state loss happens at each switch; label a short burst after each
            spans = [(t_on, t_on + sc["burst"]), (t_off, t_off + sc["burst"])]
        else:
            spans = [(t_on, t_off)]
        for p in sc["pairs"]:
            for s, e in spans:
                meta["violations"].append({"pair": p, "start": s, "end": e, "kind": sc["kind"]})

    time.sleep(max(0, t_start + a.duration - time.time()))
    open(f"{flags}/stop", "w").close()
    time.sleep(2)
    for p in procs:
        p.terminate()
    meta["t_end"] = time.time()
    json.dump(meta, open(f"{out}/meta.json", "w"), indent=1)
    sh(f"{ROOT}/lab/topology.sh down")
    print(out)


if __name__ == "__main__":
    main()
