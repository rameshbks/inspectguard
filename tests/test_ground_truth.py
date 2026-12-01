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


# ---------------------------------------------------------------- protocol v3 additions
def psh(t, d, src, dst):
    s, sp = src.rsplit(":", 1); r, rp = dst.rsplit(":", 1)
    return (f"{t:.6f} ens3  {d}  IP (tos 0x0, ttl 64, id 1, offset 0, flags [DF], proto TCP (6), length 80)\n"
            f"    {s}.{sp} > {r}.{rp}: Flags [P.], cksum 0x0, seq 1:13, ack 1, win 1, length 12\n")


def inv_line(t, src, dst):
    s, sp = src.rsplit(":", 1); r, rp = dst.rsplit(":", 1)
    return f"{t:.6f} nva2 kernel: IG-INV IN=ens3 OUT=ens3 SRC={s} DST={r} LEN=52 TTL=63 ID=0 PROTO=TCP SPT={sp} DPT={rp} WINDOW=1\n"


def _persistent(logs, port, t0, t1, via_fw_until):
    """A persistent session on port 5432: data segments every second; inspected by nva1 until `via_fw_until`,
    afterwards delivered directly (both directions)."""
    c, s = f"10.0.1.10:{port}", "10.0.3.10:5432"
    conn(t0, port, ["nva1"], ["nva1"], logs, dst=s)
    t = t0 + 1
    while t < t1:
        logs["app"].append(psh(t, "Out", c, s)); logs["db"].append(psh(t + .003, "In", c, s))
        logs["db"].append(psh(t + .1, "Out", s, c)); logs["app"].append(psh(t + .103, "In", s, c))
        if t < via_fw_until:
            for n in ("nva1",):
                logs[n] += [psh(t + .001, "In", c, s), psh(t + .002, "Out", c, s),
                            psh(t + .101, "In", s, c), psh(t + .102, "Out", s, c)]
        t += 1.0


def test_v3_established_session_bypass(tmp_path):
    # four persistent sessions inspected at start, rerouted around both appliances after 100 s, no new connections
    def build(logs):
        for i in range(4):
            _persistent(logs, 40000 + i, 1000.0, 1300.0, via_fw_until=1100.0)
    open(os.path.join(tmp_path, "inv_nva1.log"), "w").write("")          # v3 evidence files present
    r = run(str(tmp_path), build)
    assert r["protocol"] == "v3"
    way = [e for e in r["episodes"] if e["property"] == "waypoint"]
    assert len(way) == 1 and way[0]["n"] == 4 and abs(way[0]["start"] - 1100) < 2
    assert r["waypoint_established_conns"] == 4


def test_v3_persistent_healthy_control(tmp_path):
    def build(logs):
        for i in range(4):
            _persistent(logs, 41000 + i, 1000.0, 1300.0, via_fw_until=2000.0)
    open(os.path.join(tmp_path, "inv_nva1.log"), "w").write("")
    r = run(str(tmp_path), build)
    assert r["episodes"] == [] and r["waypoint_conns"] == 0


def test_v3_continuity_cause(tmp_path):
    # five connections whose SYN-ACK returns via nva2 and is dropped there; three have kernel invalid-state evidence
    def build(logs):
        for i in range(5):
            conn(2000.0 + 10 * i, 42000 + i, ["nva1"], ["nva2"], logs, drop_sa_at="nva2")
    lines = [inv_line(2000.0 + 10 * i + .004, "10.0.3.10:8080", f"10.0.1.10:{42000 + i}") for i in range(3)]
    open(os.path.join(tmp_path, "inv_nva2.log"), "w").write("".join(lines))
    r = run(str(tmp_path), build)
    assert r["continuity_confirmed"] == 3 and r["continuity_unconfirmed"] == 2
    cont = [e for e in r["episodes"] if e["property"] == "continuity"]
    assert len(cont) == 1 and cont[0]["n"] == 3
    assert len(r["unconfirmed_continuity_episodes"]) == 0         # only 2 unconfirmed: below the 3-connection minimum
