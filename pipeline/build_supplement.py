"""Assemble the supplement (PDF) from the result files in results_v3/ and the figures.

usage: python3 -m pipeline.build_supplement <out_dir>   (needs pandoc and pdflatex)
"""
import os, re, shutil, subprocess, sys

R = "results_v3"
SECTIONS = [
    ("Per-connection packet timelines (F11)", None, "fig_timeline.pdf",
     "Three connections from the ground-truth captures: a healthy one, a W-NEW bypass (S1) and a continuity failure "
     "(N1). Hollow circle: packet received by the capture point; filled square: packet sent; x: kernel invalid-state "
     "drop (IG-INV). The on-premises clock is mapped onto the app clock (SYN send time), so the server's SYN "
     "appears at the app's send time."),
    ("Episode detection, attribution, run level and exposure (rule v3, 52 runs)", f"{R}/ledger_52runs_report.md", None, None),
    ("Run-level recall, bootstrap intervals and deadline recall", f"{R}/f08_f19_runlevel_latency.md", None, None),
    ("Effect of each post-freeze change", f"{R}/f01_versions.md", None, None),
    ("Episode-definition sensitivity", f"{R}/f18_episode_sensitivity.md", None, None),
    ("Threshold sweep", f"{R}/f14_threshold_sweep.md", None, None),
    ("Ablation", f"{R}/ablation_v3.md", None, None),
    ("Route-check baseline", f"{R}/route_baseline.md", None, None),
    ("Monte Carlo calibration of the coverage statistic", f"{R}/calib/README.md", "power_heatmap.pdf",
     "Per-window alert probability of U by session count and bypass share."),
    ("Unmatched-population sweep and worst case", f"{R}/calib/F06_F07.md", None, None),
    ("Causal stress replay (30 seeds, mean and 5th-95th percentiles)", f"{R}/stress4.md", None, None),
    ("Continuity-rule variants under degradation (F10)", f"{R}/f10_continuity_variants.md", None, None),
    ("Counter validity", f"{R}/f05_incarnations.md", None, None),
    ("Counter edge cases", f"{R}/f07_counter_edges.md", None, None),
    ("Telemetry arrival and flow-log lateness", f"{R}/f05_arrival.md", None, None),
    ("Continuity evidence", f"{R}/f04_continuity_evidence.md", None, None),
    ("Synchronized failover (N1) timeline", f"{R}/f16_n1_timeline.md", "fig_failover.pdf",
     "Diagnostic failover: invalid-state drops per appliance and kernel / external-cache entries."),
    ("Established-session bypass, confirmation campaign S8b (PROTOCOL_S8b, primary scoring)", f"{R}/s8b_extent.md", None, None),
    ("Established-session bypass, confirmation campaign S8b: frozen first-segment scoring", f"{R}/s8b.md", None, None),
    ("Established-session bypass, exploratory campaign S8: episode-extent scoring (deviation D1)", f"{R}/s8_extent.md", None, None),
    ("Established-session bypass, exploratory campaign S8: frozen scoring", f"{R}/s8.md", None, None),
    ("Established-session evidence: regression matrix (F02)", f"{R}/f02_e_matrix.md", None, None),
    ("Causal-availability sensitivity (F04)", f"{R}/f04_availability_sensitivity.md", None, None),
    ("Clean-environment reproduction (F14)", f"{R}/f14_reproduction.md", None, None),
    ("Counter population and 5-tuple reuse sensitivity", f"{R}/f03_reuse_sensitivity.md", None, None),
    ("Drop-only disruption tests on the primary campaign", f"{R}/f10_drop_only_primary.md", None, None),
    ("Causal availability of accounting (v3.2)", f"{R}/f05_e_delay.md", None, None),
    ("Overhead of per-connection accounting (F14)", f"{R}/f14_acct_overhead.md", None, None),
    ("Run inventory", f"{R}/f16_run_inventory.md", None, None),
    ("Combined counter undercount and log loss (final review F09)", f"{R}/f09_undercount_plus_loss.md", None, None),
    ("Prefix-replay causality check (final review F06)", f"{R}/f06_prefix_replay.md", None, None),
    ("Closure of the Draft-5 technical review", f"{R}/review_draft5_closure.md", None, None),
    ("Availability of established-session evidence (final-v2 review R03)", f"{R}/r03_e_availability.md", None, None),
    ("Closure of the final technical review", f"{R}/review_final_closure.md", None, None),
    ("Instrumentation overhead", f"{R}/f21_overhead.md", None, None),
]


def body(path):
    t = open(path).read()
    t = re.sub(r"^# .*\n", "", t, count=1)                       # drop the file's own title
    t = re.sub(r"^(#+) ", lambda m: "#" * (len(m.group(1)) + 1) + " ", t, flags=re.M)
    if path.endswith("_extent.md"):
        t = t.split("## Per episode")[0].split("### Per episode")[0]
    if path.endswith("s8b_extent.md"):
        t = t.split("## Per episode")[0].split("### Per episode")[0]
    return t.strip()


def main(out):
    os.makedirs(out, exist_ok=True)
    md = ["---", "title: 'InspectGuard: Supplementary Material'",
          "subtitle: 'ICAIC 2027 submission. Code and data: https://github.com/rameshbks/inspectguard, "
          "https://doi.org/10.5281/zenodo.24903122'",
          "author: 'Ramesh Subramani, Abdul Khadir Mahamed, Sai Pavan Kumar Mandapaka (New York University)'",
          "geometry: margin=1.8cm", "fontsize: 9pt", "toc: true", "header-includes: |",
          "  \\usepackage{longtable}\\usepackage{booktabs}\\setlength{\\tabcolsep}{3pt}", "---", "",
          "Every table below is generated by the scripts in `pipeline/` and is stored verbatim in `results_v3/`. "
          "Episode-level ledgers, the audit sheet and per-run data are in the repository and the Zenodo record.", ""]
    for i, (title, src, fig, cap) in enumerate(SECTIONS, 1):
        md += [f"# {title}", ""]
        if fig:
            for d in (R, f"{R}/calib", "paper_v4", out, "/home/claude/supp"):
                if os.path.exists(os.path.join(d, fig)):
                    shutil.copy(os.path.join(d, fig), os.path.join(out, fig)); break
            md += [f"![{cap}]({fig}){{width=95%}}", ""]
        if src:
            md += [body(src), ""]
    open(os.path.join(out, "supplement.md"), "w").write("\n".join(md))
    subprocess.run(["pandoc", "supplement.md", "-o", "supplement.pdf", "--pdf-engine=pdflatex"], cwd=out, check=True)
    print("wrote", os.path.join(out, "supplement.pdf"))


if __name__ == "__main__":
    main(sys.argv[1])
