"""Compare a re-scored episode ledger with the published one (results_v3/episodes_ledger.csv), restricted to the runs
present in the re-scored ledger. Exit code 1 on any difference.

usage: python3 -m pipeline.repro_compare <ledger dir> <published episodes_ledger.csv>
"""
import sys
import pandas as pd

COLS = ["run", "pair", "prop", "included", "detected", "detected_property"]


def main(d, pub):
    a = pd.read_csv(f"{d}/episodes_ledger.csv"); b = pd.read_csv(pub)
    b = b[b.run.isin(set(a.run))]
    for x in (a, b):
        x["onset_r"] = x.onset.round(0)
    k = COLS + ["onset_r"]
    a_ = a.sort_values(k[:3] + ["onset"]).reset_index(drop=True); b_ = b.sort_values(k[:3] + ["onset"]).reset_index(drop=True)
    same = len(a_) == len(b_) and a_[k].fillna(-9).equals(b_[k].fillna(-9))
    dt = max((a_.onset - b_.onset).abs().max(), (a_.latency - b_.latency).abs().max()) if same else float("nan")
    same = same and dt < 0.05       # on-prem clock mapping is a numerical fit: onsets may differ by milliseconds
    print(f"{d}: runs {a.run.nunique()}, episodes {len(a)} vs published {len(b)}; "
          f"detected {int(a[a.included].detected.sum())} vs {int(b[b.included].detected.sum())}; "
          f"verdicts identical, max onset/latency difference {dt * 1000:.1f} ms: {same}")
    a_, b_ = a_[k], b_[k]
    import os
    pa = os.path.join(os.path.dirname(pub), "alerts_ledger.csv")
    if os.path.exists(f"{d}/alerts_ledger.csv") and os.path.exists(pa):
        x = pd.read_csv(f"{d}/alerts_ledger.csv"); y = pd.read_csv(pa); y = y[y.run.isin(set(x.run) | set(a.run))]
        cols = [c for c in ("run", "pair", "t", "matched") if c in x and c in y]
        sa = x[cols].sort_values(cols).reset_index(drop=True); sb = y[cols].sort_values(cols).reset_index(drop=True)
        ok = sa.round(3).equals(sb.round(3))
        print(f"  alert ledger: {len(x)} vs published {len(y)} alert windows "
              f"({int((x.matched == "false alarm").sum()) if "matched" in x else "?"} false alarms); identical: {ok}")
        same = same and ok
    if not same:
        print(pd.concat([a_, b_]).drop_duplicates(keep=False).to_string())
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
