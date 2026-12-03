#!/usr/bin/env python3
"""
Layer 2 Panel F3B(c): Dual-Y-Axis 1D Out-of-Plane Elevation Profile (Delta E + R_COM vs
phi_COM) marking all 8 real extracted isomers and real converged TS.

ZERO-MOCK / ANTI-SYNTHESIS: Plots ONLY real extracted isomers and TS when dense phi_COM
scan grid is PENDING; automatically plots full 1D valley curves when phi_grid.available=True.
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

PENDING_BANNER = "Awaiting Tier 1-4 dense phi_COM scan grid (PENDING)"


def render_panel(ax: plt.Axes, data: dict[str, Any]) -> dict[str, Any]:
    """Render Panel F3B(c) dual-y-axis 1D elevation profile across phi_COM."""
    phi_grid = data["phi_grid"]
    minima = data["minima"]
    ts_conv = data["transition_states"]["converged"]

    # Highlight HCOOH a-b planar band (|phi_COM| <= 12 deg)
    ax.axvspan(-12.0, 12.0, color="#EEF4FA", alpha=0.85, zorder=0)
    ax.axvline(0.0, color="#666666", lw=0.7, ls="--", zorder=1)

    ax_r = ax.twinx()
    ax_r.set_ylabel(r"$R_{\mathrm{COM}}(\phi_{\mathrm{COM}})$ ($\mathrm{\AA}$)", color="#9E4A78", fontsize=7.8)
    ax_r.tick_params(axis="y", colors="#9E4A78", labelsize=7.2, direction="in")
    ax_r.set_ylim(2.90, 4.65)
    ax_r.set_yticks([3.0, 3.4, 3.8, 4.2, 4.6])
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["right"].set_color("#9E4A78")
    ax_r.spines["right"].set_linewidth(0.75)

    # Automatically render real 1D valley curves when dense phi_COM scan grid is supplied
    if phi_grid.get("available", False) and len(phi_grid.get("valley_angle_deg", [])) > 1:
        p_v = np.array(phi_grid["valley_angle_deg"], dtype=float)
        e_v = np.array([np.nan if v is None else float(v) for v in phi_grid["valley_dE_kcal"]], dtype=float)
        r_v = np.array([np.nan if v is None else float(v) for v in phi_grid["valley_R_A"]], dtype=float)
        ax.plot(p_v, e_v, "-", color="#0072B2", lw=1.35, zorder=3)
        ax.plot(p_v, e_v, "o", color="#0072B2", mfc="#0072B2", mec="white", mew=0.45, ms=4.0, zorder=4)
        ax_r.plot(p_v, r_v, "--", color="#CC79A7", lw=1.25, zorder=2)
        ax_r.plot(p_v, r_v, "s", color="#CC79A7", mfc="white", mec="#CC79A7", mew=0.8, ms=3.0, zorder=2)

    family_colors = {
        "OH_X": ps.PALETTE["OH_X"],
        "XH_O": ps.PALETTE["XH_O"],
        "cis": ps.PALETTE["cis"],
    }
    tag_labels = {
        "00": "1t (Iso-00, 0.00)",
        "01": "2t (Iso-01, 2.72)",
        "02": "3t (Iso-02, 3.79)",
        "05": "1c (05, 7.33)",
        "06": "2c (06, 6.68)",
        "08": r"3c (08, $\perp$ H$_2$S, 5.02)",
        "10": "4c (10, +10.4°)",
        "13": "5c (Iso-13, stacked, +81.1°)",
    }
    # Fanned non-overlapping callout boxes (x in phi_COM deg, y in kcal/mol)
    callout_pos = {
        "00": (-46.0, 0.55),
        "01": (-52.0, 2.35),
        "02": (-52.0, 4.10),
        "06": (-52.0, 6.50),
        "05": (-46.0, 7.85),
        "08": (42.0, 4.80),
        "10": (42.0, 7.45),
        "13": (52.0, 5.95),
    }

    for m in minima:
        sid = m["short_id"]
        phi = float(m["phi_COM_deg"])
        e_val = float(m["dE_wB97XV_kcal"])
        r_val = float(m["R_COM_xyz_A"])
        col = family_colors.get(m["motif_family"], ps.OKABE_ITO["grey"])

        ax.plot(phi, e_val, ls="none", marker="*", ms=8.0 if m.get("is_stacked") else 7.2,
                mfc=col, mec="white", mew=0.55, zorder=5)
        if m.get("is_stacked", False) or m.get("is_perpendicular_h2s", False):
            ax.plot(phi, e_val, ls="none", marker="o", ms=10.5, mfc="none", mec=col, mew=0.85, zorder=4.8)
        ax_r.plot(phi, r_val, ls="none", marker="s", ms=3.5, mfc="white", mec="#CC79A7", mew=0.85, zorder=2.5)

        xt, yt = callout_pos[sid]
        ax.annotate(
            tag_labels[sid],
            xy=(phi, e_val),
            xytext=(xt, yt),
            fontsize=5.8,
            fontweight="bold",
            color=col,
            ha="center",
            va="center",
            bbox={"boxstyle": "round,pad=0.16", "facecolor": "white", "edgecolor": col, "lw": 0.72, "alpha": 0.96},
            arrowprops={"arrowstyle": "->", "color": col, "lw": 0.60, "shrinkA": 2, "shrinkB": 3},
            zorder=7,
        )

    for ts in ts_conv:
        p_ts = float(ts.get("ts_phi_COM_deg", 0.0))
        e_ts = float(ts["barrier_kcal"])
        ax.plot(p_ts, e_ts, marker="D", ms=6.2, mfc=ps.OKABE_ITO["yellow"],
                mec="black", mew=0.75, zorder=6)
        ax.annotate(
            f"TS ({e_ts:.2f})",
            xy=(p_ts, e_ts),
            xytext=(34.0, 0.70),
            fontsize=6.2,
            fontweight="bold",
            color="#222222",
            ha="center",
            va="center",
            bbox={"boxstyle": "round,pad=0.16", "facecolor": "#FFF8CC", "edgecolor": "#8C7A00", "lw": 0.65},
            arrowprops={"arrowstyle": "->", "color": "#555555", "lw": 0.65, "shrinkA": 2, "shrinkB": 3},
            zorder=7,
        )

    ax.set_xlim(-90.0, 90.0)
    ax.set_xticks([-90, -60, -30, 0, 30, 60, 90])
    ax.set_xticklabels([f"{d:+d}°" if d != 0 else "0°" for d in [-90, -60, -30, 0, 30, 60, 90]], fontsize=7.2)
    ax.set_ylim(-0.45, 8.60)
    ax.set_yticks([0, 2, 4, 6, 8])
    ax.set_xlabel(
        r"Out-of-plane COM elevation $\phi_{\mathrm{COM}}$ ($0^\circ$ = HCOOH $a$–$b$ plane, $+90^\circ$ = $+c$)",
        fontsize=7.9,
    )
    ax.set_ylabel(r"Relative Energy $\Delta E$ ($\omega$B97X-V, kcal/mol)", fontsize=7.9)
    ax.spines["top"].set_visible(False)

    handles = [
        Line2D([], [], ls="none", marker="*", mfc=ps.PALETTE["OH_X"], mec="white", ms=7.2, label="trans OH···S"),
        Line2D([], [], ls="none", marker="*", mfc=ps.PALETTE["XH_O"], mec="white", ms=7.2, label="trans SH···O"),
        Line2D([], [], ls="none", marker="*", mfc=ps.PALETTE["cis"], mec="white", ms=7.2, label="cis-HCOOH"),
        Line2D([], [], ls="none", marker="D", mfc=ps.OKABE_ITO["yellow"], mec="black", ms=5.0, label=r"$\omega$B97X-V TS (wag)"),
        Line2D([], [], ls="none", marker="s", mfc="white", mec="#CC79A7", ms=3.8, mew=0.9, label=r"Real $R_{\mathrm{COM}}$ (right axis)"),
    ]
    ax.legend(
        handles=handles, loc="lower left", bbox_to_anchor=(0.0, 1.01),
        ncol=3, fontsize=6.2, frameon=False, columnspacing=0.9, handletextpad=0.4
    )

    if not phi_grid.get("available", False):
        ax.text(
            0.995, 1.04,
            PENDING_BANNER,
            transform=ax.transAxes,
            fontsize=5.8,
            fontweight="bold",
            color="#7A4F00",
            ha="right",
            va="bottom",
            bbox={"boxstyle": "round,pad=0.18", "facecolor": "#FFF4D6", "edgecolor": "#D99B00", "lw": 0.7},
        )
        title_str = r"(c) Dual-Y-Axis 1D Out-of-Plane Profile: $\Delta E$ & $R_{\mathrm{COM}}(\phi_{\mathrm{COM}})$ — Real Stationary Points"
    else:
        title_str = r"(c) Dual-Y-Axis 1D PES Valley: $\Delta E$ & Optimal $R_{\mathrm{COM}}(\phi_{\mathrm{COM}})$ — Family-Coded Minima"

    ax.set_title(title_str, loc="left", fontsize=8.2, fontweight="bold", pad=36)
    return {"ax_r": ax_r}


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone Layer 2 renderer for Panel F3B(c).")
    ap.add_argument("--datasource", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    ps.use()
    data = json.loads(args.datasource.read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(7.0, 2.8))
    render_panel(ax, data)
    ps.save(fig, args.out_dir / "panel_f3b_c_valley", close=True)
    print(f"OK wrote {args.out_dir / 'panel_f3b_c_valley.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
