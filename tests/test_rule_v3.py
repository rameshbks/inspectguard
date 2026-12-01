"""Rule v3 on synthetic windows: verdict states, bypass detection, log-loss robustness, masking by an inflated counter."""
import numpy as np
import pandas as pd

from pipeline import causal


def win(n, matched, logged, counter, drops=0, H=0.0, S=0.0, drops_missing=False):
    return dict(n_new=n, matched=matched, logged_pair=logged, counter_pair=counter, invalid_drops_pair=drops,
                halfopen_bypass_frac=H, share_shift=S, drops_missing=drops_missing)


def verdicts(rows):
    df = pd.DataFrame(rows)
    w, c, a, anyal, state, ub, Ct, k = causal.rule_v3(df)
    return list(state), list(w), ub


def test_healthy_and_no_traffic():
    st, w, _ = verdicts([win(90, 90, 90, 90), win(0, 0, 0, 0)])
    assert st == ["healthy", "no_traffic"] and list(w) == [0, 0]


def test_bypass_20pct_detected():
    # 240 sessions, 20% bypass: firewall counts and logs 192, all of them matched
    st, w, _ = verdicts([win(240, 192, 192, 192)])
    assert st == ["violation"] and w[0] == 1


def test_log_loss_50pct_no_false_alarm():
    # no bypass, half of the firewall log lines lost: matched and logged thin together, counter intact -> no alert;
    # kappa = 0.5 is not below the 0.5 cutoff, so the verdict is healthy
    st, w, ub = verdicts([win(90, 45, 45, 90)])
    assert w[0] == 0 and st == ["healthy"]


def test_log_loss_60pct_is_degraded():
    st, w, ub = verdicts([win(90, 36, 36, 90)])
    assert w[0] == 0 and st == ["degraded"]


def test_log_loss_20pct_with_bypass_still_detected():
    # 240 sessions, 25% bypass (180 inspected), 20% of log lines lost: 144 logged and matched, counter 180
    st, w, _ = verdicts([win(240, 144, 144, 180)])
    assert w[0] == 1 and st == ["violation"]


def test_inflated_counter_would_mask_bypass():
    # the reviewer's case: 20% bypass but a counter inflated x1.5 by retransmitted SYNs -> rho capped at 1 -> missed.
    # v3 avoids this by counting each connection once (nva_setup_v3.sh); this test documents why that matters.
    st, w, _ = verdicts([win(240, 192, 192, 288)])
    assert w[0] == 0


def test_missing_counter_is_degraded():
    st, w, _ = verdicts([win(90, 90, 90, np.nan)])
    assert st == ["degraded"] and w[0] == 0


def test_missing_drop_counter_is_degraded():
    st, _, _ = verdicts([win(90, 90, 90, 90, drops_missing=True)])
    assert st == ["degraded"]


def test_continuity_needs_drops():
    st, _, _ = verdicts([win(90, 90, 90, 90, drops=0, H=0.9), win(90, 90, 90, 90, drops=150)])
    assert st == ["healthy", "violation"]
