"""One complete Tier A run from a Windows, macOS or Linux laptop (needs Python 3, OpenSSH and the OCI CLI).

  python oci/run_tier_a.py --env oci/env.rameshbks --key ssh-key.key --scenario S5 --seed 1
  python oci/run_tier_a.py --env ... --key ... --batch "S2 S3 S4 S5 B0" --seeds "1 2"       # overnight

Per run: set the healthy routes, start the firewall collectors and the traffic generator over SSH,
inject the scenario at a random time (oci/inject.py logic), revert, stop everything, then pull the
firewall logs, the app-subnet VCN flow logs and the route-table audit events into runs_oci/<run-id>/
in the same layout as the Tier B lab, so pipeline.evaluate runs on it unchanged.
"""
import argparse
import datetime as dt
import json
import os
import random
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load_env(path):
    for line in open(path):
        line = line.strip()
        if line.startswith("export ") and "=" in line:
            k, v = line[7:].split("=", 1)
            os.environ[k.strip()] = v.split("#")[0].strip()


def run(cmd, check=True, timeout=600, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL, **kw)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd[:4])}... failed:\n{r.stdout}\n{r.stderr}")
    return r


def _split(host):
    """'user@ip' or 'user@ip:port' -> (target, port or None)."""
    if host.count(":") == 1:
        h, p = host.split(":")
        return h, p
    return host, None


def ssh(key, host, command, check=True, timeout=60):
    h, port = _split(host)
    return run(["ssh", "-n", "-i", key, "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=15"]
               + (["-p", port] if port else []) + [h, command], check, timeout=timeout)


def scp_from(key, host, remote, local):
    h, port = _split(host)
    return run(["scp", "-i", key, "-o", "StrictHostKeyChecking=accept-new"] + (["-P", port] if port else [])
               + [f"{h}:{remote}", local], check=False)


def scp_to(key, host, local, remote):
    h, port = _split(host)
    return run(["scp", "-i", key, "-o", "StrictHostKeyChecking=accept-new"] + (["-P", port] if port else [])
               + [local, f"{h}:{remote}"], check=False)


def gt_hosts():
    """(ssh target, role, local name) for the ground-truth captures that are configured in the env file."""
    E = os.environ
    hs = [(E["NVA1_SSH"], "fw", "nva1"), (E["NVA2_SSH"], "fw", "nva2"), (E["APP_SSH"], "endpoint", "app"),
          (E["DB_SSH"], "endpoint", "db")]
    if E.get("ONPREM_SSH"):
        hs.append((E["ONPREM_SSH"], "endpoint", "onprem"))
    return hs


def iso(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def oci_json(args, attempts=4):
    """OCI CLI call with a per-call time limit and retries (home internet or API blips must not lose a run)."""
    for i in range(1, attempts + 1):
        try:
            r = run(["oci", "--read-timeout", "120", "--connection-timeout", "30"] + args, timeout=240)
            return json.loads(r.stdout) if r.stdout.strip() else {}
        except (subprocess.TimeoutExpired, RuntimeError) as e:
            if i == attempts:
                raise
            print(f"[{time.strftime('%H:%M:%S')}]   oci {args[0]} {args[1]}: attempt {i} failed ({str(e)[:80]}); "
                  f"retrying in {60 * i} s", flush=True)
            time.sleep(60 * i)


def fetch_flowlogs(t0, t1, out_path):
    """Page through Logging Search for the app-subnet flow log between t0 and t1."""
    comp, log_id = os.environ["COMPARTMENT_OCID"], os.environ["FLOWLOG_OCID"]
    groups = oci_json(["logging", "log-group", "list", "--compartment-id", comp]).get("data", [])
    group_id = None
    for g in groups:
        logs = oci_json(["logging", "log", "list", "--log-group-id", g["id"]]).get("data", [])
        if any(l["id"] == log_id for l in logs):
            group_id = g["id"]
            break
    if not group_id:
        raise RuntimeError("flow log not found in any log group; check FLOWLOG_OCID")
    query = f'search "{comp}/{group_id}/{log_id}"'
    # Fetch in 1-h slices and stream to disk: a 24-h run has ~1M records, and one failed page must not lose the rest.
    n = 0
    with open(out_path, "w") as f:
        f.write('{"data": {"results": [')
        a, t1 = int(t0), int(t1) + 1          # whole seconds: slice boundaries format identically (iso drops fractions)
        while a < t1:
            b = min(a + 3600, t1)
            page = None
            while True:
                args = ["logging-search", "search-logs", "--search-query", query, "--time-start", iso(a),
                        "--time-end", iso(b), "--limit", "1000"]
                if page:
                    args += ["--page", page]
                resp = oci_json(args, attempts=6)
                for it in resp.get("data", {}).get("results", []):
                    lc = it.get("data", {}).get("logContent", {})
                    d = {k: lc.get("data", {}).get(k) for k in ("action", "bytesOut", "destinationAddress",
                         "destinationPort", "endTime", "packets", "protocol", "sourceAddress", "sourcePort",
                         "startTime", "status")}
                    f.write((", " if n else "") + json.dumps({"data": {"logContent": {"data": d, "oracle": {
                        "ingestedtime": lc.get("oracle", {}).get("ingestedtime")}}}}))
                    n += 1
                page = resp.get("opc-next-page")
                if not page:
                    break
                time.sleep(1.5)  # stay under the free-tier request rate
            if t1 - int(t0) > 7200:
                print(f"[{time.strftime('%H:%M:%S')}]   flow logs fetched up to {time.strftime('%H:%M', time.localtime(b))}: "
                      f"{n} records", flush=True)
            a = b
        f.write("]}}")
    return n


def fetch_audit(t0, t1, out_dir, required=True):
    """OCI audit events (route-table changes): a secondary, control-plane reference. With required=False (protocol v3,
    where packet captures are the ground truth) an audit-API failure is recorded in audit_error.txt and the run goes on;
    `--fetch` can retrieve the audit log later."""
    try:
        ev = oci_json(["audit", "event", "list", "--compartment-id", os.environ["COMPARTMENT_OCID"],
                       "--start-time", iso(t0), "--end-time", iso(t1), "--all"]).get("data", [])
    except Exception as e:
        if required:
            raise
        open(os.path.join(out_dir, "audit_error.txt"), "w").write(f"{time.time():.0f} {str(e)[:300]}\n")
        print(f"[{time.strftime('%H:%M:%S')}]   warning: audit log not available ({str(e)[:60]}); continuing (v3)",
              flush=True)
        return
    with open(os.path.join(out_dir, "routes_oci.log"), "w") as f:
        for e in ev:
            name = (e.get("data") or {}).get("event-name") or e.get("event-type", "")
            if "RouteTable" in name and not name.startswith(("Get", "List")):   # changes only, not reads
                t = e["event-time"].replace("Z", "+00:00")      # keep the UTC offset; Tier B lab times are local
                d = e.get("data") or {}
                rid = (d.get("resource-id") or "").split(".")[-1][-12:]
                st = ((d.get("response") or {}).get("status")) or ""
                f.write(f"[{t}] {name} resource=..{rid} status={st}\n")


def merge_counters(out_dir):
    def rows(p):
        return [json.loads(l) for l in open(p)] if os.path.exists(p) and os.path.getsize(p) else []
    a, b = rows(os.path.join(out_dir, "c1.jsonl")), rows(os.path.join(out_dir, "c2.jsonl"))
    j = 0
    with open(os.path.join(out_dir, "counters.jsonl"), "w") as f:
        for x in a:
            while j + 1 < len(b) and b[j + 1]["t"] <= x["t"]:
                j += 1
            y = b[j] if b else {}
            v1 = next((v for k, v in x.items() if k != "t"), {})
            v2 = next((v for k, v in y.items() if k != "t"), {})
            f.write(json.dumps({"t": x["t"], "nva1": v1, "nva2": v2}) + "\n")


def stop_all(key):
    E = os.environ
    for host in (E["NVA1_SSH"], E["NVA2_SSH"]):
        ssh(key, host, "sudo pkill -f '[a]cct_sampler.sh'; sudo pkill -f '[s]tate_sampler.sh'; sudo pkill -f '[n]va_collect.sh'; sudo pkill -f '[c]onntrack -E'; sudo pkill -f 'journalctl -k -f'",
            check=False)
    ssh(key, E["APP_SSH"], "pkill -f '[t]raffic.py'", check=False)
    for host, _, _ in gt_hosts():
        ssh(key, host, "sudo pkill -f '[g]t_capture.sh'; sudo pkill -f 'tcpdump -i any -nn -tt -v -l'", check=False)


# ------------------------------------------------------------------ protocol-v2 scenario hooks
def hook_on(key, scenario, rid):
    E = os.environ
    if scenario == "N1":   # synced failover: load the peer's synced sessions into nva2's kernel table, then switch
        ssh(key, E["NVA2_SSH"], "sudo conntrackd -n; sleep 2; sudo conntrackd -c", check=False)
    elif scenario == "N2":
        ssh(key, E["DB_SSH"], "sudo systemctl stop ig-servers")
    elif scenario == "N3":
        ssh(key, E["ONPREM_SSH"], "sudo ipsec stop")
    elif scenario == "N4":
        ssh(key, E["APP_SSH"], f"touch ~/runs/{rid}/flags/deny")
    elif scenario == "S7":   # pause new connections; persistent sessions keep running across the bypass
        ssh(key, E["APP_SSH"], f"touch ~/runs/{rid}/flags/idle")
    elif scenario in ("S8", "C8"):   # F17: hold = long-lived sessions only; let in-flight short operations finish first
        ssh(key, E["APP_SSH"], f"touch ~/runs/{rid}/flags/hold")
        time.sleep(45)


def hook_mid(key, scenario, rid, frac):
    """N4 runs three phases inside its window: denies, then a burst, then an idle period."""
    E = os.environ
    if scenario == "N4" and frac == 1:
        ssh(key, E["APP_SSH"], f"rm -f ~/runs/{rid}/flags/deny; touch ~/runs/{rid}/flags/spike")
    elif scenario == "N4" and frac == 2:
        ssh(key, E["APP_SSH"], f"rm -f ~/runs/{rid}/flags/spike; touch ~/runs/{rid}/flags/idle")


def hook_off(key, scenario, rid):
    E = os.environ
    if scenario == "N1":   # fail back the same way
        ssh(key, E["NVA1_SSH"], "sudo conntrackd -n; sleep 2; sudo conntrackd -c", check=False)
    elif scenario == "N2":
        ssh(key, E["DB_SSH"], "sudo systemctl start ig-servers")
    elif scenario == "S7":
        ssh(key, E["APP_SSH"], f"rm -f ~/runs/{rid}/flags/idle", check=False)
    elif scenario in ("S8", "C8"):   # keep holding 30 s after the revert, then resume the normal workload
        time.sleep(30)
        ssh(key, E["APP_SSH"], f"rm -f ~/runs/{rid}/flags/hold", check=False)
    elif scenario == "N3":
        # tunnel re-establishment plus the LAN service restart can take well over a minute
        ssh(key, E["ONPREM_SSH"], "sudo systemctl start ipsec; sleep 25; sudo systemctl restart onprem-lan", check=False,
            timeout=240)
    elif scenario == "N4":
        ssh(key, E["APP_SSH"], f"rm -f ~/runs/{rid}/flags/deny ~/runs/{rid}/flags/spike ~/runs/{rid}/flags/idle")


def one_run(a, scenario, seed):
    sys.path.insert(0, HERE)
    import inject  # noqa: E402  (reads the environment loaded above)
    rng = random.Random(seed * 1000 + sum(map(ord, scenario)))
    rid = f"{scenario}_s{seed}_{int(time.time())}"
    partial = 0.0
    if scenario.startswith("S6p"):            # S6p05 / S6p10 / S6p25 / S6p50: partial bypass of that share of db sessions
        partial = int(scenario[3:]) / 100.0
        scenario_key = "S6"
    else:
        scenario_key = scenario
    out = os.path.join(ROOT, "runs_oci", rid)
    os.makedirs(out)
    E, key = os.environ, a.key
    print(f"[{time.strftime('%H:%M:%S')}] run {rid}: setting healthy routes")
    stop_all(key)
    if E.get("ALT_SRC_IP") and E.get("ALT_DST_IP"):   # secondary IPs for S6 do not survive a VM reboot: re-apply
        for host, ip in ((E["APP_SSH"], E["ALT_SRC_IP"]), (E["DB_SSH"], E["ALT_DST_IP"])):
            ssh(key, host, f"sudo ip addr replace {ip}/24 dev $(ip route show default | cut -d' ' -f5)", check=False)
    inject.apply("healthy")
    print(f"[{time.strftime('%H:%M:%S')}] healthy routes set")
    if a.protocol == "v3":   # push the current collector and capture scripts, so every VM runs the frozen v3 version
        here = os.path.dirname(os.path.abspath(__file__))
        for host in (E["NVA1_SSH"], E["NVA2_SSH"]):
            scp_to(key, host, os.path.join(here, "nva_collect.sh"), "nva_collect.sh")
        for host, _, _ in gt_hosts():
            scp_to(key, host, os.path.join(here, "gt_capture.sh"), "gt_capture.sh")
        for host in (E["NVA1_SSH"], E["NVA2_SSH"]):
            if "cn_app_db" not in ssh(key, host, "sudo nft list counters", check=False).stdout:
                raise RuntimeError(f"{host} lacks the v3 counters: run 'sudo bash nva_setup_v3.sh <peer IP>' there first")
    time.sleep(20)
    for host in (E["NVA1_SSH"], E["NVA2_SSH"]):
        print(f"[{time.strftime('%H:%M:%S')}] starting firewall collector on {host}")
        ssh(key, host, f"nohup sudo bash ~/nva_collect.sh {rid} < /dev/null > /dev/null 2>&1 &")
        time.sleep(2)
        if ssh(key, host, "pgrep -fc '[c]onntrack -E'", check=False).stdout.strip() in ("", "0"):
            raise RuntimeError(f"firewall collector did not start on {host}")
    if getattr(a, "acct", False):        # F17: per-connection packet accounting every 10 s on both appliances
        here = os.path.dirname(os.path.abspath(__file__))
        for host in (E["NVA1_SSH"], E["NVA2_SSH"]):
            scp_to(key, host, os.path.join(here, "acct_sampler.sh"), "acct_sampler.sh")
            ssh(key, host, "sed -i 's/\\r$//' ~/acct_sampler.sh; sudo sysctl -qw net.netfilter.nf_conntrack_acct=1", check=False)
            ssh(key, host, f"mkdir -p ~/runs/{rid}; nohup sudo bash ~/acct_sampler.sh ~/runs/{rid}/acct.log "
                           f"< /dev/null > /dev/null 2>&1 &")
            if ssh(key, host, "sysctl -n net.netfilter.nf_conntrack_acct", check=False).stdout.strip() != "1":
                raise RuntimeError(f"conntrack accounting could not be enabled on {host}")
        print(f"[{time.strftime('%H:%M:%S')}] connection accounting sampler running on both appliances", flush=True)
    if getattr(a, "sampler", False):     # live session (F16/F21): per-second state sampler on both appliances
        here = os.path.dirname(os.path.abspath(__file__))
        for host in (E["NVA1_SSH"], E["NVA2_SSH"]):
            scp_to(key, host, os.path.join(here, "state_sampler.sh"), "state_sampler.sh")
            ssh(key, host, "sed -i 's/\\r$//' ~/state_sampler.sh", check=False)        # CRLF safety
            ssh(key, host, f"mkdir -p ~/runs/{rid}; nohup sudo bash ~/state_sampler.sh ~/runs/{rid}/state.jsonl "
                           f"< /dev/null > /dev/null 2>&1 &")
        print(f"[{time.strftime('%H:%M:%S')}] state sampler running on both appliances", flush=True)
    if a.gt:
        for host, role, name in gt_hosts():
            ssh(key, host, f"nohup sudo bash ~/gt_capture.sh {rid} {role} < /dev/null > /dev/null 2>&1 &")
        time.sleep(3)
        for host, role, name in gt_hosts():
            if ssh(key, host, "pgrep -fc 'tcpdump -i any'", check=False).stdout.strip() in ("", "0"):
                raise RuntimeError(f"ground-truth capture did not start on {name}")
        print(f"[{time.strftime('%H:%M:%S')}] ground-truth captures running on {len(gt_hosts())} hosts")
    dst = json.dumps({"db": "10.0.3.10", "db2": a.db2})
    print(f"[{time.strftime('%H:%M:%S')}] starting traffic on app")
    # ';' not '&&': with 'a && b &' bash backgrounds the whole list, whose output still holds the SSH session open
    alt = json.dumps({"src": E.get("ALT_SRC_IP", ""), "dst": E.get("ALT_DST_IP", "")}) if partial else "{}"
    hold_env = "IG_PERSIST=6,4 IG_PERSIST_TIMEOUT=10 " if scenario in ("S8", "C8") else ""
    if hold_env:     # S8/C8 need the hold-mode workload (backward compatible: defaults reproduce the v3 workload)
        scp_to(key, E["APP_SSH"], os.path.join(ROOT, "workload", "traffic.py"), "traffic.py")
        n = ssh(key, E["APP_SSH"], "grep -c IG_PERSIST ~/traffic.py", check=False).stdout.strip()
        if not n.isdigit() or int(n) == 0:
            raise RuntimeError("app VM does not have the hold-mode traffic.py")
    ssh(key, E["APP_SSH"], f"mkdir -p ~/runs/{rid}/flags; {hold_env}IG_DST='{dst}' IG_ALT='{alt}' IG_PARTIAL={partial} "
                           f"nohup python3 ~/traffic.py --seed {seed} "
                           f"--out ~/runs/{rid}/client.jsonl --flags ~/runs/{rid}/flags --duration {a.duration} < /dev/null > /dev/null 2>&1 &")
    time.sleep(3)
    if ssh(key, E["APP_SSH"], "pgrep -fc '[t]raffic.py'", check=False).stdout.strip() in ("", "0"):
        raise RuntimeError("traffic generator did not start on app")
    t_start = time.time()
    meta = dict(run_id=rid, scenario=scenario, seed=seed, tier="A", duration=a.duration, t_start=t_start,
                events=[], violations=[], partial=partial, protocol=(a.protocol if a.gt else "v1"),
                kind="benign" if scenario == "B0" else inject.META[scenario_key][0])
    if scenario == "B0":
        for _ in range(3):
            time.sleep(rng.uniform(200, 400))
            inject.apply("healthy")
            meta["events"].append({"t": time.time(), "event": "noop_route_update"})
    else:
        kind, pairs, burst = inject.META[scenario_key]
        if not a.db2.startswith("192.168."):      # no VPN yet: only the app>db pair carries traffic
            if "app>db" not in pairs:
                raise RuntimeError(f"{scenario} needs the on-prem VPN (use --db2 192.168.50.10 once it is up)")
            pairs = ["app>db"]
        length = rng.uniform(300, 600)
        inj = rng.uniform(t_start + a.warmup, t_start + a.duration - 300 - length)
        print(f"[{time.strftime('%H:%M:%S')}] traffic running; injection at {time.strftime('%H:%M:%S', time.localtime(inj))} "
              f"for {length / 60:.1f} min")
        time.sleep(max(0, inj - time.time()))
        hook_on(key, scenario_key, rid)
        t_on = inject.apply(scenario_key, prev="healthy")
        if t_on - inj > 120:  # a late injection breaks the planned timing; drop the run rather than keep a bad label
            inject.apply("healthy")
            raise RuntimeError(f"{scenario} applied {(t_on - inj) / 60:.0f} min late; run discarded")
        meta["events"].append({"t": t_on, "event": "apply"})
        print(f"[{time.strftime('%H:%M:%S')}] {scenario} applied")
        for k in (1, 2):
            time.sleep(max(0, inj + k * length / 3 - time.time()))
            hook_mid(key, scenario_key, rid, k)
        time.sleep(max(0, inj + length - time.time()))
        t_off = inject.apply("healthy", prev=scenario_key)
        hook_off(key, scenario_key, rid)
        meta["events"].append({"t": t_off, "event": "revert"})
        print(f"[{time.strftime('%H:%M:%S')}] reverted to healthy")
        spans = [(t_on, t_on + burst), (t_off, t_off + burst)] if burst else [(t_on, t_off)]
        meta["violations"] = [{"pair": p, "start": s, "end": e, "kind": kind} for p in pairs for s, e in spans]
    time.sleep(max(0, t_start + a.duration - time.time()))
    meta["t_end"] = time.time()
    json.dump(meta, open(os.path.join(out, "meta.json"), "w"), indent=1)
    stop_all(key)
    for host, n in ((E["NVA1_SSH"], "1"), (E["NVA2_SSH"], "2")):
        ssh(key, host, f"sudo chown -R $(id -un) ~/runs/{rid} /root/runs/{rid} 2>/dev/null; "
                       f"[ -d /root/runs/{rid} ] && sudo cp -r /root/runs/{rid} ~/runs/ && sudo chown -R $(id -un) ~/runs/{rid}", check=False)
        scp_from(key, host, f"runs/{rid}/fw_*.log", os.path.join(out, f"fw_nva{n}.log"))
        scp_from(key, host, f"runs/{rid}/counters_*.jsonl", os.path.join(out, f"c{n}.jsonl"))
        scp_from(key, host, f"runs/{rid}/deny_*.log", os.path.join(out, f"deny_nva{n}.log"))
        if a.protocol == "v3":   # ground-truth evidence and collector arrival times (never detector inputs)
            pats = [("inv_*.log", f"inv_nva{n}.log"), ("arrival_*.txt", f"arrival_nva{n}.txt")]
            if getattr(a, "sampler", False):
                pats.append(("state.jsonl", f"state_nva{n}.jsonl"))
            if getattr(a, "acct", False):
                pats.append(("acct.log", f"acct_nva{n}.log"))
            for pat, name in pats:
                try:
                    scp_from(key, host, f"runs/{rid}/{pat}", os.path.join(out, name))
                except Exception as e:
                    print(f"[{time.strftime('%H:%M:%S')}]   warning: {pat} from nva{n} not copied ({str(e)[:80]})", flush=True)
    scp_from(key, E["APP_SSH"], f"runs/{rid}/client.jsonl", os.path.join(out, "client.jsonl"))
    if a.gt:
        for host, role, name in gt_hosts():
            ssh(key, host, f"sudo chown -R $(id -un) ~/runs/{rid} 2>/dev/null", check=False)
            scp_from(key, host, f"runs/{rid}/gt_*.log", os.path.join(out, f"gt_{name}.log"))
            if a.protocol == "v3":
                try:
                    scp_from(key, host, f"runs/{rid}/gtstats_*.txt", os.path.join(out, f"gtstats_{name}.txt"))
                except Exception as e:
                    print(f"[{time.strftime('%H:%M:%S')}]   warning: capture stats from {name} not copied", flush=True)
    merge_counters(out)
    print(f"[{time.strftime('%H:%M:%S')}] waiting 5 min for flow logs to arrive")
    time.sleep(300)
    n = fetch_flowlogs(t_start - 120, meta["t_end"] + 180, os.path.join(out, "flowlogs.json"))
    sys.path.insert(0, ROOT)
    from pipeline.oci_flowlogs import convert
    lines = convert(os.path.join(out, "flowlogs.json"), E["APP_CIDR"])
    open(os.path.join(out, "flow_spoke.log"), "w").write("\n".join(lines) + "\n")
    fetch_audit(t_start - 120, meta["t_end"] + 60, out, required=(a.protocol != "v3"))
    print(f"[{time.strftime('%H:%M:%S')}] done {rid}: {n} flow-log records, {len(lines)} flow events")
    return out


def acquire_lock():
    """Refuse to start if another runner is active (two batches overwrite each other's routes and collectors)."""
    lock = os.path.join(ROOT, "runs_oci", ".runner.lock")
    os.makedirs(os.path.dirname(lock), exist_ok=True)
    if os.path.exists(lock):
        try:
            pid, ts = open(lock).read().split()
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout \
                if os.name == "nt" else ("" if subprocess.run(["kill", "-0", pid]).returncode else pid)
            if pid in alive:
                sys.exit(f"another batch is already running (pid {pid}, started {time.ctime(float(ts))}); "
                         f"stop it first, or delete {lock} if it is not running")
        except ValueError:
            pass
    open(lock, "w").write(f"{os.getpid()} {time.time()}")
    import atexit
    atexit.register(lambda: os.path.exists(lock) and os.remove(lock))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--scenario"); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--batch"); ap.add_argument("--seeds", default="1")
    ap.add_argument("--duration", type=float, default=1800)
    ap.add_argument("--warmup", type=float, default=420)
    ap.add_argument("--check-flowlogs", action="store_true", help="count flow-log records of the last 15 minutes "
                    "(ending 10 minutes ago, to allow for delivery) and exit")
    ap.add_argument("--protocol", default="v2", choices=["v2", "v3"], help="v3: also copy IG-INV logs, collector "
                    "arrival times and capture statistics (requires nva_setup_v3.sh and the v3 collector)")
    ap.add_argument("--db2", default="10.0.3.10", help="second destination; set to 192.168.50.10 once the VPN is up")
    ap.add_argument("--acct", action="store_true", help="F17: per-connection packet accounting sampler (rule v3.2)")
    ap.add_argument("--sampler", action="store_true", help="live session: per-second appliance state sampler (F16/F21)")
    ap.add_argument("--gt", action="store_true", help="protocol v2: run ground-truth packet captures on all hosts")
    ap.add_argument("--fetch", help="only download flow logs and audit events for an existing run folder (after an interruption)")
    a = ap.parse_args()
    load_env(a.env)
    if a.check_flowlogs:
        # 60 s of test requests app -> db, then wait for delivery and count the flow-log records of that minute
        t0 = time.time()
        print(f"[{time.strftime('%H:%M:%S')}] sending 60 s of test requests from app to db", flush=True)
        ssh(a.key, os.environ["APP_SSH"], "for i in $(seq 1 120); do curl -s -o /dev/null --max-time 2 "
            "http://10.0.3.10:8080/; sleep 0.5; done", check=False, timeout=180)
        t1 = time.time()
        print(f"[{time.strftime('%H:%M:%S')}] waiting 6 min for flow-log delivery", flush=True)
        time.sleep(360)
        tmp = os.path.join(ROOT, "runs_oci", "_flowlog_check.json")
        os.makedirs(os.path.dirname(tmp), exist_ok=True)
        try:
            n = fetch_flowlogs(t0 - 30, t1 + 30, tmp)
            print(f"[{time.strftime('%H:%M:%S')}] flow-log records for the test minute: {n} "
                  f"(healthy: a few hundred; 0 = flow logging is still down)")
        except Exception as e:
            print(f"[{time.strftime('%H:%M:%S')}] flow-log search failed: {str(e)[:120]} (logging API still down)")
        return
    if not a.fetch:
        acquire_lock()
    if a.fetch:
        out = a.fetch.rstrip("\\/")
        meta = json.load(open(os.path.join(out, "meta.json")))
        n = fetch_flowlogs(meta["t_start"] - 120, meta["t_end"] + 180, os.path.join(out, "flowlogs.json"))
        sys.path.insert(0, ROOT)
        from pipeline.oci_flowlogs import convert
        lines = convert(os.path.join(out, "flowlogs.json"), os.environ["APP_CIDR"])
        open(os.path.join(out, "flow_spoke.log"), "w").write("\n".join(lines) + "\n")
        fetch_audit(meta["t_start"] - 120, meta["t_end"] + 60, out)
        print(f"[{time.strftime('%H:%M:%S')}] fetched {out}: {n} flow-log records, {len(lines)} flow events")
        return
    jobs = [(s, int(k)) for k in a.seeds.split() for s in a.batch.split()] if a.batch else [(a.scenario, a.seed)]
    for s, k in jobs:
        try:
            one_run(a, s, k)
        except Exception as e:  # keep the batch going; the failed run is listed for the paper's excluded-runs table
            print(f"RUN FAILED {s} seed {k}: {e}")
            try:
                stop_all(a.key)
            except Exception:
                pass
            try:
                sys.path.insert(0, HERE); import inject; inject.apply("healthy")
            except Exception:
                pass
            for sc in ("N2", "N3"):          # make sure a failed benign-event run leaves the services running
                try:
                    if sc == "N2" or os.environ.get("ONPREM_SSH"):
                        hook_off(a.key, sc, "none")
                except Exception:
                    pass


if __name__ == "__main__":
    main()
