"""Telemetry collector for the Tier B lab. Runs in the root namespace.

Produces, in --out:
  flow_spoke.log    conntrack events at the spoke router  -> stands in for cloud VNet/VCN flow logs
  fw_nva1.log       conntrack events at firewall nva1    -> firewall session log
  fw_nva2.log       conntrack events at firewall nva2    -> firewall session log
  routes_<ns>.log   timestamped route-change events (ip monitor) at spoke_rt and gw
  counters.jsonl    1 s samples of firewall counters (invalid drops, allowed new sessions)
  fib.jsonl         1 s samples of the actual forwarding next hops (independent ground-truth check)

Usage: python3 collect.py --out runs/<id>   (stops on SIGTERM or when <out>/flags/stop exists)
"""
import argparse
import json
import os
import signal
import subprocess
import time

CT = ["conntrack", "-E", "-e", "NEW,UPDATE,DESTROY", "-o", "timestamp,extended,id"]
FIB_QUERIES = {"spoke_rt": ["10.40.2.15", "10.50.1.20"], "gw": ["10.20.1.10"]}


def nsx(ns, cmd):
    return ["ip", "netns", "exec", ns] + cmd


def fib(ns, dst):
    out = subprocess.run(nsx(ns, ["ip", "-o", "route", "get", dst]), capture_output=True, text=True).stdout.split()
    return out[out.index("via") + 1] if "via" in out else "direct"


def counters(ns):
    r = subprocess.run(nsx(ns, ["nft", "-j", "list", "counters"]), capture_output=True, text=True)
    res = {}
    for item in json.loads(r.stdout or "{}").get("nftables", []):
        c = item.get("counter")
        if c:
            res[c["name"]] = c["packets"]
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    procs = []
    for ns, name in (("spoke_rt", "flow_spoke"), ("nva1", "fw_nva1"), ("nva2", "fw_nva2")):
        procs.append(subprocess.Popen(nsx(ns, CT), stdout=open(f"{a.out}/{name}.log", "w"), stderr=subprocess.DEVNULL))
    for ns in ("spoke_rt", "gw"):
        procs.append(subprocess.Popen(nsx(ns, ["ip", "-ts", "monitor", "route"]), stdout=open(f"{a.out}/routes_{ns}.log", "w")))

    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    fc, ff = open(f"{a.out}/counters.jsonl", "w"), open(f"{a.out}/fib.jsonl", "w")
    while running and not os.path.exists(f"{a.out}/flags/stop"):
        t = round(time.time(), 3)
        fc.write(json.dumps({"t": t, "nva1": counters("nva1"), "nva2": counters("nva2")}) + "\n")
        ff.write(json.dumps({"t": t, "hops": {f"{ns}>{d}": fib(ns, d) for ns, ds in FIB_QUERIES.items() for d in ds}}) + "\n")
        fc.flush(); ff.flush()
        time.sleep(1.0)
    for p in procs:
        p.terminate()


if __name__ == "__main__":
    main()
