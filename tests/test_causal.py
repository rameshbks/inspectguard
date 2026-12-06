"""Causality: decisions already issued at time T must not change when telemetry after T is removed.

Uses a recorded OCI run when one is available (set INSPECTGUARD_TEST_RUN), otherwise skips.
"""
import json
import os
import shutil

import pytest
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives

RUN = os.environ.get("INSPECTGUARD_TEST_RUN", f"{DATA}/tierA/S2_s5_1795528746")
pytestmark = pytest.mark.skipif(not os.path.exists(os.path.join(RUN, "flowlogs.json")), reason="no recorded run")


def truncate(src, dst, cut):
    from pipeline.causal import flow_records  # noqa
    from datetime import datetime
    os.makedirs(dst, exist_ok=True)
    for f in ("meta.json", "routes_oci.log"):
        shutil.copy(os.path.join(src, f), dst)
    raw = json.load(open(os.path.join(src, "flowlogs.json")))
    keep = []
    for it in raw["data"]["results"]:
        ing = it["data"]["logContent"]["oracle"].get("ingestedtime")
        if ing and datetime.fromisoformat(ing.replace("Z", "+00:00")).timestamp() <= cut:
            keep.append(it)
    raw["data"]["results"] = keep
    json.dump(raw, open(os.path.join(dst, "flowlogs.json"), "w"))
    for f in ("fw_nva1.log", "fw_nva2.log"):
        with open(os.path.join(src, f), errors="replace") as fi, open(os.path.join(dst, f), "w") as fo:
            for line in fi:
                if line.startswith("[") and float(line[1:line.index("]")]) > cut:
                    continue
                fo.write(line)
    with open(os.path.join(src, "counters.jsonl")) as fi, open(os.path.join(dst, "counters.jsonl"), "w") as fo:
        for line in fi:
            if json.loads(line)["t"] <= cut:
                fo.write(line)


@pytest.mark.parametrize("frac", [0.35, 0.5, 0.7])
def test_no_future_information(tmp_path, frac):
    os.environ.setdefault("INSPECTGUARD_INTENT", "policy/intent_oci_novpn.json")
    from pipeline import causal
    full, meta = causal.build(RUN)
    cut = meta["t_start"] + frac * meta["duration"]
    truncate(RUN, str(tmp_path / "run"), cut)
    part, _ = causal.build(str(tmp_path / "run"))
    cols = ["n_new", "matched", "coverage", "coverage_adj", "fw_halfopen_frac", "share_shift", "invalid_drops"]
    a = full[full.decision_t <= cut].reset_index(drop=True)[cols]
    b = part[part.decision_t <= cut].reset_index(drop=True)[cols]
    assert len(a) > 0
    assert a.equals(b)
    assert (causal.rule(full[full.decision_t <= cut]) == causal.rule(part[part.decision_t <= cut])).all()
