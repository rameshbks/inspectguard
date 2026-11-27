"""Unit tests for the parser, flow matching, labeling and intent (layer 1 of the testing plan)."""
import json
import os
import subprocess

import pytest

from pipeline import features as F
from pipeline.parse import flows_from_events, parse_line

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NEW = "[100.000000]\t    [NEW] ipv4     2 tcp      6 120 SYN_SENT src=10.20.1.10 dst=10.40.2.15 sport=5000 dport=8080 [UNREPLIED] src=10.40.2.15 dst=10.20.1.10 sport=8080 dport=5000 id=1"
EST = "[100.001000]\t [UPDATE] ipv4     2 tcp      6 432000 ESTABLISHED src=10.20.1.10 dst=10.40.2.15 sport=5000 dport=8080 src=10.40.2.15 dst=10.20.1.10 sport=8080 dport=5000 [ASSURED] id=1"
DES = "[101.500000]\t[DESTROY] ipv4     2 tcp      6 100 TIME_WAIT src=10.20.1.10 dst=10.40.2.15 sport=5000 dport=8080 packets=6 bytes=347 src=10.40.2.15 dst=10.20.1.10 sport=8080 dport=5000 packets=6 bytes=2483 [ASSURED] id=1"
HALF = "[105.000000]\t    [NEW] ipv4     2 tcp      6 120 SYN_SENT src=10.20.1.10 dst=10.50.1.20 sport=6000 dport=5432 [UNREPLIED] src=10.50.1.20 dst=10.20.1.10 sport=5432 dport=6000 id=2"


def test_parse_new_line():
    e = parse_line(NEW)
    assert e["ev"] == "NEW" and e["state"] == "SYN_SENT" and e["unreplied"]
    assert e["key"] == ("10.20.1.10", "10.40.2.15", 5000, 8080, "tcp")


def test_parse_destroy_reads_both_directions_bytes():
    e = parse_line(DES)
    assert (e["bytes_orig"], e["bytes_reply"]) == (347, 2483)


def test_parse_ignores_garbage():
    assert parse_line("not a conntrack line") is None


def test_fold_full_session():
    (f,) = flows_from_events([NEW, EST, DES])
    assert f.assured and f.replied and f.t_new == 100.0 and f.t_last == 101.5 and f.bytes_reply == 2483


def test_fold_half_open_session():
    (f,) = flows_from_events([HALF])
    assert not f.assured and not f.replied


def test_match_within_tolerance_only():
    (spoke,) = flows_from_events([NEW])
    near = flows_from_events([NEW.replace("[100.000000]", f"[{100 + F.MATCH_TOL - 0.1:.6f}]")])
    far = flows_from_events([NEW.replace("[100.000000]", f"[{100 + F.MATCH_TOL + 1:.6f}]")])
    assert F.find_match(F.match_index({"nva1": near}), spoke) is not None
    assert F.find_match(F.match_index({"nva1": far}), spoke) is None


def test_zone_pair_mapping():
    assert F.pair_of(("10.20.1.10", "10.40.2.15", 1, 2, "tcp")) == "app>db"
    assert F.pair_of(("10.20.1.10", "10.50.1.20", 1, 2, "tcp")) == "app>db2"
    assert F.pair_of(("10.10.1.2", "10.10.1.1", 1, 179, "tcp")) is None


@pytest.mark.parametrize("w0,expected", [(0, 0), (10, 1), (20, 1), (25, 1), (26, 1), (27, 0), (40, 0)])
def test_label_half_window_rule(w0, expected):
    meta = {"violations": [{"pair": "app>db", "start": 15.0, "end": 31.0}]}
    assert F.label(meta, "app>db", w0, w0 + 10) == expected


def test_opa_and_intent_agree():
    """The pipeline's must-inspect set must come from OPA and match the intent file."""
    got = F.must_inspect_pairs()
    want = {F.PAIR_NAME[(r["src"], r["dst"])] for r in F.INTENT["must_inspect"] if (r["src"], r["dst"]) in F.PAIR_NAME}
    assert got == want


def test_rego_unit_tests_pass():
    r = subprocess.run(["opa", "test", f"{ROOT}/policy/intent.rego", f"{ROOT}/policy/intent_test.rego"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_feature_hand_calculation(tmp_path):
    """Window with 3 spoke flows, 2 seen by the firewall (1 half-open): coverage 2/3, half-open 1/2."""
    def ev(t, sport, dst="10.40.2.15", fid=None, assured=True):
        n = f"[{t:.6f}]\t    [NEW] ipv4     2 tcp      6 120 SYN_SENT src=10.20.1.10 dst={dst} sport={sport} dport=8080 [UNREPLIED] src={dst} dst=10.20.1.10 sport=8080 dport={sport} id={fid}"
        u = f"[{t + 0.001:.6f}]\t [UPDATE] ipv4     2 tcp      6 432000 ESTABLISHED src=10.20.1.10 dst={dst} sport={sport} dport=8080 src={dst} dst=10.20.1.10 sport=8080 dport={sport} [ASSURED] id={fid}"
        return [n, u] if assured else [n]
    spoke = ev(1001, 1, fid=1) + ev(1002, 2, fid=2) + ev(1003, 3, fid=3)
    nva1 = ev(1001.2, 1, fid=11) + ev(1002.2, 2, fid=12, assured=False)
    (tmp_path / "flow_spoke.log").write_text("\n".join(spoke) + "\n")
    (tmp_path / "fw_nva1.log").write_text("\n".join(nva1) + "\n")
    (tmp_path / "fw_nva2.log").write_text("")
    (tmp_path / "counters.jsonl").write_text(json.dumps({"t": 1000, "nva1": {}, "nva2": {}}) + "\n")
    meta = dict(run_id="t", scenario="S1", seed=0, kind="x", t_start=1000.0, duration=10.0, violations=[])
    (tmp_path / "meta.json").write_text(json.dumps(meta))
    df = F.build(str(tmp_path), window=10.0)
    row = df[df.pair == "app>db"].iloc[0]
    assert row.n_new == 3 and row.unmatched == 1
    assert row.coverage == pytest.approx(2 / 3) and row.fw_halfopen_frac == pytest.approx(0.5)
