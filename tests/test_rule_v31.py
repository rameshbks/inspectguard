"""F06: full decision table of rule v3.1. Every pair-window gets an explicit state and reason; missing evidence is
never 'healthy'; reliable continuity evidence survives unrelated coverage-evidence loss."""
import numpy as np
import pandas as pd
import pytest

from pipeline import causal

BASE = dict(n_new=100, matched=100, counter_pair=100.0, logged_pair=100, invalid_drops_pair=0, drops_missing=False,
            halfopen_bypass_frac=0.0, share_shift=0.0, N_nva1=100.0, L_nva1=100, N_nva2=0.0, L_nva2=0,
            clock_offset=0.3, n_offsets=60)


def verdict(**kw):
    row = dict(BASE); row.update(kw)
    r = causal.rule_v31(pd.DataFrame([row]))
    return r["state"][0], r["reason"][0], r["way"][0], r["cont"][0]


CASES = [
    # (name, overrides, expected state, reason must contain, W, K)
    ("healthy, full coverage", {}, "healthy", "", 0, 0),
    ("bypass 30%", dict(matched=70, logged_pair=70, counter_pair=70.0, L_nva1=70, N_nva1=70.0), "violation", "coverage_bound", 1, 0),
    ("pair drops", dict(invalid_drops_pair=150), "violation", "pair_drops", 0, 1),
    ("no traffic", dict(n_new=0, matched=0, counter_pair=0.0, logged_pair=0, N_nva1=0.0, L_nva1=0), "no_traffic", "", 0, 0),
    ("no new sessions, little counter activity", dict(n_new=0, matched=0, counter_pair=3.0, logged_pair=3, N_nva1=3.0, L_nva1=3),
     "healthy", "no_new_sessions", 0, 0),
    ("flow evidence missing", dict(n_new=0, matched=0, counter_pair=40.0, logged_pair=40, N_nva1=40.0, L_nva1=40),
     "degraded", "flow_evidence_missing", 0, 0),
    ("complete bypass, zero firewall counts", dict(matched=0, counter_pair=0.0, logged_pair=0, N_nva1=0.0, L_nva1=0),
     "violation", "coverage_bound", 1, 0),
    ("small sample, no alarm", dict(n_new=12, matched=12, counter_pair=12.0, logged_pair=12, N_nva1=12.0, L_nva1=12),
     "healthy", "low_power", 0, 0),
    ("counter reset (negative delta -> missing)", dict(counter_pair=np.nan, N_nva1=np.nan, matched=100), "degraded", "counter_missing", 0, 0),
    ("counter missing", dict(counter_pair=np.nan, N_nva1=np.nan), "degraded", "counter_missing", 0, 0),
    ("completeness 0.4", dict(matched=40, logged_pair=40, L_nva1=40), "degraded", "low_completeness", 0, 0),
    ("zero completeness", dict(matched=0, logged_pair=0, L_nva1=0), "degraded", "low_completeness", 0, 0),
    ("appliance log missing", dict(N_nva1=60.0, L_nva1=10, N_nva2=40.0, L_nva2=40, logged_pair=50, matched=50),
     "degraded", "nva1_log_missing", 0, 0),
    ("clock offset 40 s", dict(clock_offset=40.0, n_offsets=55, matched=0), "degraded", "clock_offset", 0, 0),
    ("clock offset among bypassed sessions only", dict(clock_offset=-200.0, n_offsets=5, matched=10, logged_pair=10,
                                                       counter_pair=10.0, N_nva1=10.0, L_nva1=10), "violation", "coverage_bound", 1, 0),
    ("drop counter missing", dict(drops_missing=True), "degraded", "drop_counter_missing", 0, 0),
    ("continuity reliable while coverage unknown", dict(counter_pair=np.nan, N_nva1=np.nan, invalid_drops_pair=500),
     "violation", "pair_drops", 0, 1),
    ("coverage alarm while continuity evidence missing", dict(matched=50, logged_pair=50, counter_pair=50.0, L_nva1=50,
                                                              N_nva1=50.0, drops_missing=True), "violation", "coverage_bound", 1, 0),
]


@pytest.mark.parametrize("name,kw,state,reason,w,k", CASES, ids=[c[0] for c in CASES])
def test_decision_table(name, kw, state, reason, w, k):
    s, why, W, K = verdict(**kw)
    assert s == state, (name, s, why)
    assert reason in why
    assert (W, K) == (w, k)


def test_missing_evidence_is_never_healthy():
    for kw in (dict(counter_pair=np.nan, N_nva1=np.nan), dict(drops_missing=True), dict(clock_offset=60.0),
               dict(N_nva1=50.0, L_nva1=0, logged_pair=0, matched=0)):
        assert verdict(**kw)[0] != "healthy"


def test_counter_reset_is_missing_not_negative():
    t = np.array([0.0, 1.0, 2.0, 3.0, 61.0, 62.0])
    v = np.array([100, 101, 102, 5, 9, 10])          # appliance restart between t=2 and t=3
    assert causal.delta_span(t, v, 0.0, 60.5, 200.0)[0] is None
    assert causal.delta_span(t, v, 3.0, 61.5, 200.0)[0] == 4
