"""Causality of rule v3 on a recorded v3 campaign run (P0-05): every verdict already issued at time T, including the
per-pair completeness inputs, must be identical when all telemetry that became available after T is removed."""
import glob
import os

import pandas as pd
import pytest

from tests.test_causal import truncate
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives

RUNS = sorted(glob.glob(f"{DATA}/v3b*/S2_s31_*[0-9]")) + sorted(glob.glob(f"{DATA}/v3b*/N1_s31_*[0-9]")) + sorted(glob.glob(f"{DATA}/v3b*/N4_s32_*[0-9]"))
pytestmark = pytest.mark.skipif(not RUNS, reason="v3 campaign data not present")


@pytest.mark.parametrize("frac", [0.4, 0.55, 0.7])
@pytest.mark.parametrize("run", RUNS)
def test_v3_no_future_information(tmp_path, frac, run, monkeypatch):
    monkeypatch.setenv("INSPECTGUARD_INTENT", "policy/intent_oci.json")
    from pipeline import causal
    full, meta = causal.build(run)
    cut = meta["t_start"] + frac * meta["duration"]
    truncate(run, str(tmp_path / "run"), cut)
    for n in ("nva1", "nva2"):                      # v3 also reads the deny logs ("<epoch> host kernel: ...")
        src = os.path.join(run, f"deny_{n}.log")
        if os.path.exists(src):
            with open(src, errors="replace") as fi, open(str(tmp_path / "run" / f"deny_{n}.log"), "w") as fo:
                for line in fi:
                    try:
                        if float(line.split(None, 1)[0].strip("[]")) > cut:
                            continue
                    except (ValueError, IndexError):
                        pass
                    fo.write(line)
    part, _ = causal.build(str(tmp_path / "run"))
    cols = ["n_new", "matched", "coverage", "logged_pair", "counter_pair", "invalid_drops_pair",
            "halfopen_bypass_frac", "share_shift"]
    a = full[full.decision_t <= cut].reset_index(drop=True)
    b = part[part.decision_t <= cut].reset_index(drop=True)
    assert len(a) > 0
    pd.testing.assert_frame_equal(a[cols], b[cols], check_dtype=False)
    ra, rb = causal.rule_v3(a), causal.rule_v3(b)
    assert (ra[2] == rb[2]).all() and (ra[4] == rb[4]).all()     # actionable alerts and verdict states
