"""Review of Draft 4b, F02: regression matrix of the established-session evidence (est_counts) and test E.

Synthetic accounting tables (samples every 10 s on nva1 / nva2) and flow-log records; each case states the expected
per-session outcome (skipped / known-inspected / known-uninspected) and the expected E verdict for a pair with the
listed sessions. Run as a module to write results_v3/f02_e_matrix.md; tests/test_e_matrix.py asserts every row.
"""
import sys
import numpy as np
import pandas as pd
from pipeline import causal

TS = np.arange(0.0, 300.0, 10.0)                      # accounting sample times
W0, W1, T = 120.0, 180.0, 270.0                       # window and decision time


def key(i):
    return ("10.0.1.10", f"10.0.3.10", 40000 + i, 5432)     # flow-record order: src, dst, sport, dport


def tk(i):
    k = key(i); return (k[0], k[2], k[1], k[3])


def rec(i, start=125.0, end=175.0, packets=50, ingested=230.0, reverse=False):
    k = key(i)
    if reverse:
        k = (k[1], k[0], k[3], k[2])
    return dict(key=k, start=start, end=end, packets=packets, ingested=ingested)


def hist(kind, upto=len(TS)):
    """Accounting history for one session on one appliance: sample index -> cumulative packets."""
    if kind == "inspected":
        return {j: 10 * j for j in range(upto)}
    if kind == "frozen":                                # tracked, ESTABLISHED, no packet since t=100
        return {j: 10 * min(j, 10) for j in range(upto)}
    if kind == "intermittent":                          # bypassed for part of the record, inspected again at t=160
        return {j: 10 * min(j, 10) + 10 * max(0, j - 16) for j in range(upto)}
    if kind == "closed":                                # entry disappears at t=150 (closed or expired)
        return {j: 10 * min(j, 10) for j in range(15)}
    if kind == "reset":                                 # entry replaced by a new incarnation, counters restart
        return {j: (10 * j if j < 14 else j - 14) for j in range(upto)}
    if kind == "appears_late":                          # entry created during the record (e.g. migration target)
        return {j: 10 * (j - 14) for j in range(14, upto)}
    raise ValueError(kind)


def run(sessions, recs_fn=None, ts_cut=None):
    """sessions: list of {nva: kind}; returns (known, uninspected, E)."""
    acct = {}
    for n in ("nva1", "nva2"):
        ts = TS if ts_cut is None else TS[TS <= ts_cut]
        table = {}
        for i, s in enumerate(sessions):
            if n in s:
                table[tk(i)] = {j: v for j, v in hist(s[n]).items() if j < len(ts)}
        acct[n] = (ts, table)
    recs = recs_fn(len(sessions)) if recs_fn else [rec(i) for i in range(len(sessions))]
    known, unins = causal.est_counts(acct, recs, W0, W1, T)
    E = unins >= causal.EST_MIN_SESSIONS and unins >= causal.EST_MIN_SHARE * max(known, 1)
    return known, unins, bool(E)


CASES = [
    # name, sessions, recs_fn, ts_cut, expected (known, uninspected, E), note
    ("all inspected", [{"nva1": "inspected"}] * 6, None, None, (6, 0, False), "healthy"),
    ("full bypass, 6 sessions", [{"nva1": "frozen"}] * 6, None, None, (6, 6, True), "S8 case"),
    ("full bypass, 1 session", [{"nva1": "frozen"}], None, None, (1, 1, False),
     "detection floor: >= 2 sessions needed"),
    ("bypass of 2 of 6 sessions", [{"nva1": "frozen"}] * 2 + [{"nva1": "inspected"}] * 4, None, None, (6, 2, False),
     "floor: >= 50% of active established sessions"),
    ("bypass of 3 of 6 sessions", [{"nva1": "frozen"}] * 3 + [{"nva1": "inspected"}] * 3, None, None, (6, 3, True), ""),
    ("directional bypass (one direction still inspected)", [{"nva1": "inspected"}] * 6, None, None, (6, 0, False),
     "not detected: orig+reply packets still increase (out of scope of E)"),
    ("session closed / expired during record", [{"nva1": "closed"}] * 6, None, None, (0, 0, False),
     "unknown, never uninspected"),
    ("idle session (2 packets)", [{"nva1": "frozen"}] * 6, lambda n: [rec(i, packets=2) for i in range(n)], None,
     (0, 0, False), "skipped: < 3 packets"),
    ("short record (15 s)", [{"nva1": "frozen"}] * 6, lambda n: [rec(i, start=150.0, end=165.0) for i in range(n)], None,
     (0, 0, False), "skipped: < 20 s"),
    ("record ingested after decision", [{"nva1": "frozen"}] * 6, lambda n: [rec(i, ingested=300.0) for i in range(n)],
     None, (0, 0, False), "causal: not yet available"),
    ("accounting samples not yet taken", [{"nva1": "frozen"}] * 6, None, 170.0, (0, 0, False),
     "no sample after record end by T: unknown"),
    ("duplicate flow records", [{"nva1": "frozen"}] * 3, lambda n: [rec(i) for i in range(n)] * 2, None, (3, 3, True),
     "counted once"),
    ("reverse-direction records only", [{"nva1": "frozen"}] * 6, lambda n: [rec(i, reverse=True) for i in range(n)],
     None, (0, 0, False), "only the originating direction is matched to accounting"),
    ("never tracked by an appliance", [{}] * 6, None, None, (0, 0, False), "no prior state: E cannot apply"),
    ("counter reset (new incarnation)", [{"nva1": "reset"}] * 6, None, None, (6, 0, False),
     "negative increase counted as inspected (no alarm; conservative)"),
    ("migration: old frozen, new appliance creates entry mid-record", [{"nva1": "frozen", "nva2": "appears_late"}] * 6,
     None, None, (6, 6, True), "LIMITATION: false E possible when sessions move to an appliance without prior entry"),
    ("intermittent bypass (inspected again within the record)", [{"nva1": "intermittent"}] * 6, None, None,
     (6, 0, False), "not detected: any appliance increase over the record counts as inspected"),
] + [
    (f"affected share {k}/10", [{"nva1": "frozen"}] * k + [{"nva1": "inspected"}] * (10 - k), None, None,
     (10, k, k >= 5), "F09 sweep: alarm iff >= 2 sessions and >= 50% of established sessions")
    for k in (1, 2, 3, 5, 7, 10)
] + [
    ("migration: both appliances tracked before record, new one counts", [{"nva1": "frozen", "nva2": "inspected"}] * 6,
     None, None, (6, 0, False), "sum over appliances"),
]


def table():
    rows = []
    for name, ses, rf, cut, exp, note in CASES:
        got = run(ses, rf, cut)
        rows.append(dict(case=name, sessions=len(ses), expected=str(exp), actual=str(got), ok=got == exp, note=note))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    T_ = table()
    open(sys.argv[1] if len(sys.argv) > 1 else "results_v3/f02_e_matrix.md", "w").write(
        "# F02 regression matrix of the established-session evidence (synthetic; tests/test_e_matrix.py)\n\n"
        "Outcome = (sessions with known evidence, of them uninspected, E alarm). Accounting sampled every 10 s; "
        "window [120, 180) s, decision at 270 s, records 125-175 s unless stated.\n\n" + T_.to_markdown(index=False) +
        "\n\nDetection floor of E: an alarm needs >= 2 established sessions on the pair that (i) an appliance tracked "
        "before their flow record started, (ii) show >= 3 packets over >= 20 s in the record, and (iii) show no "
        "orig+reply packet increase on any appliance over the record; and they must be >= 50% of the pair's established "
        "sessions with such evidence. Directional or partial-session bypass, single-session pairs and idle sessions are "
        "not detected by E. Migration to an appliance without a prior entry can mark sessions uninspected.\n")
    print(T_.to_string())
