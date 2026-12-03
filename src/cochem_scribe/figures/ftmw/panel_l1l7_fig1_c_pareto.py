#!/usr/bin/env python3
"""Layer 2: Panel (c) True Non-Dominated Pareto Front separating flagged tiers."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt

from .pubstyle_l1_l7 import PALETTE, apply_pubstyle, style_axes


def draw_panel(ax: plt.Axes, datasource: dict[str, Any]) -> None:
    """Render Panel (c) True Non-Dominated Pareto Front onto an Axes."""
    style_axes(ax, grid_axis="both")

    common: list[dict[str, Any]] = datasource["pareto_common_fm_co2"]
    full5: list[dict[str, Any]] = datasource["pareto_full5"]

    ax.set_xscale("log")
    ax.set_xlim(0.65, 360.0)
    ax.set_ylim(20.0, 365.0)

    # Shaded queued L6-L7 target zone
    ax.axvspan(115.0, 320.0, color="#EEF2FF", alpha=0.65, zorder=0)
    ax.text(
        200.0,
        345.0,
        "L6–L7 QUEUED\nDLPNO-CCSD(T1)\n(Target Zone)",
        ha="center",
        va="top",
        fontsize=7.2,
        fontweight="bold",
        color="#3B5BDB",
        zorder=2,
    )

    # Full 5-Complex Suite (L1 -> L3 Pareto optimal; L2 dominated by CBU blow-up)
    f5_opt = [p for p in full5 if p["pareto_status"] == "PARETO_OPTIMAL"]
    f5_opt.sort(key=lambda d: d["relative_cost"])
    ax.plot(
        [p["relative_cost"] for p in f5_opt],
        [p["rmsd_MHz"] for p in f5_opt],
        linestyle="--",
        linewidth=1.5,
        color="#495057",
        zorder=3,
        label="Pareto Front (All 5 Complexes, 871 lines)",
    )
    for p in full5:
        if p["rmsd_MHz"] is None:
            continue
        is_opt = p["pareto_status"] == "PARETO_OPTIMAL"
        ax.scatter(
            p["relative_cost"],
            p["rmsd_MHz"],
            s=58 if is_opt else 48,
            marker="D" if is_opt else "^",
            facecolor=PALETTE[p["tier"]] if is_opt else "#FFFFFF",
            edgecolor="#212529" if is_opt else "#D9480F",
            linewidth=1.2,
            zorder=5,
        )
    f5_l2 = next(p for p in full5 if p["tier"] == "L2")
    f5_l3 = next(p for p in full5 if p["tier"] == "L3")
    ax.annotate(
        f"All-5 L2: {f5_l2['rmsd_MHz']:.0f} MHz\n(dominated by CBU)",
        xy=(f5_l2["relative_cost"], f5_l2["rmsd_MHz"]),
        xytext=(12.5, 318.0),
        fontsize=6.8,
        color="#D9480F",
        fontweight="bold",
        va="center",
        arrowprops=dict(arrowstyle="->", color="#D9480F", lw=0.85),
        zorder=6,
    )
    ax.annotate(
        f"All-5 L3: {f5_l3['rmsd_MHz']:.1f} MHz",
        xy=(f5_l3["relative_cost"], f5_l3["rmsd_MHz"]),
        xytext=(10.5, 102.0),
        fontsize=7.0,
        color="#2B3A4A",
        fontweight="bold",
        va="center",
        arrowprops=dict(arrowstyle="->", color="#495057", lw=0.8),
        zorder=6,
    )

    # Common L1-L5 Subset (Formamide-CO2 Iso I+II, 730 lines) Pareto Front
    c_opt = [p for p in common if p["pareto_status"] == "PARETO_OPTIMAL"]
    c_opt.sort(key=lambda d: d["relative_cost"])
    ax.plot(
        [p["relative_cost"] for p in c_opt],
        [p["rmsd_MHz"] for p in c_opt],
        linestyle="-",
        linewidth=2.2,
        color=PALETTE["L3"],
        zorder=4,
        label="Pareto Front (Common L1–L5, 730 lines)",
    )
    for p in c_opt:
        ax.scatter(
            p["relative_cost"],
            p["rmsd_MHz"],
            s=82,
            marker="o",
            facecolor=PALETTE[p["tier"]],
            edgecolor="#212529",
            linewidth=1.1,
            zorder=6,
        )

    c_l1 = next(p for p in common if p["tier"] == "L1")
    c_l2 = next(p for p in common if p["tier"] == "L2")
    c_l3 = next(p for p in common if p["tier"] == "L3")
    ax.text(c_l1["relative_cost"] * 1.18, c_l1["rmsd_MHz"] - 6.0, f"L1 ({c_l1['rmsd_MHz']:.1f})", fontsize=7.2, fontweight="bold", color=PALETTE["slate"])
    ax.text(c_l2["relative_cost"] * 0.72, c_l2["rmsd_MHz"] - 18.0, f"L2 ({c_l2['rmsd_MHz']:.1f})", fontsize=7.2, fontweight="bold", color="#B87700", ha="center")
    ax.text(c_l3["relative_cost"] * 1.25, c_l3["rmsd_MHz"] - 6.0, f"L3 ({c_l3['rmsd_MHz']:.1f})", fontsize=7.3, fontweight="bold", color=PALETTE["L3"])

    # Dominated / GATE-TIER-REGRESSION Flagged Tiers (L4, L5)
    c_flag = [p for p in common if p["pareto_status"] == "FLAGGED_DOMINATED"]
    if c_flag:
        ax.scatter(
            [p["relative_cost"] for p in c_flag],
            [p["rmsd_MHz"] for p in c_flag],
            s=95,
            marker="X",
            facecolor=PALETTE["flagged"],
            edgecolor="#FFFFFF",
            linewidth=0.9,
            zorder=7,
            label="Dominated composite-tier regression (L4/L5)",
        )
        ax.annotate(
            "L4 & L5: 131.5 MHz\nComposite-tier regression\n(revDSD Be + B3LYP VPT2\nmismatch; dominated by L2/L3)",
            xy=(27.5, 134.0),
            xytext=(34.0, 215.0),
            fontsize=7.0,
            fontweight="bold",
            color=PALETTE["flagged"],
            ha="center",
            bbox=dict(boxstyle="round,pad=0.30", facecolor="#FFF5F5", edgecolor=PALETTE["flagged"], lw=1.0),
            arrowprops=dict(arrowstyle="->", color=PALETTE["flagged"], lw=1.1),
            zorder=7,
        )

    # Pending L6/L7 target markers placed cleanly above the legend
    ax.scatter(
        [180.0, 200.0],
        [152.0, 145.0],
        s=62,
        marker="o",
        facecolor="#FFFFFF",
        edgecolor="#3B5BDB",
        linestyle="--",
        linewidth=1.1,
        zorder=5,
        label="L6 / L7 Queued (Pending DLPNO)",
    )
    ax.text(192.0, 172.0, "L6, L7 [Q]\n(Pending)", fontsize=7.1, fontweight="bold", color="#3B5BDB", ha="center")

    ax.set_xlabel("Relative Tier Compute Cost Index (× L1 Equilibrium, log scale)")
    ax.set_ylabel("Mean Hold-Out RMSD (MHz)")
    ax.set_title("(c) True Non-Dominated Cost–Accuracy Pareto Front", loc="left", pad=10)
    ax.legend(loc="lower right", fontsize=6.7, frameon=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Standalone render of Fig 1 Panel (c)")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--campaign-slug", type=str, default="l1_l7_pure_abinitio")
    args = parser.parse_args(argv)

    apply_pubstyle()
    ds = json.loads((args.out_dir / "l1_l7_datasource.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(7.2, 4.3))
    draw_panel(ax, ds)
    fig.tight_layout()
    out_png = args.out_dir / "panel_l1l7_fig1_c_pareto.png"
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[panel_l1l7_fig1_c_pareto] Wrote {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
