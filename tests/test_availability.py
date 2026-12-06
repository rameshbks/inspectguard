"""F03: firewall events are used only once AVAILABLE at the collector (recorded arrival time), not by kernel time;
delayed, missing-arrival, duplicate, out-of-order and future-dated events are handled explicitly."""
from pipeline import causal


def line(ts, sport, ev="NEW", cid=None):
    cid = cid or sport
    return (f"[{ts:.6f}]\t    [{ev}] ipv4     2 tcp      6 120 SYN_SENT src=10.0.1.10 dst=10.0.3.10 sport={sport} "
            f"dport=5432 [UNREPLIED] src=10.0.3.10 dst=10.0.1.10 sport=5432 dport={sport} id={cid}\n")


def write(tmp_path, events, arrivals):
    fw = tmp_path / "fw_nva1.log"; fw.write_text("".join(line(*e) for e in events))
    if arrivals is not None:
        (tmp_path / "arrival_nva1.txt").write_text("".join(f"{a:.3f} {k:.6f}\n" for k, a in arrivals))
    return causal.fw_sessions(str(fw), "nva1")


def flow(sport, start):
    return dict(key=("10.0.1.10", "10.0.3.10", sport, 5432, "tcp"), start=start)


def test_event_used_only_after_arrival(tmp_path):
    s = write(tmp_path, [(1000.0, 40000)], [(1000.0, 1200.0)])        # arrived 200 s late
    m = causal.Matcher(s)
    assert m.match(flow(40000, 1000.5), now=1150.0) is None          # decision at 1150: not yet available
    assert m.match(flow(40000, 1000.5), now=1250.0) is not None


def test_missing_arrival_uses_conservative_bound(tmp_path):
    s = write(tmp_path, [(1000.0, 40001)], None)
    assert abs(s[0]["avail_new"] - (1000.0 + causal.AVAIL_BOUND)) < 1e-9
    assert causal.Matcher(s).match(flow(40001, 1000.2), now=1000.5) is None


def test_future_dated_event_not_used(tmp_path):
    s = write(tmp_path, [(2000.0, 40002)], [(2000.0, 2000.1)])
    assert causal.Matcher(s).match(flow(40002, 1990.0), now=1995.0) is None


def test_duplicate_event_lines_make_one_session(tmp_path):
    s = write(tmp_path, [(1000.0, 40003), (1000.0, 40003)], [(1000.0, 1000.1)])
    assert len([x for x in s if x["key"][2] == 40003 and not x["pre_existing"]]) == 1


def test_out_of_order_lines_still_match(tmp_path):
    s = write(tmp_path, [(1005.0, 40005), (1000.0, 40004)], [(1005.0, 1005.1), (1000.0, 1000.1)])
    m = causal.Matcher(s)
    assert m.match(flow(40004, 1000.3), now=1100) is not None and m.match(flow(40005, 1005.2), now=1100) is not None


def test_arrival_before_kernel_time_is_clamped(tmp_path):
    s = write(tmp_path, [(1000.0, 40006)], [(1000.0, 999.9995)])       # ms rounding of the arrival stamp
    assert s[0]["avail_new"] >= s[0]["t_new"]
