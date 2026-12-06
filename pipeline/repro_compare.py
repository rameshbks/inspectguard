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
        x["onset_r"] = x.onset.round(3); x["lat_r"] = x.latency.round(3)
    k = COLS + ["onset_r", "lat_r"]
    a_, b_ = a[k].sort_values(k[:3] + ["onset_r"]).reset_index(drop=True), b[k].sort_values(k[:3] + ["onset_r"]).reset_index(drop=True)
    same = a_.fillna(-9).equals(b_.fillna(-9))
    print(f"{d}: runs {a.run.nunique()}, episodes {len(a)} vs published {len(b)}; "
          f"detected {int(a[a.included].detected.sum())} vs {int(b[b.included].detected.sum())}; identical: {same}")
    if not same:
        print(pd.concat([a_, b_]).drop_duplicates(keep=False).to_string())
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
