"""Final-v2 review: property states kept in every verdict (R02) and established-session evidence availability (R03)."""
import numpy as np
import pytest
from pipeline import causal
from tests.test_edge_semantics import df


@pytest.mark.parametrize("kw,cov,cont,state,alert", [
    (dict(counter_pair=np.nan, invalid_drops_pair=150), 0, 1, "violation", 1),           # cov unknown, cont violation
    (dict(drops_missing=True, matched=60), 1, 0, "violation", 1),                          # cov violation, cont unknown
    (dict(counter_pair=np.nan, drops_missing=True), 0, 0, "degraded", 0),                  # both unknown
    (dict(), 1, 1, "healthy", 0),                                                          # both healthy
])
def test_property_states_are_reported(kw, cov, cont, state, alert):
    r = causal.rule_v31(df(**kw))
    assert (r["coverage_known"][0], r["continuity_known"][0], r["state"][0], r["alert"][0]) == (cov, cont, state, alert)


def test_established_only_traffic_is_not_no_traffic():
    r = causal.rule_v32(df(n_new=0, matched=0, counter_pair=0.0, logged_pair=0, N_nva1=0.0, L_nva1=0,
                           est_known=6, est_uninspected=0))
    assert r["state"][0] != "no_traffic" and "established_only" in r["reason"][0]


def rec(i, packets=50, start=125.0, end=175.0, ingested=230.0):
    return dict(key=("10.0.1.10", "10.0.3.10", 40000 + i, 5432), start=start, end=end, packets=packets, ingested=ingested)


def test_evidence_availability_counts():
    recs = [rec(i) for i in range(10)]
    assert causal.est_active(recs, 120.0, 180.0, 270.0) == 10                      # all candidates
    assert causal.est_active([], 120.0, 180.0, 270.0) == 0                          # zero active: E not applicable
    assert causal.est_active([rec(0, packets=2), rec(1, ingested=300.0)], 120.0, 180.0, 270.0) == 0
    ts = np.arange(0.0, 300.0, 10.0)
    acct = {"nva1": (ts, {})}                                                       # nothing tracked: all unknown
    assert causal.est_counts(acct, recs, 120.0, 180.0, 270.0) == (0, 0)
