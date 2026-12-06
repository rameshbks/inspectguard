"""Targeted live session, part 2 (F21): InspectGuard overhead on the appliances.

Phases of --phase-seconds each, healthy routes, k parallel copies of the standard traffic generator on app:
  instrumentation ON  (per-pair unique-counter set rules + collectors):  k = 1, 2, 4, 8
  instrumentation OFF (set rules removed, collectors stopped):          k = 1, 4, 8
A per-second state sampler runs on both appliances throughout (same cost in every phase). At the end the firewall
table is restored from /etc/nftables.conf and checked.

  python oci/overhead.py --env oci/env.rameshbks --key KEY --db2 192.168.50.10
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_tier_a as R   # noqa: E402

NVAS = ("NVA1_SSH", "NVA2_SSH")
DEL_SET_RULES = ("for h in $(sudo nft -a list chain inet fw forward | grep -E 'seen_app_(db|onprem)' | "
                 "grep -o 'handle [0-9]*' | awk '{print $2}'); do sudo nft delete rule inet fw forward handle $h; done; "
                 "sudo nft list chain inet fw forward | grep -c seen_app || true")
# Restore = one atomic nft transaction ("delete table" + the saved 'table inet fw' block from /etc/nftables.conf):
# if the check or the load fails, nothing changes. Prints the number of seen_app rules afterwards (expect 2).
RESTORE = ("awk '/^table inet fw \\{/{p=1} p{print} p&&/^\\}/{exit}' /etc/nftables.conf > /tmp/ig_fw.nft; "
           "grep -q seen_app_db /tmp/ig_fw.nft && (echo 'delete table inet fw'; cat /tmp/ig_fw.nft) > /tmp/ig_restore.nft "
           "&& sudo nft -c -f /tmp/ig_restore.nft && sudo nft -f /tmp/ig_restore.nft; "
           "sudo nft list chain inet fw forward | grep -c seen_app")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", required=True); ap.add_argument("--key", required=True)
    ap.add_argument("--db2", default="192.168.50.10")
    ap.add_argument("--phase-seconds", type=int, default=300)
    a = ap.parse_args()
    R.load_env(a.env); E = os.environ; key = a.key
    import inject        # noqa: E402  (reads the environment loaded above, as in run_tier_a)
    rid = time.strftime("OVH_%Y%m%d_%H%M%S")
    out = os.path.join(R.ROOT, "runs_oci", rid); os.makedirs(out, exist_ok=True)
    meta = dict(run_id=rid, phase_seconds=a.phase_seconds, phases=[])
    R.stop_all(key)
    inject.apply("healthy"); log("healthy routes set")
    for v in NVAS:
        for f in ("state_sampler.sh", "nva_collect.sh"):
            R.scp_to(key, E[v], os.path.join(R.HERE, f), f)
        R.ssh(key, E[v], "sed -i 's/\\r$//' ~/state_sampler.sh ~/nva_collect.sh", check=False)   # CRLF safety
        if "cn_app_db" not in R.ssh(key, E[v], "sudo nft list counters", check=False).stdout:
            raise RuntimeError(f"{E[v]} lacks the v3 counters; run nva_setup_v3.sh there first")
        R.ssh(key, E[v], f"mkdir -p ~/runs/{rid}; nohup sudo bash ~/state_sampler.sh ~/runs/{rid}/state.jsonl "
                         f"< /dev/null > /dev/null 2>&1 &")
    log("state samplers running")
    dst = json.dumps({"db": "10.0.3.10", "db2": a.db2})
    mode_now = None
    try:
        for mode, k in (("on", 1), ("on", 2), ("on", 4), ("on", 8), ("off", 1), ("off", 4), ("off", 8)):
            if mode != mode_now:
                for v in NVAS:
                    if mode == "on":
                        R.ssh(key, E[v], f"nohup sudo bash ~/nva_collect.sh {rid} < /dev/null > /dev/null 2>&1 &")
                    else:
                        R.ssh(key, E[v], "sudo pkill -f '[n]va_collect.sh'; sudo pkill -f '[c]onntrack -E'; "
                                         "sudo pkill -f 'journalctl -k -f'", check=False)
                        left = R.ssh(key, E[v], DEL_SET_RULES, check=False).stdout.strip().splitlines()
                        log(f"{E[v]}: set rules removed (remaining: {left[-1] if left else '?'})")
                mode_now = mode
                time.sleep(30)
            t0 = time.time()
            for i in range(k):
                R.ssh(key, E["APP_SSH"], f"mkdir -p ~/runs/{rid}/flags; IG_DST='{dst}' IG_ALT='{{}}' IG_PARTIAL=0 "
                                         f"nohup python3 ~/traffic.py --seed {100 + 10 * k + i} "
                                         f"--out ~/runs/{rid}/client_{mode}{k}_{i}.jsonl --flags ~/runs/{rid}/flags "
                                         f"--duration {a.phase_seconds} < /dev/null > /dev/null 2>&1 &")
            log(f"phase {mode} x{k}: {k} traffic generators for {a.phase_seconds} s")
            time.sleep(a.phase_seconds + 5)
            R.ssh(key, E["APP_SSH"], "pkill -f '[t]raffic.py'", check=False)
            meta["phases"].append(dict(mode=mode, k=k, t_start=t0, t_end=time.time()))
            json.dump(meta, open(os.path.join(out, "meta.json"), "w"), indent=1)
            time.sleep(25)   # drain between phases
    finally:
        for v in NVAS:
            r = R.ssh(key, E[v], RESTORE, check=False)
            ok = r.stdout.strip().endswith("2")
            log(f"{E[v]}: firewall table restored: {'OK' if ok else 'CHECK! ' + (r.stdout + r.stderr)[-200:]}")
        R.stop_all(key)
        for n, v in (("1", "NVA1_SSH"), ("2", "NVA2_SSH")):
            R.ssh(key, E[v], f"sudo chown -R $(id -un) ~/runs/{rid}", check=False)
            R.scp_from(key, E[v], f"runs/{rid}/state.jsonl", os.path.join(out, f"state_nva{n}.jsonl"))
            R.scp_from(key, E[v], f"runs/{rid}/counters_*.jsonl", os.path.join(out, f"c{n}.jsonl"))
        R.run(["scp", "-i", key, "-o", "StrictHostKeyChecking=accept-new", f"{R._split(E['APP_SSH'])[0]}:runs/{rid}/client_*.jsonl", out], check=False)
        meta["t_end"] = time.time()
        json.dump(meta, open(os.path.join(out, "meta.json"), "w"), indent=1)
        log(f"done {rid}: {out}")


if __name__ == "__main__":
    main()
