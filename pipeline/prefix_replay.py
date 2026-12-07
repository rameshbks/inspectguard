"""Review F06 (final): prefix-replay causality check.

Copy a run with every detector input stream cut at time T by its availability time, re-run the detector, and check
that every window decided by T (decision time <= T) has exactly the same verdict, reasons and evidence counts as in
the full replay. Streams and their availability times:
  flowlogs.json      OCI ingestion time            fw_nva*.log + arrival_nva*.txt   collector arrival time
  counters.jsonl     sample time (assumption)      acct_nva*.log                    sample time (assumption)
  flow_spoke.log     kernel time                   deny_nva*.log                    kernel time + 1 s

usage: python3 -m pipeline.prefix_replay <run dir> <rule v3|v31|v32> <T offset from run start, s>...
"""
import datetime as dt
import json, os, re, shutil, sys, tempfile
import pandas as pd
from pipeline import causal

COLS = ["alert", "fW", "fC", "state", "reason", "n_new", "matched", "counter_pair", "logged_pair",
        "invalid_drops_pair", "est_known", "est_uninspected"]
TS = re.compile(r"^\[(\d+\.\d+)\]")


def _iso(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def truncate(src, dst, T):
    shutil.copytree(src, dst)
    raw = json.load(open(os.path.join(src, "flowlogs.json")))
    res = raw["data"]["results"]
    def ing(r):          # same rule as causal.flow_records: ingestion time, else end time + 60 s
        lc = r.get("data", {}).get("logContent", {}); o = lc.get("oracle", {}); d = lc.get("data", {})
        return _iso(o["ingestedtime"]) if o.get("ingestedtime") else float(d.get("endTime", 0)) + 60
    keep = [r for r in res if ing(r) <= T]
    raw["data"]["results"] = keep
    json.dump(raw, open(os.path.join(dst, "flowlogs.json"), "w"))
    for n in ("nva1", "nva2"):
        arr = os.path.join(src, f"arrival_{n}.txt")
        ok = set()
        if os.path.exists(arr):
            lines = [l for l in open(arr) if l.strip() and float(l.split()[0]) <= T]
            ok = {l.split()[1] for l in lines}
            open(os.path.join(dst, f"arrival_{n}.txt"), "w").writelines(lines)
        fw = os.path.join(src, f"fw_{n}.log")
        if os.path.exists(fw):
            out = []
            for l in open(fw, errors="replace"):
                m = TS.match(l)
                if m and (m.group(1) in ok or (not ok and float(m.group(1)) + causal.AVAIL_BOUND <= T)):
                    out.append(l)
            open(os.path.join(dst, f"fw_{n}.log"), "w").writelines(out)
        for f, lag in ((f"deny_{n}.log", 1.0),):
            p = os.path.join(src, f)
            if os.path.exists(p):
                open(os.path.join(dst, f), "w").writelines(
                    l for l in open(p, errors="replace") if (TS.match(l) and float(TS.match(l).group(1)) + lag <= T))
        acct = os.path.join(src, f"acct_{n}.log")
        if os.path.exists(acct):
            out, cur_ok = [], False
            for l in open(acct):
                if l.startswith("###"):
                    cur_ok = float(l.split()[1]) <= T
                if cur_ok:
                    out.append(l)
            open(os.path.join(dst, f"acct_{n}.log"), "w").writelines(out)
    c = os.path.join(src, "counters.jsonl")
    open(os.path.join(dst, "counters.jsonl"), "w").writelines(
        l for l in open(c) if l.strip() and json.loads(l)["t"] <= T)
    fs = os.path.join(src, "flow_spoke.log")
    if os.path.exists(fs):
        open(os.path.join(dst, "flow_spoke.log"), "w").writelines(
            l for l in open(fs, errors="replace") if TS.match(l) and float(TS.match(l).group(1)) <= T)
    return len(res), len(keep)


def verdicts(run, rule):
    df, meta = causal.build(run)
    if rule == "v3":
        w, c, a, anyal, state, *_ = causal.rule_v3(df)
        df = df.assign(fW=w, fC=c, alert=a, state=state, reason="")
    else:
        r = causal.rule_v31(df) if rule == "v31" else causal.rule_v32(df)
        df = df.assign(fW=r["way"], fC=r["cont"], alert=r["alert"], state=r["state"], reason=r["reason"])
    return df, meta


def main(run, rule, offsets):
    full, meta = verdicts(run, rule)
    out = []
    for off in offsets:
        T = meta["t_start"] + float(off)
        with tempfile.TemporaryDirectory() as tmp:
            dst = os.path.join(tmp, os.path.basename(run))
            n_all, n_keep = truncate(run, dst, T)
            causal._CACHE.clear() if hasattr(causal, "_CACHE") else None
            part, _ = verdicts(dst, rule)
        dec = full[full.decision_t <= T].set_index(["pair", "t"])
        p = part.set_index(["pair", "t"]).reindex(dec.index)
        cols = [c for c in COLS if c in dec.columns]
        def norm(x):     # compare values, not dtypes (int 232 vs float 232.0)
            return x.fillna(-9).astype(str).replace(r"\.0$", "", regex=True)
        A, B = norm(dec[cols]), norm(p[cols])
        diff = int((A != B).any(axis=1).sum()); same = diff == 0
        out.append(dict(run=os.path.basename(run), rule=rule, T_offset_s=off, flow_records_kept=f"{n_keep}/{n_all}",
                        windows_decided=len(dec), windows_differing=diff, identical=same))
        print(out[-1], flush=True)
    return out


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
