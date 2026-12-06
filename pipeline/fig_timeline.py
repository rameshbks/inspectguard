"""F11: per-connection packet timelines from the ground-truth captures (supplement figure).

Three connections: a healthy one, a W-NEW bypass (S1) and a continuity failure (N1, SYN-ACK at the appliance that
never saw the SYN, dropped as invalid). Lanes = capture points; marker = packet received (In) / sent (Out);
red x = kernel invalid-state drop (IG-INV).

usage: python3 -m pipeline.fig_timeline <S1 run> <N1 run> <out.pdf>
"""
import os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from pipeline import ground_truth as gt

LANES = ["app", "nva1", "nva2", "dst"]


def trace(run, key, t_conn, span):
    c, cp, s, sp = key.split("|"); cp, sp = int(cp), int(sp)
    cmap, _ = gt.clock_maps(run)
    dst = "db" if s.startswith(gt.DB_NET) else "onprem"
    ev = []
    for name in ("app", "nva1", "nva2", dst):
        fix = cmap.get(name)
        for t, d, ttl, a, ap_, b, bp, fl in gt.packets(os.path.join(run, f"gt_{name}.log")):
            if {(a, ap_), (b, bp)} == {(c, cp), (s, sp)}:
                t = fix(t) if fix else t
                kind = "SYN" if ("S" in fl and "." not in fl) else ("SYN-ACK" if "S" in fl else
                                                                    ("RST" if "R" in fl else ("FIN" if "F" in fl else "data/ACK")))
                ev.append(dict(lane="dst" if name == dst else name, t=t, dir=d, kind=kind, fwd=(a == c)))
    inv = gt.inv_evidence(run) or {}
    for n, d in inv.items():
        for t in d.get((c, cp, s, sp), []):
            ev.append(dict(lane=n, t=t, dir="drop", kind="IG-INV", fwd=False))
    E = pd.DataFrame(ev)
    E = E[(E.t >= t_conn - 1) & (E.t <= t_conn + span)]       # this connection attempt only (ports are reused)
    t0 = E[E.kind == "SYN"].t.min()
    E["rel"] = E.t - t0
    return E, dst


def panel(ax, E, dst, title, xmax):
    E = E[(E.rel >= -0.03 * xmax) & (E.rel <= xmax)]
    col = {"SYN": "#1f5fa8", "SYN-ACK": "#2e8b57", "data/ACK": "#7a7a7a", "FIN": "#8a5fb0", "RST": "#c07000",
           "IG-INV": "#c0262d"}
    for kind, g in E.groupby("kind"):
        for d, mk in (("In", "o"), ("Out", "s"), ("drop", "x")):
            h = g[g.dir == d]
            if len(h):
                ax.scatter(h.rel, h.lane.map({l: i for i, l in enumerate(LANES)}), s={"In": 60, "Out": 14, "drop": 46}[d],
                           marker=mk, facecolors=col[kind] if d != "In" else "none", edgecolors=col[kind],
                           color=col[kind], linewidths=1.2, label=f"{kind}" if d != "Out" else None, zorder=3)
    ax.set_yticks(range(len(LANES))); ax.set_yticklabels(["app", "nva1", "nva2", dst])
    ax.set_xlim(-0.03 * xmax, xmax); ax.set_ylim(-0.6, len(LANES) - 0.4); ax.invert_yaxis()
    ax.grid(axis="x", lw=0.3, color="#dddddd"); ax.set_title(title, fontsize=8, loc="left")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def main(s1, n1, out):
    S = pd.read_csv(os.path.join(s1, "gt_connections.csv"))
    N = pd.read_csv(os.path.join(n1, "gt_connections.csv"))
    healthy = S[(~S.waypoint) & (S.fw.fillna("") != "") & (~S.continuity) & S.key.str.endswith("|8080")
                & S.pair.eq("app>onprem")].iloc[0]
    bypass = S[S.w_new].iloc[0]
    cont = N[(N.cont_kind == "synack_without_syn") & (N.cause == "confirmed")].iloc[0]
    fig, axes = plt.subplots(3, 1, figsize=(7.0, 5.2))
    for ax, (run, c, title, xmax) in zip(axes, [
            (s1, healthy, "(a) healthy (app>onprem): SYN and SYN-ACK received (o) and forwarded (\u25a0) by nva1", 0.15),
            (s1, bypass, "(b) S1 coverage bypass (W-NEW): the SYN reaches the server without any appliance", 0.15),
            (n1, cont, "(c) N1 failover (continuity): SYN via nva2, SYN-ACK returns via nva1, which has no state and drops it (x)", 4.5)]):
        E, dst = trace(run, c.key, c.t, xmax)
        panel(ax, E, dst, title, xmax)
    axes[-1].set_xlabel("seconds after the connection's first SYN (app clock)")
    h, l = [], []
    for ax in axes:
        for hh, ll in zip(*ax.get_legend_handles_labels()):
            if ll not in l:
                h.append(hh); l.append(ll)
    fig.legend(h, l, loc="lower center", ncol=6, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(out); print("wrote", out, healthy.key, bypass.key, cont.key)


if __name__ == "__main__":
    main(*sys.argv[1:4])
