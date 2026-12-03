#!/usr/bin/env python3
"""
Layer 2 Panel F3B(a): Polar (R_COM, phi_COM) Out-of-Plane Elevation PES map with central
edge-on HCOOH a-c plane orientation inset, colorbar, all real extracted HCOOH...H2S minima,
and real converged TS.

ZERO-MOCK / ANTI-SYNTHESIS: Plots ONLY real extracted points when dense phi_COM scan grid
is PENDING, and automatically renders full 2D pcolormesh + contour when phi_grid.available=True.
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
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.patches import Arc, Circle, FancyArrowPatch
from matplotlib.ticker import FixedLocator
import numpy as np

from .._common import pubstyle as ps

PENDING_BANNER = "Awaiting Tier 1-4 dense phi_COM scan grid (PENDING)"


def _centres_to_edges(c: np.ndarray) -> np.ndarray:
    mid = 0.5 * (c[1:] + c[:-1])
    return np.concatenate([[c[0] - (mid[0] - c[0])], mid, [c[-1] + (c[-1] - mid[-1])]])


def _draw_center_ac_diagram(fig: plt.Figure, ax_polar: plt.Axes) -> None:
    """Draw edge-on HCOOH monomer orientation diagram (a-c plane) inside the inner disk."""
    bbox = ax_polar.get_position()
    frac = 0.40
    w = bbox.width * frac
    h = bbox.height * frac
    cx = bbox.x0 + bbox.width * 0.5
    cy = bbox.y0 + bbox.height * 0.5
    ax_in = fig.add_axes([cx - w / 2.0, cy - h / 2.0, w, h], zorder=10)
    ax_in.set_xlim(-1.45, 1.45)
    ax_in.set_ylim(-1.45, 1.45)
    ax_in.set_aspect("equal")
    ax_in.axis("off")

    ax_in.add_patch(Circle((0.0, 0.0), 1.38, facecolor="white", edgecolor="#B0B0B0", lw=0.6, zorder=1))

    # Horizontal a-b plane (phi_COM = 0 deg) and vertical +c axis (+90 deg)
    ax_in.plot([-1.18, 1.22], [0.0, 0.0], color="#555555", lw=0.65, ls="--", zorder=2)
    ax_in.plot([0.0, 0.0], [-0.45, 1.20], color="#555555", lw=0.65, ls=":", zorder=2)
    ax_in.text(1.16, -0.14, r"$0^\circ$", fontsize=5.6, color="#333333", ha="center", va="top", zorder=6)
    ax_in.text(-0.14, 1.15, r"$+c$", fontsize=5.6, color="#333333", ha="right", va="center", zorder=6)

    # Edge-on HCOOH lying flat in a-b plane (y=0)
    o_left = (-0.52, 0.0)
    c_pos = (0.0, 0.0)
    o_right = (0.50, 0.0)
    h_left = (-0.80, 0.0)
    h_right = (0.76, 0.0)
    ax_in.plot([-0.80, 0.76], [0.0, 0.0], color="#333333", lw=1.6, zorder=3)

    # Stacked H2S partner at elevation phi_COM (~68 deg schematic)
    phi_demo = np.radians(66.0)
    r_s = 0.96
    s_pos = (r_s * np.cos(phi_demo), r_s * np.sin(phi_demo))
    h_s1 = (s_pos[0] + 0.28, s_pos[1] - 0.14)
    h_s2 = (s_pos[0] - 0.22, s_pos[1] + 0.18)
    ax_in.plot([s_pos[0], h_s1[0]], [s_pos[1], h_s1[1]], color="#333333", lw=1.0, zorder=3)
    ax_in.plot([s_pos[0], h_s2[0]], [s_pos[1], h_s2[1]], color="#333333", lw=1.0, zorder=3)

    arr = FancyArrowPatch(
        c_pos, s_pos, arrowstyle="-|>", mutation_scale=7.0,
        color="#D55E00", lw=1.1, shrinkA=3, shrinkB=5, zorder=5
    )
    ax_in.add_patch(arr)
    ax_in.text(
        0.10, 0.56, r"$R_{\mathrm{COM}}$", fontsize=5.6, fontweight="bold", color="#D55E00",
        ha="right", va="center", zorder=7,
        path_effects=[patheffects.withStroke(linewidth=1.8, foreground="white")],
    )

    arc = Arc((0.0, 0.0), 0.76, 0.76, angle=0.0, theta1=0.0, theta2=66.0,
              color="#0072B2", lw=1.0, zorder=5)
    ax_in.add_patch(arc)
    ax_in.text(
        0.54, 0.34, r"$\phi_{\mathrm{COM}}$", fontsize=5.8, fontweight="bold", color="#0072B2",
        ha="left", va="center", zorder=7,
        path_effects=[patheffects.withStroke(linewidth=1.8, foreground="white")],
    )

    atoms = [
        (h_left, 0.07, "#F2F2F2", "", "black"),
        (o_left, 0.105, "#CC3311", "O", "white"),
        (c_pos, 0.11, "#666666", "C", "white"),
        (o_right, 0.105, "#CC3311", "O", "white"),
        (h_right, 0.07, "#F2F2F2", "", "black"),
        (s_pos, 0.13, "#E69F00", "S", "black"),
        (h_s1, 0.065, "#F2F2F2", "", "black"),
        (h_s2, 0.065, "#F2F2F2", "", "black"),
    ]
    for (ax_x, ax_y), rad, col, sym, tcol in atoms:
        ax_in.add_patch(Circle((ax_x, ax_y), rad, facecolor=col, edgecolor="#222222", lw=0.55, zorder=6))
        if sym:
            ax_in.text(ax_x, ax_y, sym, fontsize=4.5, fontweight="bold", color=tcol,
                       ha="center", va="center", zorder=7)

    ax_in.text(0.0, -0.72, r"HCOOH $a$–$c$ (Edge-On)", fontsize=5.5, fontweight="bold",
               color="#222222", ha="center", va="center", zorder=7)
    ax_in.text(0.0, -0.98, r"$a$–$b$: $0^\circ,\ +c$: $+90^\circ$", fontsize=5.0,
               color="#444444", ha="center", va="center", zorder=7)


def render_panel(ax: plt.Axes, data: dict[str, Any], *, add_colorbar: bool = True) -> dict[str, Any]:
    """Render Panel F3B(a) onto a polar Axes."""
    phi_grid = data["phi_grid"]
    minima = data["minima"]
    ts_conv = data["transition_states"]["converged"]

    vmin, vmax = 0.0, 10.0
    norm = Normalize(vmin, vmax)
    cm = matplotlib.colormaps["viridis"].with_extremes(bad="#DCDCDC")

    ax.set_theta_zero_location("E")
    ax.set_theta_direction(1)

    mappable: Any
    r_max = 4.9
    if phi_grid.get("available", False) and len(phi_grid.get("R_A", [])) > 1 and len(phi_grid.get("angle_deg", [])) > 1:
        r_vals = np.array(phi_grid["R_A"], dtype=float)
        p_vals = np.array(phi_grid["angle_deg"], dtype=float)
        z = np.array(
            [[np.nan if v is None else float(v) for v in row] for row in phi_grid["dE_kcal_matrix"]],
            dtype=float,
        )
        p_edges = _centres_to_edges(p_vals)
        r_edges = _centres_to_edges(r_vals)
        r_edges[0] = max(r_edges[0], 0.0)
        r_max = float(r_edges[-1])
        mesh = ax.pcolormesh(
            np.radians(p_edges), r_edges, np.ma.masked_invalid(z),
            cmap=cm, norm=norm, shading="flat", zorder=1
        )
        mesh.set_edgecolor("face")
        mesh.set_linewidth(0.08)
        levels = np.arange(1.0, 10.0, 1.5)
        ax.contour(
            np.radians(p_vals), r_vals, np.ma.masked_invalid(z),
            levels=levels, colors="white", linewidths=0.45, alpha=0.82, zorder=2
        )
        mappable = mesh
    else:
        # Honest empty polar background with subtle a-b planar band (|phi| <= 12 deg)
        band_phi = np.radians(np.linspace(-12.0, 12.0, 60))
        ax.fill_between(band_phi, 2.5, r_max, color="#EEF4FA", alpha=0.85, zorder=0.5)
        ax.plot([0.0, 0.0], [2.5, r_max], color="#888888", lw=0.65, ls="--", zorder=1.0)
        mappable = ScalarMappable(norm=norm, cmap=cm)
        mappable.set_array([])

    family_colors = {
        "OH_X": ps.PALETTE["OH_X"],
        "XH_O": ps.PALETTE["XH_O"],
        "cis": ps.PALETTE["cis"],
    }
    # Carefully fanned non-overlapping callouts around the 0 deg planar ray + stacked 5c at +81.1 deg
    label_offsets: dict[str, tuple[float, float]] = {
        "00": (-16, 18),
        "05": (-6, 26),
        "10": (14, 18),
        "06": (-12, -26),
        "01": (12, -24),
        "02": (18, 8),
        "08": (16, -9),
        "13": (-18, 12),
    }

    for m in minima:
        col = family_colors.get(m["motif_family"], ps.OKABE_ITO["grey"])
        r_m = float(m["R_COM_xyz_A"])
        p_m = float(m["phi_COM_deg"])
        e_m = float(m["dE_wB97XV_kcal"])
        ax.plot(
            np.radians(p_m), r_m, ls="none", marker="*", ms=9.0 if m.get("is_stacked") else 8.2,
            mfc=col, mec="#222222", mew=0.55, zorder=6, clip_on=False
        )
        if m.get("is_stacked", False) or m.get("is_perpendicular_h2s", False):
            ax.plot(
                np.radians(p_m), r_m, ls="none", marker="o", ms=12.0,
                mfc="none", mec=col, mew=0.95, zorder=5.8, clip_on=False
            )
        dx_pt, dy_pt = label_offsets.get(m["short_id"], (10, 8))
        lbl = f"{m['conformer_tag']} (+{p_m:.1f}°)" if m.get("is_stacked") else m["conformer_tag"]
        ax.annotate(
            lbl,
            (np.radians(p_m), r_m),
            xytext=(dx_pt, dy_pt),
            textcoords="offset points",
            fontsize=6.4,
            fontweight="bold",
            color=col,
            ha="center",
            va="center",
            arrowprops={"arrowstyle": "-", "color": "#555555", "lw": 0.45, "shrinkA": 1, "shrinkB": 3},
            zorder=8,
            path_effects=[patheffects.withStroke(linewidth=2.0, foreground="white")],
        )

    for ts in ts_conv:
        r_ts = float(ts["ts_R_A"])
        p_ts = float(ts.get("ts_phi_COM_deg", 0.0))
        ax.plot(
            np.radians(p_ts), r_ts, ls="none", marker="D", ms=5.5,
            mfc=ps.OKABE_ITO["yellow"], mec="black", mew=0.65, zorder=7, clip_on=False
        )
        ax.annotate(
            "TS",
            (np.radians(p_ts), r_ts),
            xytext=(-16, -14),
            textcoords="offset points",
            fontsize=6.0,
            fontweight="bold",
            color="#222222",
            ha="center",
            va="center",
            arrowprops={"arrowstyle": "-", "color": "#555555", "lw": 0.45, "shrinkA": 1, "shrinkB": 3},
            zorder=8,
            path_effects=[patheffects.withStroke(linewidth=1.8, foreground="white")],
        )

    ax.set_ylim(0.0, r_max)
    ax.yaxis.set_major_locator(FixedLocator([3.0, 4.0]))
    ax.set_yticklabels(["3.0 Å", "4.0 Å"], fontsize=6.4, color="#222222")
    for lbl in ax.get_yticklabels():
        lbl.set_path_effects([patheffects.withStroke(linewidth=1.8, foreground="white")])
    ax.set_rlabel_position(135.0)
    ax.set_thetagrids(
        [0, 45, 90, 135, 180, 225, 270, 315],
        labels=["0°", "+45°", "+90°", "+135°", "180°", "−135°", "−90°", "−45°"],
        fontsize=6.8,
    )
    ax.grid(True, color="0.55", lw=0.32, alpha=0.55)
    ax.set_axisbelow(False)
    ax.spines["polar"].set_linewidth(0.75)
    ax.tick_params(axis="x", pad=2.0)

    if not phi_grid.get("available", False):
        ax.text(
            0.50, 0.03,
            PENDING_BANNER,
            transform=ax.transAxes,
            fontsize=5.4,
            fontweight="bold",
            color="#7A4F00",
            ha="center",
            va="bottom",
            zorder=11,
            bbox={"boxstyle": "round,pad=0.18", "facecolor": "#FFF4D6", "edgecolor": "#D99B00", "lw": 0.65, "alpha": 0.95},
        )
        title_str = r"(a) Polar $(R_{\mathrm{COM}},\phi_{\mathrm{COM}})$ — Real Minima/TS Only"
    else:
        n_conv = phi_grid["n_converged"]
        n_val = phi_grid["n_valid_non_clashing"]
        title_str = rf"(a) Polar $(R_{{\mathrm{{COM}}}},\phi_{{\mathrm{{COM}}}})$ PES ({n_conv}/{n_val})"

    ax.set_title(title_str, loc="left", fontsize=8.3, fontweight="bold", pad=13)

    if add_colorbar:
        cb = ax.figure.colorbar(mappable, ax=ax, pad=0.11, fraction=0.052, shrink=0.84, extend="max")
        cb.set_label(r"$\Delta E$ (kcal/mol)", fontsize=7.8)
        cb.outline.set_linewidth(0.6)
        cb.ax.tick_params(direction="in", width=0.6, labelsize=7.0)

    return {"mappable": mappable, "draw_center_diagram": lambda: _draw_center_ac_diagram(ax.figure, ax)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone Layer 2 renderer for Panel F3B(a).")
    ap.add_argument("--datasource", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    ps.use()
    data = json.loads(args.datasource.read_text(encoding="utf-8"))
    fig = plt.figure(figsize=(4.2, 3.8))
    ax = fig.add_subplot(111, projection="polar")
    info = render_panel(ax, data, add_colorbar=True)
    fig.canvas.draw()
    info["draw_center_diagram"]()
    ps.save(fig, args.out_dir / "panel_f3b_a_polar", close=True)
    print(f"OK wrote {args.out_dir / 'panel_f3b_a_polar.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
