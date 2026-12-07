"""Review of Draft 5: drop-only disruption variants at zero / missing / reset counters (F01), simultaneous
properties and policy failure (F06)."""
import os, subprocess, sys
import numpy as np
import pandas as pd
import pytest
from pipeline import causal
from pipeline.s8_extent import variants
from tests.test_edge_semantics import df


def win(D, N, known=1, alert=0, fC=0):
    return pd.DataFrame([dict(invalid_drops_pair=D, counter_pair=N, continuity_known=known, alert=alert, fC=fC, fW=0)])


@pytest.mark.parametrize("D,N,known,d20,rate", [
    (25, 100.0, 1, 1, 1),       # positive counter: 25 drops / 100 new connections = 0.25 > 0.05
    (25, 1000.0, 1, 1, 0),      # 0.025 per new connection: only D > 20 fires
    (8, 0.0, 1, 0, 1),          # N = 0 (established-only hold): N clipped at 1, rate test reduces to D > 5
    (4, 0.0, 1, 0, 0),          # N = 0, few drops: neither
    (np.nan, 50.0, 1, 0, 0),    # drop counter missing: no alert (continuity evidence unknown upstream)
    (25, np.nan, 1, 1, 1),      # new-connection counter missing: drops alone still count (N clipped at 1)
    (500, 100.0, 0, 0, 0),      # continuity evidence not known (e.g. drop counter reset): never alert
])
def test_drop_only_variants(D, N, known, d20, rate):
    v = variants(win(D, N, known))
    assert v["v31+D>20"].alert[0] == d20 and v["v31+rate>0.05"].alert[0] == rate


def test_both_properties_reported_together():
    r = causal.rule_v31(df(matched=60, logged_pair=60, counter_pair=60.0, L_nva1=60, N_nva1=60.0, invalid_drops_pair=150))
    assert r["state"][0] == "violation" and r["way"][0] == 1 and r["cont"][0] == 1 and r["reason"][0] == "coverage_bound;pair_drops"


def test_missing_policy_aborts_instead_of_omitting_pairs(tmp_path):
    env = dict(os.environ, INSPECTGUARD_INTENT=str(tmp_path / "missing.json"))
    p = subprocess.run([sys.executable, "-c", "import pipeline.features"], env=env, capture_output=True,
                       cwd=os.path.dirname(os.path.dirname(__file__)))
    assert p.returncode != 0
