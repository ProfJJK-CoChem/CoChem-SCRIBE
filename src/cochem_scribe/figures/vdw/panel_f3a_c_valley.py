#!/usr/bin/env python3
"""
Layer 2 Panel F3A(c): Dual-Y-Axis 1D Minimum-Energy Valley (Delta E + Optimal R_COM vs
theta_COM) with family-coded real minima, real converged TS saddle, and honest PENDING badge.

ZERO mocks, ZERO synthetic data, ZERO random numbers.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

from .._common import pubstyle as ps


def render_panel(ax: plt.Axes, data: dict[str, Any]) -> dict[str, Any]:
    """Render Panel F3A(c) dual-y-axis 1D minimum-energy valley across theta_COM."""
    grid = data["theta_grid"]
    minima = data["minima"]
    ts_conv = data["transition_states"]["converged"]

    t_vals = np.array(grid["valley_theta_deg"], dtype=float)
    e_min = np.array(grid["valley_dE_kcal"], dtype=float)
    r_min = np.array(grid["valley_R_A"], dtype=float)

    t_wrap = np.append(t_vals, 360.0)
    e_wrap = np.append(e_min, e_min[0])
    r_wrap = np.append(r_min, r_min[0])

    ax.plot(t_wrap, e_wrap, "-", color="#0072B2", lw=1.35, zorder=3)
    ax.plot(t_wrap, e_wrap, "o", color="#0072B2", mfc="#0072B2", mec="white", mew=0.45, ms=4.2, zorder=4)

    ax_r = ax.twinx()
    ax_r.plot(t_wrap, r_wrap, "--", color="#CC79A7", lw=1.25, zorder=2)
    ax_r.plot(t_wrap, r_wrap, "s", color="#CC79A7", mfc="white", mec="#CC79A7", mew=0.8, ms=3.0, zorder=2)
    ax_r.set_ylabel(r"Optimal $R_{\mathrm{COM}}(\theta_{\mathrm{COM}})$ ($\mathrm{\AA}$)", color="#9E4A78", fontsize=7.8)
    ax_r.tick_params(axis="y", colors="#9E4A78", labelsize=7.2, direction="in")
    ax_r.set_ylim(3.45, 5.10)
    ax_r.set_yticks([3.6, 3.9, 4.2, 4.5, 4.8])
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["right"].set_color("#9E4A78")
    ax_r.spines["right"].set_linewidth(0.75)

    for ts in ts_conv:
        th_ts = float(ts["ts_theta_deg"])
        e_ts = float(ts["barrier_kcal"])
        ax.plot(th_ts, e_ts, marker="D", ms=6.2, mfc=ps.OKABE_ITO["yellow"],
                mec="black", mew=0.75, zorder=6)
        ax.annotate(
            f"TS ({e_ts:.2f})",
            xy=(th_ts, e_ts),
            xytext=(th_ts + 25.0, e_ts + 0.02),
            fontsize=6.2,
            fontweight="bold",
            color="#222222",
            ha="left",
            va="center",
            bbox={"boxstyle": "round,pad=0.16", "facecolor": "#FFF8CC", "edgecolor": "#8C7A00", "lw": 0.65},
            arrowprops={"arrowstyle": "->", "color": "#555555", "lw": 0.65, "shrinkA": 2, "shrinkB": 3},
            zorder=7,
        )

    family_colors = {
        "OH_X": ps.PALETTE["OH_X"],
        "XH_O": ps.PALETTE["XH_O"],
        "cis": ps.PALETTE["cis"],
    }
    tag_labels = {
        "00": "1t (Iso-00, trans OH···S)",
        "01": "2t (Iso-01, trans SH···O=C)",
        "02": "3t (Iso-02, trans SH···OH)",
        "05": "1c (05)",
        "06": "2c (06)",
        "08": "3c (08)",
        "10": "4c (10)",
        "13": "5c* (13, φ=+81°)",
    }
    callout_pos = {
        "10": (22.0, 4.95),
        "05": (72.0, 5.05),
        "00": (118.0, 0.85),
        "08": (146.0, 5.05),
        "02": (218.0, 5.05),
        "13": (232.0, 1.35),
        "06": (298.0, 5.00),
        "01": (318.0, 1.25),
    }

    for m in minima:
        sid = m["short_id"]
        th = float(m["theta_COM_ab_deg"])
        col = family_colors.get(m["motif_family"], ps.OKABE_ITO["grey"])
        e_interp = float(np.interp(th, t_wrap, e_wrap))
        ax.axvline(th, color=col, lw=0.6, ls=":", alpha=0.62, zorder=1)
        ax.plot(th, e_interp, marker="*", ms=7.2, mfc=col, mec="white", mew=0.6, zorder=5)
        if m.get("is_stacked", False):
            ax.plot(th, e_interp, marker="o", ms=9.8, mfc="none", mec=col, mew=0.8, zorder=4.8)

        xt, yt = callout_pos[sid]
        ax.annotate(
            tag_labels[sid],
            xy=(th, e_interp),
            xytext=(xt, yt),
            fontsize=5.8,
            fontweight="bold",
            color=col,
            ha="center",
            va="center",
            bbox={"boxstyle": "round,pad=0.16", "facecolor": "white", "edgecolor": col, "lw": 0.72, "alpha": 0.96},
            arrowprops={"arrowstyle": "->", "color": col, "lw": 0.62, "shrinkA": 2, "shrinkB": 3},
            zorder=7,
        )

    ax.set_xlim(0.0, 360.0)
    ax.set_xticks(range(0, 361, 45))
    ax.set_xticklabels([f"{d}°" for d in range(0, 361, 45)], fontsize=7.2)
    ax.set_ylim(-0.35, 5.65)
    ax.set_yticks([0, 1, 2, 3, 4, 5])
    ax.set_xlabel(
        r"In-plane COM azimuth $\theta_{\mathrm{COM}}$ ($0^\circ$ = C=O axis, $90^\circ$ = hydroxyl side; $15^\circ$ relaxed scan)",
        fontsize=7.9,
    )
    ax.set_ylabel(r"Relative Energy $\Delta E$ (kcal/mol)", fontsize=7.9)
    ax.spines["top"].set_visible(False)

    handles = [
        Line2D([], [], color="#0072B2", marker="o", ms=4.0, lw=1.3, label=r"$\omega$B97X-V/def2-TZVPP ($15^\circ$ valley)"),
        Line2D([], [], color="#CC79A7", ls="--", marker="s", mfc="white", ms=3.2, lw=1.2, label=r"Optimal $R_{\mathrm{COM}}(\theta_{\mathrm{COM}})$ ($\mathrm{\AA}$)"),
        Line2D([], [], ls="none", marker="D", mfc=ps.OKABE_ITO["yellow"], mec="black", ms=5.0, label=r"$\omega$B97X-V TS (wag)"),
        Line2D([], [], ls="none", marker="*", mfc=ps.PALETTE["OH_X"], mec="white", ms=7.0, label="trans OH···S"),
        Line2D([], [], ls="none", marker="*", mfc=ps.PALETTE["XH_O"], mec="white", ms=7.0, label="trans SH···O"),
        Line2D([], [], ls="none", marker="*", mfc=ps.PALETTE["cis"], mec="white", ms=7.0, label="cis-HCOOH (*stacked)"),
    ]
    ax.legend(
        handles=handles, loc="lower left", bbox_to_anchor=(0.0, 1.01),
        ncol=3, fontsize=6.3, frameon=False, columnspacing=0.9, handletextpad=0.4
    )

    ax.text(
        0.995, 1.06,
        r"$5^\circ$ Adaptive Tiers (T1–T4): PENDING",
        transform=ax.transAxes,
        fontsize=6.1,
        fontweight="bold",
        color="#7A4F00",
        ha="right",
        va="bottom",
        bbox={"boxstyle": "round,pad=0.20", "facecolor": "#FFF4D6", "edgecolor": "#D99B00", "lw": 0.7},
    )

    ax.set_title(
        r"(c) Dual-Y-Axis 1D PES Valley: $\Delta E$ & Optimal $R_{\mathrm{COM}}(\theta_{\mathrm{COM}})$ — Family-Coded Minima",
        loc="left", fontsize=8.3, fontweight="bold", pad=36
    )
    return {"ax_r": ax_r}


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone Layer 2 renderer for Panel F3A(c).")
    ap.add_argument("--datasource", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    ps.use()
    data = json.loads(args.datasource.read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(7.0, 2.8))
    render_panel(ax, data)
    ps.save(fig, args.out_dir / "panel_f3a_c_valley", close=True)
    print(f"OK wrote {args.out_dir / 'panel_f3a_c_valley.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
