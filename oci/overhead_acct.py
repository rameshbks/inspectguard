"""Review of Draft 5, F14: appliance overhead of per-connection accounting (rule v3.2's established-session test).

The v3 instrumentation (per-pair counters, collectors) stays ON in every phase; only the accounting is toggled:
  acct ON : net.netfilter.nf_conntrack_acct=1 and acct_sampler.sh (conntrack -L every 10 s)
  acct OFF: nf_conntrack_acct=0, sampler stopped
Phases (interleaved, two repetitions): for rep in 1, 2: for k in 1, 4, 8: OFF then ON, --phase-seconds each, with k
parallel copies of the standard workload on app. A per-second state sampler runs on both appliances throughout.

  python oci/overhead_acct.py --env oci/env.rameshbks --key KEY --db2 192.168.50.10
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_tier_a as R   # noqa: E402

NVAS = ("NVA1_SSH", "NVA2_SSH")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def acct(key, host, rid, on, tag):
    if on:
        R.ssh(key, host, f"sudo sysctl -qw net.netfilter.nf_conntrack_acct=1; nohup sudo bash ~/acct_sampler.sh "
                         f"~/runs/{rid}/acct_{tag}.log < /dev/null > /dev/null 2>&1 &", check=False)
    else:
        R.ssh(key, host, "sudo pkill -f '[a]cct_sampler.sh'; sudo sysctl -qw net.netfilter.nf_conntrack_acct=0",
              check=False)
    return R.ssh(key, host, "sysctl -n net.netfilter.nf_conntrack_acct", check=False).stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", required=True); ap.add_argument("--key", required=True)
    ap.add_argument("--db2", default="192.168.50.10")
    ap.add_argument("--phase-seconds", type=int, default=180)
    a = ap.parse_args()
    R.load_env(a.env); E = os.environ; key = a.key
    import inject        # noqa: E402
    rid = time.strftime("OVHACCT_%Y%m%d_%H%M%S")
    out = os.path.join(R.ROOT, "runs_oci", rid); os.makedirs(out, exist_ok=True)
    meta = dict(run_id=rid, phase_seconds=a.phase_seconds, phases=[])
    R.stop_all(key)
    inject.apply("healthy"); log("healthy routes set")
    for v in NVAS:
        for f in ("state_sampler.sh", "nva_collect.sh", "acct_sampler.sh"):
            R.scp_to(key, E[v], os.path.join(R.HERE, f), f)
        R.ssh(key, E[v], "sed -i 's/\\r$//' ~/state_sampler.sh ~/nva_collect.sh ~/acct_sampler.sh", check=False)
        if "cn_app_db" not in R.ssh(key, E[v], "sudo nft list counters", check=False).stdout:
            raise RuntimeError(f"{E[v]} lacks the v3 counters; run nva_setup_v3.sh there first")
        R.ssh(key, E[v], f"mkdir -p ~/runs/{rid}; nohup sudo bash ~/state_sampler.sh ~/runs/{rid}/state.jsonl "
                         f"< /dev/null > /dev/null 2>&1 &")
        R.ssh(key, E[v], f"nohup sudo bash ~/nva_collect.sh {rid} < /dev/null > /dev/null 2>&1 &")
    log("state samplers and v3 collectors running on both appliances")
    dst = json.dumps({"db": "10.0.3.10", "db2": a.db2})
    try:
        for rep in (1, 2):
            for k in (1, 4, 8):
                for mode in ("off", "on"):
                    tag = f"{mode}{k}_r{rep}"
                    st = [acct(key, E[v], rid, mode == "on", tag) for v in NVAS]
                    log(f"accounting {mode} (nf_conntrack_acct = {st})")
                    time.sleep(30)                      # settle
                    t0 = time.time()
                    for i in range(k):
                        R.ssh(key, E["APP_SSH"], f"mkdir -p ~/runs/{rid}/flags; IG_DST='{dst}' IG_ALT='{{}}' IG_PARTIAL=0 "
                                                 f"nohup python3 ~/traffic.py --seed {200 + 10 * k + i + 100 * rep} "
                                                 f"--out ~/runs/{rid}/client_{tag}_{i}.jsonl --flags ~/runs/{rid}/flags "
                                                 f"--duration {a.phase_seconds} < /dev/null > /dev/null 2>&1 &")
                    log(f"phase {tag}: {k} traffic generators for {a.phase_seconds} s")
                    time.sleep(a.phase_seconds + 5)
                    R.ssh(key, E["APP_SSH"], "pkill -f '[t]raffic.py'", check=False)
                    meta["phases"].append(dict(mode=mode, k=k, rep=rep, t_start=t0, t_end=time.time()))
                    json.dump(meta, open(os.path.join(out, "meta.json"), "w"), indent=1)
                    time.sleep(20)                      # drain
    finally:
        for v in NVAS:
            acct(key, E[v], rid, False, "end")
        R.stop_all(key)
        for n, v in (("1", "NVA1_SSH"), ("2", "NVA2_SSH")):
            os.makedirs(os.path.join(out, f"acct_nva{n}"), exist_ok=True)
            R.ssh(key, E[v], f"sudo chown -R $(id -un) ~/runs/{rid}", check=False)
            R.scp_from(key, E[v], f"runs/{rid}/state.jsonl", os.path.join(out, f"state_nva{n}.jsonl"))
            R.scp_from(key, E[v], f"runs/{rid}/acct_*.log", os.path.join(out, f"acct_nva{n}"))
        R.run(["scp", "-i", key, "-o", "StrictHostKeyChecking=accept-new",
               f"{R._split(E['APP_SSH'])[0]}:runs/{rid}/client_*.jsonl", out], check=False)
        meta["t_end"] = time.time()
        json.dump(meta, open(os.path.join(out, "meta.json"), "w"), indent=1)
        log(f"done {rid}: {out}")


if __name__ == "__main__":
    main()
