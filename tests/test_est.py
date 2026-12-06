"""F17: established-session test (rule v3.2) on synthetic accounting samples."""
import numpy as np
import pandas as pd

from pipeline import causal

K = ("10.0.1.10", "10.0.3.10", 40000, 5432, "tcp")
TK = ("10.0.1.10", 40000, "10.0.3.10", 5432)


def acct(values, start=0.0, step=10.0, key=TK):
    ts = np.array([start + i * step for i in range(len(values))])
    return {"nva1": (ts, {key: {i: v for i, v in enumerate(values) if v is not None}})}


def rec(start, end, packets=60, ingested=None, key=K):
    return dict(key=key, start=start, end=end, packets=packets, ingested=end + 60 if ingested is None else ingested)


def test_inspected_session_counts_as_known_not_uninspected():
    a = acct([10 * i for i in range(20)])
    assert causal.est_counts(a, [rec(25, 85)], 0, 120, 300) == (1, 0)


def test_bypassed_session_counters_frozen():
    a = acct([10, 20, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30])
    assert causal.est_counts(a, [rec(35, 95)], 0, 120, 300) == (1, 1)


def test_untracked_before_record_is_ignored():
    a = acct([None, None, None, None, 5, 6, 7, 8, 9, 10])
    assert causal.est_counts(a, [rec(25, 85)], 0, 120, 300) == (0, 0)


def test_short_or_quiet_records_are_ignored():
    a = acct([10, 20, 30, 30, 30, 30, 30, 30])
    assert causal.est_counts(a, [rec(35, 45)], 0, 120, 300) == (0, 0)          # 10 s < 20 s
    assert causal.est_counts(a, [rec(35, 95, packets=2)], 0, 120, 300) == (0, 0)


def test_closed_session_is_unknown_not_uninspected():
    a = acct([10, 20, 30, 40, None, None, None, None, None, None])
    assert causal.est_counts(a, [rec(25, 75)], 0, 120, 300) == (0, 0)


def test_no_future_samples_or_records():
    a = acct([10, 20, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30])
    assert causal.est_counts(a, [rec(35, 95)], 0, 120, 90) == (0, 0)            # samples after the record not yet taken
    assert causal.est_counts(a, [rec(35, 95, ingested=400)], 0, 120, 300) == (0, 0)


def test_rule_v32_threshold():
    base = dict(n_new=0, matched=0, counter_pair=0.0, logged_pair=0, invalid_drops_pair=0, drops_missing=False,
                halfopen_bypass_frac=0.0, share_shift=0.0, N_nva1=0.0, L_nva1=0, N_nva2=0.0, L_nva2=0,
                clock_offset=np.nan, n_offsets=0)
    df = pd.DataFrame([dict(base, est_known=6, est_uninspected=6), dict(base, est_known=6, est_uninspected=1),
                       dict(base, est_known=6, est_uninspected=2), dict(base, est_known=np.nan, est_uninspected=np.nan)])
    r = causal.rule_v32(df)
    assert list(r["est"]) == [1, 0, 0, 0]          # 2 of 6 < half
    assert list(r["state"]) == ["violation", "healthy", "healthy", "no_traffic"]
    assert "established_uninspected" in r["reason"][0]
