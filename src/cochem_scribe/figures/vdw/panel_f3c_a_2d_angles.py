#!/usr/bin/env python3
"""
Layer 2 Panel F3C(a): 2D Angle-vs-Angle PES map (theta_COM 0..360 deg on x-axis
vs phi_COM -90..+90 deg on y-axis, with colorbar).

Auto-plots full 2D pcolormesh + contours when a real Tier 1-4 dense
(theta_COM, phi_COM) scan grid is present in the datasource; otherwise plots
ONLY real extracted stable isomers, converged TS saddles, and real in-plane
(phi=0) 15-deg scan points, annotated cleanly as PENDING.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib
import matplotlib.pyplot as plt
from matplotlib import patheffects
from matplotlib.colors import Normalize
import numpy as np

from .._common import pubstyle as ps


def _centres_to_edges(c: np.ndarray) -> np.ndarray:
    mid = 0.5 * (c[1:] + c[:-1])
    return np.concatenate([[c[0] - (mid[0] - c[0])], mid, [c[-1] + (c[-1] - mid[-1])]])


def render_panel(
    ax: plt.Axes,
    data: dict[str, Any],
    *,
    add_colorbar: bool = True,
) -> dict[str, Any]:
    """Render Panel F3C(a) 2D (theta_COM, phi_COM) PES map onto rectangular Axes."""
    minima = data["minima"]
    ts_conv = data["transition_states"]["converged"]
    valley = data["in_plane_valley"]
    dense = data.get("dense_angle_grid", {})

    vmin, vmax = 0.0, 10.0
    cm = matplotlib.colormaps["viridis"].with_extremes(bad="#DCDCDC")
    norm = Normalize(vmin, vmax)
    stroke = [patheffects.withStroke(linewidth=2.0, foreground="white")]

    has_dense = (
        dense.get("status") == "REAL"
        and len(dense.get("theta_deg", [])) >= 2
        and len(dense.get("phi_deg", [])) >= 2
        and len(dense.get("dE_kcal_matrix", [])) == len(dense.get("phi_deg", []))
    )

    mappable: Any
    if has_dense:
        t_vals = np.asarray(dense["theta_deg"], dtype=float)
        p_vals = np.asarray(dense["phi_deg"], dtype=float)
        z = np.array(
            [[np.nan if v is None else float(v) for v in row] for row in dense["dE_kcal_matrix"]],
            dtype=float,
        )
        t_edges = _centres_to_edges(t_vals)
        p_edges = _centres_to_edges(p_vals)
        mappable = ax.pcolormesh(
            t_edges, p_edges, np.ma.masked_invalid(z),
            cmap=cm, norm=norm, shading="flat", zorder=1,
        )
        levels = np.arange(1.0, 10.0, 1.5)
        ax.contour(
            t_vals, p_vals, np.ma.masked_invalid(z),
            levels=levels, colors="white", linewidths=0.48, alpha=0.82, zorder=2,
        )
    else:
        # Subtle honest background plane reference + real phi=0 15-deg scan points
        ax.set_facecolor("#F9FAFC")
        ax.axhline(0.0, color="#9AA5B1", lw=0.75, ls="--", zorder=1)
        ax.text(
            356.0, -7.5, r"$\phi_{\mathrm{COM}}=0^\circ$ ($a$–$b$ plane, $15^\circ$ scan)",
            fontsize=5.5, color="#52606D", ha="right", va="top", zorder=3,
            path_effects=stroke,
        )

        v_th = np.asarray(valley["theta_COM_deg"], dtype=float)
        v_de = np.asarray(valley["dE_kcal"], dtype=float)
        v_ph = np.zeros_like(v_th)
        mappable = ax.scatter(
            v_th, v_ph, c=v_de, cmap=cm, norm=norm,
            s=19, edgecolors="#222222", linewidths=0.35, zorder=3,
        )

        ax.text(
            0.50, 0.11,
            "Awaiting Tier 1-4 dense ($\\theta_{\\mathrm{COM}}$, $\\phi_{\\mathrm{COM}}$) scan grid (PENDING)",
            transform=ax.transAxes,
            fontsize=5.8,
            fontweight="bold",
            color="#7A4F00",
            ha="center",
            va="center",
            bbox={
                "boxstyle": "round,pad=0.28",
                "facecolor": "#FFF6DB",
                "edgecolor": "#D99B00",
                "lw": 0.75,
                "alpha": 0.96,
            },
            zorder=9,
        )

    family_colors = {
        "OH_X": ps.PALETTE["OH_X"],
        "XH_O": ps.PALETTE["XH_O"],
        "cis": ps.PALETTE["cis"],
    }

    # Explicit collision-free callout positions in (theta_COM, phi_COM) data coordinates
    callout_xy: dict[str, tuple[float, float]] = {
        "00": (42.0, -37.0),
        "01": (312.0, -37.0),
        "02": (212.0, -37.0),
        "05": (100.0, 35.0),
        "06": (314.0, 36.0),
        "08": (176.0, 38.0),
        "10": (38.0, 48.0),
        "13": (154.0, 76.0),
    }

    for m in minima:
        sid = m["short_id"]
        col = family_colors.get(m["motif_family"], ps.OKABE_ITO["grey"])
        th = float(m["theta_COM_deg"])
        ph = float(m["phi_COM_deg"])
        r_star = float(m["R_COM_star_A"])

        ax.plot(
            th, ph, ls="none", marker="*", ms=8.6,
            mfc=col, mec="white", mew=0.65, zorder=6, clip_on=False,
        )
        tx, ty = callout_xy.get(sid, (th, ph + 18.0))
        lbl = f"{m['conformer_tag']} ({r_star:.2f} Å)"
        if m.get("is_stacked"):
            lbl = f"{m['conformer_tag']} ({r_star:.2f} Å, $\\phi$={ph:+.1f}°)"
        ax.annotate(
            lbl,
            xy=(th, ph),
            xytext=(tx, ty),
            fontsize=5.6,
            fontweight="bold",
            color=col,
            ha="center",
            va="center",
            bbox={
                "boxstyle": "round,pad=0.14",
                "facecolor": "white",
                "edgecolor": col,
                "lw": 0.6,
                "alpha": 0.94,
            },
            arrowprops={"arrowstyle": "->", "color": col, "lw": 0.55, "shrinkA": 2, "shrinkB": 3},
            zorder=8,
        )

    for ts in ts_conv:
        th_ts = float(ts["theta_COM_deg"])
        ph_ts = float(ts["phi_COM_deg"])
        e_ts = float(ts["barrier_kcal"])
        ax.plot(
            th_ts, ph_ts, ls="none", marker="D", ms=5.6,
            mfc=ps.OKABE_ITO["yellow"], mec="black", mew=0.65, zorder=7,
        )
        ax.annotate(
            f"TS ({e_ts:.2f})",
            xy=(th_ts, ph_ts),
            xytext=(116.0, -37.0),
            fontsize=5.7,
            fontweight="bold",
            color="#222222",
            ha="center",
            va="center",
            bbox={
                "boxstyle": "round,pad=0.14",
                "facecolor": "#FFF8CC",
                "edgecolor": "#8C7A00",
                "lw": 0.6,
            },
            arrowprops={"arrowstyle": "->", "color": "#444444", "lw": 0.55, "shrinkA": 2, "shrinkB": 3},
            zorder=8,
        )

    ax.set_xlim(0.0, 360.0)
    ax.set_ylim(-90.0, 90.0)
    ax.set_xticks([0, 90, 180, 270, 360])
    ax.set_xticklabels(["0°", "90°", "180°", "270°", "360°"], fontsize=7.0)
    ax.set_yticks([-90, -45, 0, 45, 90])
    ax.set_yticklabels(["-90°", "-45°", "0°", "+45°", "+90°"], fontsize=7.0)
    ax.set_xlabel(r"In-plane azimuth $\theta_{\mathrm{COM}}$ ($^\circ$)", fontsize=7.8)
    ax.set_ylabel(r"Out-of-plane elevation $\phi_{\mathrm{COM}}$ ($^\circ$)", fontsize=7.8)
    ax.grid(True, color="#D5DCE4", lw=0.45, ls=":", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.set_title(
        r"(a) 2D Angle–Angle PES ($\theta_{\mathrm{COM}}$, $\phi_{\mathrm{COM}}$) & $R_{\mathrm{COM}}^*$",
        loc="left", fontsize=8.3, fontweight="bold", pad=10,
    )

    if add_colorbar:
        cb = ax.figure.colorbar(mappable, ax=ax, pad=0.04, fraction=0.052, shrink=0.92, extend="max")
        cb.set_label(r"$\Delta E$ (kcal/mol)", fontsize=7.6)
        cb.outline.set_linewidth(0.6)
        cb.ax.tick_params(direction="in", width=0.6, labelsize=6.8)

    return {"mappable": mappable, "mode": "REAL_DENSE" if has_dense else "PENDING_SPARSE"}


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone Layer 2 renderer for Panel F3C(a).")
    ap.add_argument("--datasource", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    ps.use()
    data = json.loads(args.datasource.read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(4.4, 3.6))
    render_panel(ax, data, add_colorbar=True)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    ps.save(fig, args.out_dir / "panel_f3c_a_2d_angles", dpi=300, close=True)
    print(f"OK wrote {args.out_dir / 'panel_f3c_a_2d_angles.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
