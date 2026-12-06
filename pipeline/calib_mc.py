"""F01/F02: Monte Carlo calibration of the InspectGuard coverage statistic (rule v3, Eq. 1).

Joint observation model for one pair and one window (all counts refer to the same counter interval):
  n    flow-log sessions of the pair (the population being verified; taken as observed and fixed)
  T    ~ Binomial(n, c)          sessions that actually reached an appliance (true coverage c = 1 - bypass)
  E    ~ Poisson(e * n)          other counter events not in the matched population (denies of sessions the flow
                                 log does not show, retries after set expiry, interval-edge sessions)
  N    = T + E                   per-pair unique counter
  loss of logged events, overall expected completeness kappa:
     random      each event logged independently with prob kappa
     burst       a contiguous block of round((1-kappa) N) time-ordered events is lost (hypergeometric split)
     sel_match   all loss falls on the matched population T (kappa_T < kappa, kappa_E = 1)
     sel_other   all loss falls on the other events E (kappa_T = 1, kappa_E < kappa)    <- population mismatch
  L_T, L_E       logged events of each population; m = L_T (matched sessions; flow log complete);  L = L_T + L_E
Observed: n, m, L, N.  C = m/n, kappa_hat = L/N, C~ = C / kappa_hat.

Statistics compared (all one-sided, z = 2.326):
  v3        U = Wilson(C, n)/kappa_hat + z C~ sqrt((1 - kappa_hat)/(kappa_hat N))         (paper Eq. 1)
  wilson    Wilson(C, n) with no completeness correction                                 (baseline)
  v3cp      as v3 with a one-sided Clopper-Pearson bound in place of Wilson
  boot      joint parametric bootstrap under the model above with random loss (B = 200): 99th percentile of C~*
Decision: alert iff U < 0.95 and not degraded (N == 0 or kappa_hat < 0.5).
Metrics per cell: P(U >= c) (bound coverage), P(alert), bias of C~, abstention.
"""
import argparse
import itertools
import os

import numpy as np
import pandas as pd

Z = 2.326
THR = 0.95


def wilson_upper(p, n, z=Z):
    n = np.maximum(n, 1)
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(np.clip(p * (1 - p) / n + z * z / (4 * n * n), 0, None)) / d
    return np.minimum(1.0, c + h)


def cp_upper(x, n, z=Z):
    """One-sided Clopper-Pearson upper bound at level Phi(z) (99% for z = 2.326)."""
    from scipy.stats import beta, norm
    a = 1 - norm.cdf(z)
    x = np.asarray(x); n = np.asarray(n)
    return np.where(x >= n, 1.0, beta.ppf(1 - a, x + 1, np.maximum(n - x, 1)))


def simulate(n, c, kappa, loss, e, trials, rng):
    T = rng.binomial(n, c, trials)
    E = rng.poisson(e * n, trials)
    N = T + E
    if loss == "random":
        LT = rng.binomial(T, kappa); LE = rng.binomial(E, kappa)
    elif loss == "burst":
        k = np.rint((1 - kappa) * N).astype(int)
        lostT = rng.hypergeometric(np.maximum(T, 0), np.maximum(E, 0), np.minimum(k, N)) if True else 0
        LT = T - lostT; LE = E - (k - lostT)
    elif loss == "sel_match":
        kT = np.clip(1 - (1 - kappa) * N / np.maximum(T, 1), 0, 1)
        LT = rng.binomial(T, kT); LE = E
    elif loss == "sel_other":
        kE = np.clip(1 - (1 - kappa) * N / np.maximum(E, 1), 0, 1)
        LT = T; LE = rng.binomial(E, kE)
    else:
        raise ValueError(loss)
    return T, E, N, LT, LT + LE


def statistics(n, m, L, N, rng, boot=200):
    C = m / n
    kh = np.where(N > 0, np.minimum(1.0, L / np.maximum(N, 1)), np.nan)
    kh_s = np.where(np.isnan(kh) | (kh <= 0), 1e-9, kh)
    Ct = C / kh_s
    v3 = wilson_upper(C, n) / kh_s + Z * Ct * np.sqrt(np.clip(1 - kh_s, 0, None) / (kh_s * np.maximum(N, 1)))
    wil = wilson_upper(C, n)
    v3cp = cp_upper(m, n) / kh_s + Z * Ct * np.sqrt(np.clip(1 - kh_s, 0, None) / (kh_s * np.maximum(N, 1)))
    # joint parametric bootstrap (random-loss model, E estimated as N - T_hat)
    ch = np.clip(Ct, 0, 1)
    Th = np.rint(ch * n).astype(int)
    Eh = np.maximum(N - Th, 0)
    kb = np.clip(np.nan_to_num(kh, nan=1.0), 0, 1)
    t = len(n) if np.ndim(n) else len(m)
    Tb = rng.binomial(np.broadcast_to(n, (boot, t)), ch)
    Eb = rng.poisson(np.broadcast_to(Eh, (boot, t)))
    Nb = Tb + Eb
    LTb = rng.binomial(Tb, kb); LEb = rng.binomial(Eb, kb)
    Ctb = (LTb / n) / np.maximum((LTb + LEb) / np.maximum(Nb, 1), 1e-9)
    bt = np.quantile(Ctb, 0.99, axis=0)
    degraded = (N == 0) | (np.nan_to_num(kh, nan=0) < 0.5)
    return dict(v3=v3, v3cp=v3cp, wilson=wil, boot=bt), Ct, degraded


def run(trials, seed, e_main=0.1):
    rng = np.random.default_rng(seed)
    NS = [10, 30, 90, 180, 300, 1000]
    BYP = [0.0, 0.01, 0.05, 0.10, 0.25, 0.50]
    KAP = [0.5, 0.7, 0.8, 0.9, 0.95, 1.0]
    LOSS = ["random", "burst", "sel_match", "sel_other"]
    rows = []
    for n, b, k, loss in itertools.product(NS, BYP, KAP, LOSS):
        c = 1 - b
        T, E, N, LT, L = simulate(n, c, k, loss, e_main, trials, rng)
        nn = np.full(trials, n)
        stats, Ct, deg = statistics(nn, LT, L, N, rng)
        row = dict(n=n, bypass=b, kappa=k, loss=loss, trials=trials,
                   abstain=deg.mean(), bias=np.nanmean(Ct - c), rmse=np.sqrt(np.nanmean((Ct - c) ** 2)))
        for s, U in stats.items():
            row[f"{s}_cover"] = (U >= c - 1e-9).mean()                # upper bound holds (float tolerance)
            row[f"{s}_alert"] = ((U < THR) & ~deg).mean()             # actionable alert
        rows.append(row)
    return pd.DataFrame(rows)


def mismatch_panel(trials, seed):
    """F02: estimation error vs size of the unmatched population and where the loss falls."""
    rng = np.random.default_rng(seed + 1)
    rows = []
    for e, loss, k, b in itertools.product([0.0, 0.1, 0.3], ["random", "sel_match", "sel_other"],
                                           [0.7, 0.9, 1.0], [0.0, 0.10, 0.20]):
        n = 180
        T, E, N, LT, L = simulate(n, 1 - b, k, loss, e, trials, rng)
        stats, Ct, deg = statistics(np.full(trials, n), LT, L, N, rng)
        rows.append(dict(e=e, loss=loss, kappa=k, bypass=b, bias=np.nanmean(Ct - (1 - b)),
                         v3_cover=(stats["v3"] >= 1 - b - 1e-9).mean(), v3_alert=((stats["v3"] < THR) & ~deg).mean(),
                         abstain=deg.mean()))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=20261205)
    ap.add_argument("--out", default="results_v3/calib")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    df = run(a.trials, a.seed); df.to_csv(f"{a.out}/calib_grid.csv", index=False)
    mp = mismatch_panel(a.trials, a.seed); mp.to_csv(f"{a.out}/mismatch_panel.csv", index=False)
    print("cells", len(df), "trials", int(df.trials.sum()))
