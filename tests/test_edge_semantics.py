"""Review of Draft 4b, F05: edge cases of the coverage statistic for the frozen rule v3 and for v3.1.
No undefined arithmetic; completeness is clipped at 1; a valid zero counter is not a missing counter."""
import numpy as np
import pandas as pd
import pytest

from pipeline import causal

BASE = dict(n_new=100, matched=100, counter_pair=100.0, logged_pair=100, invalid_drops_pair=0, drops_missing=False,
            halfopen_bypass_frac=0.0, share_shift=0.0, N_nva1=100.0, L_nva1=100, N_nva2=0.0, L_nva2=0,
            clock_offset=0.3, n_offsets=60)


def df(**kw):
    r = dict(BASE); r.update(kw)
    return pd.DataFrame([r])


def v3(**kw):
    w, c, a, anyal, state, ub, Ct, k = causal.rule_v3(df(**kw))
    return dict(W=w[0], K=c[0], alert=a[0], state=state[0], U=ub[0], k=k[0])


def test_completeness_clipped_at_one():
    r = v3(logged_pair=166, counter_pair=100.0)          # L > N (2,639 such windows in the campaign)
    assert r["k"] == 1.0 and np.isfinite(r["U"])
    assert causal.rule_v31(df(logged_pair=166, counter_pair=100.0))["k"][0] == 1.0


def test_zero_counter_defined_and_not_missing():
    r = v3(counter_pair=0.0, logged_pair=0, matched=100)  # flows all matched, counter saw nothing: U from C alone
    assert r["k"] == 1.0 and np.isfinite(r["U"]) and r["state"] == "healthy"
    r = v3(counter_pair=0.0, logged_pair=0, matched=0)    # flows, no firewall evidence at all: complete bypass
    assert r["W"] == 1 and r["state"] == "violation"


def test_zero_completeness_is_degraded_not_alarm():
    r = v3(logged_pair=0, matched=0)
    assert r["state"] == "degraded" and r["alert"] == 0


def test_missing_counter_is_degraded():
    r = v3(counter_pair=np.nan)
    assert r["state"] == "degraded" and r["alert"] == 0


def test_no_sessions_no_counter_no_drops_is_no_traffic():
    r = v3(n_new=0, matched=0, counter_pair=0.0, logged_pair=0)
    assert r["state"] == "no_traffic" and r["W"] == 0


def test_low_power_is_healthy_with_reason_in_v31():
    r = causal.rule_v31(df(n_new=12, matched=12, counter_pair=12.0, logged_pair=12, N_nva1=12.0, L_nva1=12))
    assert r["state"][0] == "healthy" and "low_power" in r["reason"][0]


def test_logs_with_zero_counter():
    """L_p > 0 with N_p = 0 (contradictory populations) never occurred in the 52 + 16 runs. Frozen v3 treats the
    counter as valid zero (kappa_p = 1, defined verdict); v3.1 marks coverage unknown (review of Draft 5, F02)."""
    assert np.isfinite(causal.rule_v3(df(counter_pair=0.0, logged_pair=10))[5][0])
    r = causal.rule_v31(df(counter_pair=0.0, logged_pair=10, N_nva1=0.0, L_nva1=10))
    assert r["state"][0] == "degraded" and "counter_inconsistent" in r["reason"][0]
    r = causal.rule_v31(df(counter_pair=0.0, logged_pair=0, matched=0, N_nva1=0.0, L_nva1=0))   # valid zero + flows
    assert r["state"][0] == "violation"


@pytest.mark.parametrize("kw", [dict(n_new=0, matched=0), dict(counter_pair=0.0, logged_pair=0),
                                dict(logged_pair=0, matched=0), dict(n_new=1, matched=0, counter_pair=1.0, logged_pair=0),
                                dict(counter_pair=1e6, logged_pair=1)])
def test_no_nan_verdicts(kw):
    for st in (v3(**kw)["state"], causal.rule_v31(df(**kw))["state"][0]):
        assert st in ("healthy", "violation", "degraded", "no_traffic")
