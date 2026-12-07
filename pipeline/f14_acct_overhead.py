"""Review of Draft 5, F14: overhead of per-connection accounting (OVHACCT_* session; oci/overhead_acct.py).

usage: python3 -m pipeline.f14_acct_overhead <OVHACCT dir> <out.md>
"""
import glob, json, os, re, sys
import numpy as np, pandas as pd


def phases_cpu(d, meta):
    rows = []
    for n in ("nva1", "nva2"):
        S = pd.DataFrame([json.loads(l) for l in open(f"{d}/state_{n}.jsonl") if l.strip()])
        cpu = np.array(S.cpu.tolist(), float); tot = cpu.sum(1); idle = cpu[:, 3] + cpu[:, 4]
        for ph in meta["phases"]:
            a, b = ph["t_start"] + 20, ph["t_end"] - 10
            m = (S.t >= a) & (S.t <= b); i = np.where(m)[0]
            if len(i) < 5:
                continue
            i0, i1 = i[0], i[-1]; dt = tot[i1] - tot[i0]
            tag = f"{ph['mode']}{ph['k']}_r{ph['rep']}"
            acct = glob.glob(f"{d}/acct_{n}/acct_{tag}.log")
            ent, gaps, size = [], [], 0
            if acct:
                size = os.path.getsize(acct[0]); ts, cnt = [], 0
                for line in open(acct[0]):
                    if line.startswith("###"):
                        if ts: ent.append(cnt)
                        ts.append(float(line.split()[1])); cnt = 0
                    else:
                        cnt += 1
                ent.append(cnt); gaps = np.diff(ts)
            rows.append(dict(nva=n, acct=ph["mode"], k=ph["k"], rep=ph["rep"],
                             cpu_busy_pct=100 * (1 - (idle[i1] - idle[i0]) / dt),
                             softirq_pct=100 * (cpu[i1, 6] - cpu[i0, 6]) / dt,
                             mem_avail_mb=S.mem_avail_kb[m].median() / 1024, conntrack_max=int(S.ct[m].max()),
                             acct_entries_median=float(np.median(ent)) if ent else 0,
                             sample_duration_s=float(np.median(gaps) - 10) if len(gaps) else np.nan,
                             acct_bytes_per_min=size / ((ph["t_end"] - ph["t_start"]) / 60) if acct else 0))
    return pd.DataFrame(rows)


def main(d, out):
    meta = json.load(open(f"{d}/meta.json"))
    R = phases_cpu(d, meta)
    rate = {}
    for ph in meta["phases"]:
        tag = f"{ph['mode']}{ph['k']}_r{ph['rep']}"
        n = sum(1 for f in glob.glob(f"{d}/client_{tag}_*.jsonl") for _ in open(f))
        rate[tag] = n / (ph["t_end"] - ph["t_start"])
    R["client_ops_per_s"] = [rate[f"{a}{k}_r{r}"] for a, k, r in zip(R.acct, R.k, R.rep)]
    A = R.groupby(["nva", "k", "acct"]).agg(cpu_busy_pct=("cpu_busy_pct", "mean"), cpu_min=("cpu_busy_pct", "min"),
                                           cpu_max=("cpu_busy_pct", "max"), softirq_pct=("softirq_pct", "mean"),
                                           mem_avail_mb=("mem_avail_mb", "mean"), conntrack_max=("conntrack_max", "max"),
                                           acct_entries=("acct_entries_median", "mean"),
                                           sample_duration_s=("sample_duration_s", "mean"),
                                           acct_kb_per_min=("acct_bytes_per_min", lambda x: x.mean() / 1024),
                                           client_ops_per_s=("client_ops_per_s", "mean")).round(2).reset_index()
    D = A.pivot_table(index=["nva", "k"], columns="acct", values=["cpu_busy_pct", "mem_avail_mb"])
    D["delta_cpu_points"] = (D[("cpu_busy_pct", "on")] - D[("cpu_busy_pct", "off")]).round(2)
    D["delta_mem_mb"] = (D[("mem_avail_mb", "off")] - D[("mem_avail_mb", "on")]).round(1)
    txt = ["# F14 overhead of per-connection accounting (" + os.path.basename(d) + "; 2 vCPU / 1 GB E2.1.Micro appliances)\n",
           __doc__.split("usage")[0].strip().replace("Review of Draft 5, F14: o", "O"),
           "\nv3 instrumentation on in every phase; accounting toggled (sysctl + 10-s sampler). Two interleaved repetitions "
           "per load level; cpu_busy_pct over both vCPUs, mean (min, max) of the repetitions.\n",
           "## Per phase\n", R.round(2).to_markdown(index=False), "\n## Mean by load\n", A.to_markdown(index=False),
           "\n## Accounting on minus off\n", D.reset_index().to_markdown(index=False)]
    open(out, "w").write("\n".join(txt) + "\n")
    print(A.to_string()); print(D.to_string())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
