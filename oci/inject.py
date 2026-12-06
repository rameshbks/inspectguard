"""Tier A fault injector for Oracle Cloud. Run from your laptop (OCI CLI configured, `source oci/env`).

  python3 oci/inject.py --scenario S1 --seed 1 --duration 1800 --out runs_oci

Every scenario is a complete desired state of the four route tables; the injector switches
healthy -> scenario -> healthy at random times and writes meta.json in the same schema as Tier B.
STATUS: written against the OCI CLI documentation, NOT yet run against a live tenancy. Test S1 first (guide step 10).
"""
import argparse
import json
import os
import random
import subprocess
import time

E = os.environ
NVA1, NVA2, DRG, IGW = E.get("NVA1_PRIVIP_OCID"), E.get("NVA2_PRIVIP_OCID"), E.get("DRG_OCID"), E.get("IGW_OCID")
APP, DB, ONPREM, ONPREM_SPEC = E.get("APP_CIDR"), E.get("DB_CIDR"), E.get("ONPREM_CIDR"), E.get("ONPREM_SPECIFIC")
RT = {"app": E.get("RT_APP_OCID"), "db": E.get("RT_DB_OCID"), "ingress": E.get("RT_INGRESS_OCID"), "fw": E.get("RT_FW_OCID")}
PAIRS = ["app>db", "app>onprem"]
# partial bypass (S6): one extra app source IP and one extra db IP whose sessions are routed around the firewall
ALT_SRC, ALT_DST = E.get("ALT_SRC_IP"), E.get("ALT_DST_IP")
ALT_SRC_OCID, ALT_DST_OCID = E.get("ALT_SRC_PRIVIP_OCID"), E.get("ALT_DST_PRIVIP_OCID")


def rule(dst, target):
    return {"destination": dst, "destinationType": "CIDR_BLOCK", "networkEntityId": target}


def state(nva_fwd=None, nva_ret=None, **over):
    """Desired rules per route table. The internet route (SSH/apt) is always kept on app, db and fw tables."""
    nva_fwd, nva_ret = nva_fwd or NVA1, nva_ret or NVA1
    s = {
        "app": [rule(DB, nva_fwd), rule(ONPREM, nva_fwd)],          # spoke route table -> firewall
        "db": [rule(APP, nva_ret)],                                  # return from db subnet -> firewall
        "ingress": [rule(APP, nva_ret)],                             # return from on-prem (DRG attachment) -> firewall
        "fw": [rule(ONPREM, DRG)],                                   # firewall subnet -> on-prem via DRG
    }
    s.update(over)
    for k in ("app", "db", "fw"):
        s[k] = s[k] + [rule("0.0.0.0/0", IGW)]
    return s


SCEN = {
    "healthy": lambda: state(),
    # S1 route precedence: a more-specific on-prem rule to the DRG beats the /24 -> firewall rule (longest prefix),
    # and the matching return rule is removed, so app<->on-prem flows skip the firewall in both directions.
    "S1": lambda: state(app=[rule(DB, NVA1), rule(ONPREM, NVA1), rule(ONPREM_SPEC, DRG)], ingress=[]),
    # S2 asymmetric return: forward via nva1, return via nva2
    "S2": lambda: state(nva_fwd=NVA1, nva_ret=NVA2),
    # S3 HA failover to nva2 without session sync (revert = fail back)
    "S3": lambda: state(nva_fwd=NVA2, nva_ret=NVA2),
    # S4 route-table tampering with a stolen credential: all firewall rules removed (implicit VCN routing + DRG)
    "S4": lambda: state(app=[rule(ONPREM, DRG)], db=[], ingress=[]),
    # S5 coverage gap: the db subnet is not covered by any firewall rule (new subnet, rule never added)
    "S5": lambda: state(app=[rule(ONPREM, NVA1)], db=[]),
    # S6 partial bypass: sessions between ALT_SRC and ALT_DST (a fraction set by the traffic generator) are routed
    # directly in both directions by /32 rules, all other app<->db sessions still traverse nva1
    "S6": lambda: state(app=[rule(DB, NVA1), rule(ONPREM, NVA1), rule(f"{ALT_DST}/32", ALT_DST_OCID)],
                        db=[rule(APP, NVA1), rule(f"{ALT_SRC}/32", ALT_SRC_OCID)]),
    # S7 established-session bypass (v3, review P0-04): the S4 routes, while the runner pauses all NEW connections so
    # only persistent sessions, inspected when they started, now cross without any firewall
    "S7": lambda: state(app=[rule(ONPREM, DRG)], db=[], ingress=[]),
    # S8 established-only bypass (review F17): the S4 routes, written to all tables IN PARALLEL (so long-lived sessions
    # are not half-switched for ~24 s), while the runner holds the workload to its long-lived sessions only
    "S8": lambda: state(app=[rule(ONPREM, DRG)], db=[], ingress=[]),
    # C8 control for S8: the same hold period with healthy routes
    "C8": lambda: state(),
    # N1 benign: failover to nva2 WITH conntrackd state sync (the runner commits the synced state before switching)
    "N1": lambda: state(nva_fwd=NVA2, nva_ret=NVA2),
    # N2-N4 benign operational events: routes stay healthy, the runner acts on hosts or traffic
    "N2": lambda: state(), "N3": lambda: state(), "N4": lambda: state(),
}
META = {"S1": ("route_precedence", ["app>onprem"], 0), "S2": ("asymmetric_return", PAIRS, 0),
        "S3": ("ha_state_loss", PAIRS, 60), "S4": ("route_tamper", PAIRS, 0), "S5": ("coverage_gap", ["app>db"], 0),
        "S6": ("partial_bypass", ["app>db"], 0), "S7": ("established_session_bypass", PAIRS, 0),
        "S8": ("established_only_bypass", PAIRS, 0), "C8": ("benign_established_only", [], 0),
        "N1": ("benign_synced_failover", [], 0), "N2": ("benign_app_outage", [], 0),
        "N3": ("benign_vpn_outage", [], 0), "N4": ("benign_deny_burst_idle", [], 0)}


def _update(k, rules):
    """One route-table update with a hard time limit; the CLI's own retry loop can otherwise wait for an hour."""
    cmd = ["oci", "--no-retry", "--read-timeout", "60", "--connection-timeout", "20",
           "network", "route-table", "update", "--rt-id", RT[k], "--route-rules", json.dumps(rules), "--force"]
    for attempt in range(1, 6):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=90, stdin=subprocess.DEVNULL)
            if r.returncode == 0:
                return
            err = (r.stderr or "").strip().splitlines()[-1:] or ["?"]
        except subprocess.TimeoutExpired:
            err = ["timed out after 90 s"]
        print(f"[{time.strftime('%H:%M:%S')}]   route table {k}: attempt {attempt} failed ({err[0][:120]}); retrying in 20 s",
              flush=True)
        time.sleep(20)
    raise RuntimeError(f"route table {k} could not be updated after 5 attempts")


def apply(name, prev=None):
    """Switch to state `name`. With `prev`, only the route tables that differ from state `prev` are updated
    (fewer API calls, so the change lands closer to the planned time); otherwise all four are rewritten."""
    want = SCEN[name]()
    old = SCEN[prev]() if prev else {}
    todo = [(k, rules) for k, rules in want.items() if not (prev and old.get(k) == rules)]
    if "S8" in (name, prev) and len(todo) > 1:     # all tables at once: the gap between them is ~1 s, not ~12 s each
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(len(todo)) as ex:
            list(ex.map(lambda kr: _update(*kr), todo))
        return time.time()
    for k, rules in todo:
        _update(k, rules)
    return time.time()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", required=True, choices=list(SCEN) + ["B0"])  # "healthy" = set the healthy state and exit
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--duration", type=float, default=1800)   # 30 min per run, 60 s windows
    ap.add_argument("--warmup", type=float, default=420)
    ap.add_argument("--out", default="runs_oci")
    a = ap.parse_args()
    if a.scenario == "healthy":
        apply("healthy"); print("healthy route state applied"); return
    rng = random.Random(a.seed * 1000 + hash(a.scenario) % 997)
    rid = f"{a.scenario}_s{a.seed}_{int(time.time())}"
    os.makedirs(f"{a.out}/{rid}", exist_ok=True)
    apply("healthy")
    t_start = time.time()
    meta = dict(run_id=rid, scenario=a.scenario, seed=a.seed, tier="A", duration=a.duration, t_start=t_start,
                events=[], violations=[], kind="benign" if a.scenario == "B0" else META[a.scenario][0])
    print(f"run {rid}: start collectors on nva1/nva2 and the workload on the app VM now (guide step 9)")
    if a.scenario != "B0":
        kind, pairs, burst = META[a.scenario]
        length = rng.uniform(300, 600)
        inj = rng.uniform(t_start + a.warmup, t_start + a.duration - 300 - length)
        time.sleep(max(0, inj - time.time()))
        t_on = apply(a.scenario); meta["events"].append({"t": t_on, "event": "apply"})
        time.sleep(max(0, inj + length - time.time()))
        t_off = apply("healthy"); meta["events"].append({"t": t_off, "event": "revert"})
        spans = [(t_on, t_on + burst), (t_off, t_off + burst)] if burst else [(t_on, t_off)]
        meta["violations"] = [{"pair": p, "start": s, "end": e, "kind": kind} for p in pairs for s, e in spans]
    else:  # benign: re-apply the healthy state (a no-op route update) and an unrelated rule change
        for _ in range(3):
            time.sleep(rng.uniform(200, 400))
            apply("healthy"); meta["events"].append({"t": time.time(), "event": "noop_route_update"})
    time.sleep(max(0, t_start + a.duration - time.time()))
    meta["t_end"] = time.time()
    json.dump(meta, open(f"{a.out}/{rid}/meta.json", "w"), indent=1)
    print(f"done: {a.out}/{rid}  -> now run oci/fetch_run.sh {rid}")


if __name__ == "__main__":
    main()
