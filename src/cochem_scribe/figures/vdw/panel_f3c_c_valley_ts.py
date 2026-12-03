#!/usr/bin/env python3
"""
Layer 2 Panel F3C(c): Bottom full-width 1D inter-isomer valley & TS saddle
energy profile connecting the stable isomers across the (theta_COM, phi_COM)
angular pathway, with dual-Y optimal R_COM* and inter-isomer TS barriers.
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
    """Render Panel F3C(c) dual-y-axis 1D angular valley & TS saddle profile."""
    valley = data["in_plane_valley"]
    minima = data["minima"]
    ts_conv = data["transition_states"]["converged"]

    t_vals = np.asarray(valley["theta_COM_deg"], dtype=float)
    e_min = np.asarray(valley["dE_kcal"], dtype=float)
    r_min = np.asarray(valley["R_COM_star_A"], dtype=float)

    t_wrap = np.append(t_vals, 360.0)
    e_wrap = np.append(e_min, e_min[0])
    r_wrap = np.append(r_min, r_min[0])

    # Left axis: real wB97X-V 15-deg in-plane (phi=0) valley Delta E
    ax.plot(t_wrap, e_wrap, "-", color="#0072B2", lw=1.35, zorder=3)
    ax.plot(t_wrap, e_wrap, "o", color="#0072B2", mfc="#0072B2", mec="white", mew=0.45, ms=3.8, zorder=4)

    # Right twin axis: optimal R_COM*(theta)
    ax_r = ax.twinx()
    ax_r.plot(t_wrap, r_wrap, "--", color="#CC79A7", lw=1.20, zorder=2)
    ax_r.plot(t_wrap, r_wrap, "s", color="#CC79A7", mfc="white", mec="#CC79A7", mew=0.75, ms=2.8, zorder=2)
    ax_r.set_ylabel(r"Optimal $R_{\mathrm{COM}}^*$ ($\mathrm{\AA}$)", color="#9E4A78", fontsize=7.8)
    ax_r.tick_params(axis="y", colors="#9E4A78", labelsize=7.0, direction="in")
    ax_r.set_ylim(3.0, 5.15)
    ax_r.set_yticks([3.2, 3.6, 4.0, 4.4, 4.8])
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["right"].set_color("#9E4A78")
    ax_r.spines["right"].set_linewidth(0.75)

    # Converged TS saddle(s)
    for ts in ts_conv:
        th_ts = float(ts["theta_COM_deg"])
        e_ts = float(ts["barrier_kcal"])
        ax.plot(
            th_ts, e_ts, marker="D", ms=6.0,
            mfc=ps.OKABE_ITO["yellow"], mec="black", mew=0.75, zorder=7,
        )
        ax.annotate(
            f"TS {ts['path_id']} ({e_ts:.2f}, {ts['imag_freq_cm1']:.0f} cm$^{{-1}}$)",
            xy=(th_ts, e_ts),
            xytext=(124.0, 0.35),
            fontsize=5.8,
            fontweight="bold",
            color="#222222",
            ha="left",
            va="center",
            bbox={"boxstyle": "round,pad=0.16", "facecolor": "#FFF8CC", "edgecolor": "#8C7A00", "lw": 0.65},
            arrowprops={"arrowstyle": "->", "color": "#444444", "lw": 0.6, "shrinkA": 2, "shrinkB": 3},
            zorder=8,
        )

    family_colors = {
        "OH_X": ps.PALETTE["OH_X"],
        "XH_O": ps.PALETTE["XH_O"],
        "cis": ps.PALETTE["cis"],
    }

    # All 8 real stable isomers (DLPNO-CCSD(T1)/CBS stars + revDSD open squares)
    callout_cfg: dict[str, tuple[float, float, str]] = {
        "00": (118.0, 1.50, "1t (Iso-00, R*=3.38 Å)"),
        "01": (322.0, 1.15, "2t (Iso-01, R*=4.05 Å)"),
        "02": (218.0, 1.65, "3t (Iso-02, R*=4.11 Å)"),
        "05": (98.0, 7.65, "1c (R*=3.68 Å)"),
        "06": (322.0, 6.20, "2c (R*=4.01 Å)"),
        "08": (162.0, 5.80, "3c (R*=4.14 Å)"),
        "10": (28.0, 7.65, "4c (+10°, 3.73 Å)"),
        "13": (244.0, 7.65, "5c (φ=+81°, 3.48 Å)"),
    }

    for m in minima:
        sid = m["short_id"]
        th = float(m["theta_COM_deg"])
        e_cbs = float(m["dE_DLPNO_CBS_kcal"])
        e_rev = float(m["dE_revDSD_kcal"])
        col = family_colors.get(m["motif_family"], ps.OKABE_ITO["grey"])

        ax.axvline(th, color=col, lw=0.55, ls=":", alpha=0.55, zorder=1)
        ax.plot(th, e_rev, ls="none", marker="s", ms=4.2, mfc="white", mec=col, mew=0.8, zorder=5)
        ax.plot(th, e_cbs, ls="none", marker="*", ms=7.6, mfc=col, mec="white", mew=0.55, zorder=6)

        xt, yt, lbl = callout_cfg[sid]
        ax.annotate(
            lbl,
            xy=(th, e_cbs),
            xytext=(xt, yt),
            fontsize=5.6,
            fontweight="bold",
            color=col,
            ha="center",
            va="center",
            bbox={
                "boxstyle": "round,pad=0.16",
                "facecolor": "white",
                "edgecolor": col,
                "lw": 0.7,
                "alpha": 0.96,
            },
            arrowprops={"arrowstyle": "->", "color": col, "lw": 0.6, "shrinkA": 2, "shrinkB": 3},
            zorder=8,
        )

    ax.set_xlim(0.0, 360.0)
    ax.set_xticks(range(0, 361, 45))
    ax.set_xticklabels([f"{d}°" for d in range(0, 361, 45)], fontsize=7.0)
    ax.set_ylim(-0.50, 8.55)
    ax.set_yticks([0, 2, 4, 6, 8])
    ax.set_xlabel(
        r"Angular pathway azimuth $\theta_{\mathrm{COM}}$ ($0^\circ$ = C=O axis, $90^\circ$ = OH side; out-of-plane $\phi_{\mathrm{COM}}$ noted)",
        fontsize=7.8,
    )
    ax.set_ylabel(r"Relative Energy $\Delta E$ (kcal/mol)", fontsize=7.8)
    ax.spines["top"].set_visible(False)
    ax.set_zorder(ax_r.get_zorder() + 1)
    ax.patch.set_visible(False)

    handles = [
        Line2D([], [], color="#0072B2", marker="o", ms=3.8, lw=1.3, label=r"$\omega$B97X-V $15^\circ$ valley ($\phi=0^\circ$)"),
        Line2D([], [], color="#CC79A7", ls="--", marker="s", mfc="white", ms=3.0, lw=1.2, label=r"Optimal $R_{\mathrm{COM}}^*$ ($\mathrm{\AA}$)"),
        Line2D([], [], ls="none", marker="D", mfc=ps.OKABE_ITO["yellow"], mec="black", ms=4.8, label=r"$\omega$B97X-V TS (wag)"),
        Line2D([], [], ls="none", marker="*", mfc=ps.PALETTE["OH_X"], mec="white", ms=6.8, label="trans OH···S (CBS)"),
        Line2D([], [], ls="none", marker="*", mfc=ps.PALETTE["XH_O"], mec="white", ms=6.8, label="trans SH···O (CBS)"),
        Line2D([], [], ls="none", marker="*", mfc=ps.PALETTE["cis"], mec="white", ms=6.8, label="cis-HCOOH (CBS)"),
    ]
    ax.legend(
        handles=handles, loc="lower left", bbox_to_anchor=(0.0, 1.01),
        ncol=3, fontsize=6.1, frameon=False, columnspacing=0.95, handletextpad=0.35,
    )

    ax.text(
        0.995, 1.05,
        r"Inter-isomer TS & T1–T4 $5^\circ$/$0.1^\circ$ Grid: PENDING",
        transform=ax.transAxes,
        fontsize=5.9,
        fontweight="bold",
        color="#7A4F00",
        ha="right",
        va="bottom",
        bbox={"boxstyle": "round,pad=0.18", "facecolor": "#FFF4D6", "edgecolor": "#D99B00", "lw": 0.7},
    )

    ax.set_title(
        r"(c) 1D Inter-Isomer Angular Valley & TS Profile: $\Delta E$ & Optimal $R_{\mathrm{COM}}^*$",
        loc="left", fontsize=8.3, fontweight="bold", pad=34,
    )
    return {"ax_r": ax_r}


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone Layer 2 renderer for Panel F3C(c).")
    ap.add_argument("--datasource", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    ps.use()
    data = json.loads(args.datasource.read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(7.0, 2.8))
    render_panel(ax, data)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    ps.save(fig, args.out_dir / "panel_f3c_c_valley_ts", dpi=300, close=True)
    print(f"OK wrote {args.out_dir / 'panel_f3c_c_valley_ts.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
