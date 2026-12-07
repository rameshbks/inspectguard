"""Final review F06: verdicts decided by T must not change when every input stream is cut at T (needs recorded runs)."""
import glob, os
import pytest
from pipeline import prefix_replay

RUN = sorted(glob.glob(os.path.join(os.environ.get("IG_DATA", "runs_oci"), "s8b", "S8_s61_*")))


@pytest.mark.skipif(not RUN or not os.environ.get("INSPECTGUARD_INTENT"), reason="needs runs_oci/s8b and the OCI intent")
def test_prefix_equals_truncated_full():
    for r in prefix_replay.main(RUN[0], "v32", ["900"]):
        assert r["identical"] and r["windows_decided"] > 0
