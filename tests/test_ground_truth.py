"""Ground truth from synthetic tcpdump captures: healthy, bypass, asymmetric return, state loss, synced failover."""
import json
import os

from pipeline import ground_truth as G


def pkt(t, d, ttl, src, dst, flags):
    s, sp = src.rsplit(":", 1); r, rp = dst.rsplit(":", 1)
    return (f"{t:.6f} ens3  {d}  IP (tos 0x0, ttl {ttl}, id 1, offset 0, flags [DF], proto TCP (6), length 60)\n"
            f"    {s}.{sp} > {r}.{rp}: Flags [{flags}], cksum 0x0, seq 1, win 1, length 0\n")


def write(tmp, logs):
    for n, lines in logs.items():
        open(os.path.join(tmp, f"gt_{n}.log"), "w").write("".join(lines))


def conn(t, port, path_syn, path_sa, logs, dst="10.0.3.10:8080", deliver=True, drop_sa_at=None):
    c = f"10.0.1.10:{port}"
    logs["app"].append(pkt(t, "Out", 64, c, dst, "S"))
    for n in path_syn:
        logs[n] += [pkt(t + .001, "In", 64, c, dst, "S"), pkt(t + .002, "Out", 63, c, dst, "S")]
    if deliver:
        logs["db"].append(pkt(t + .003, "In", 63 if path_syn else 64, c, dst, "S"))
    for n in path_sa:
        logs[n].append(pkt(t + .004, "In", 64, dst, c, "S."))
        if n != drop_sa_at:
            logs[n].append(pkt(t + .005, "Out", 63, dst, c, "S."))
    if path_sa and drop_sa_at in path_sa:
        return
    logs["app"].append(pkt(t + .006, "In", 63 if path_sa else 64, dst, c, "S."))


def run(tmp, build):
    logs = {n: [] for n in ("nva1", "nva2", "app", "db", "onprem")}
    build(logs)
    write(tmp, logs)
    return G.main(tmp)


def test_healthy_has_no_episode(tmp_path):
    r = run(str(tmp_path), lambda L: [conn(100 + i, 40000 + i, ["nva1"], ["nva1"], L) for i in range(20)])
    assert r["episodes"] == [] and r["waypoint_conns"] == 0 and r["continuity_conns"] == 0


def test_bypass_is_waypoint_episode(tmp_path):
    def b(L):
        for i in range(10):
            conn(100 + i, 40000 + i, ["nva1"], ["nva1"], L)
        for i in range(10):
            conn(200 + i, 41000 + i, [], [], L)
    r = run(str(tmp_path), b)
    assert [(e["property"], e["n"], e["start"]) for e in r["episodes"]] == [("waypoint", 10, 200.0)]
    assert r["ttl_agreement"] == 1.0


def test_asymmetric_return_is_continuity(tmp_path):
    r = run(str(tmp_path), lambda L: [conn(300 + i, 42000 + i, ["nva1"], ["nva2"], L, drop_sa_at="nva2") for i in range(5)])
    assert [e["property"] for e in r["episodes"]] == ["continuity"]


def test_synced_failover_is_not_a_violation(tmp_path):
    def b(L):
        for i in range(5):   # session starts on nva1, mid-session segments later forwarded by nva2
            conn(400 + i, 43000 + i, ["nva1"], ["nva1"], L, dst="10.0.3.10:5432")
            c = f"10.0.1.10:{43000 + i}"
            L["nva2"] += [pkt(450 + i, "In", 64, c, "10.0.3.10:5432", "P."), pkt(450.001 + i, "Out", 63, c, "10.0.3.10:5432", "P.")]
    assert run(str(tmp_path), b)["episodes"] == []


def test_state_loss_is_continuity(tmp_path):
    def b(L):
        for i in range(5):   # mid-session segments arrive at nva2 and are dropped
            conn(500 + i, 44000 + i, ["nva1"], ["nva1"], L, dst="10.0.3.10:5432")
            L["nva2"].append(pkt(560 + i, "In", 64, f"10.0.1.10:{44000 + i}", "10.0.3.10:5432", "P."))
    r = run(str(tmp_path), b)
    assert [(e["property"], e["start"]) for e in r["episodes"]] == [("continuity", 560.0)]
