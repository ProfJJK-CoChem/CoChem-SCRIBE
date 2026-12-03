#!/usr/bin/env python3
"""
Layer 2 Panel F3A(a): Polar (R_COM, theta_COM) PES map with central HCOOH a-b plane
orientation inset, all real extracted HCOOH...H2S minima, and real converged TS.

ZERO mocks, ZERO synthetic data, ZERO random numbers.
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
from matplotlib.patches import Arc, Circle, FancyArrowPatch
from matplotlib.ticker import FixedLocator
import numpy as np

from .._common import pubstyle as ps


def _centres_to_edges(c: np.ndarray) -> np.ndarray:
    mid = 0.5 * (c[1:] + c[:-1])
    return np.concatenate([[c[0] - (mid[0] - c[0])], mid, [c[-1] + (c[-1] - mid[-1])]])


def _draw_center_ab_diagram(fig: plt.Figure, ax_polar: plt.Axes) -> None:
    """Draw HCOOH monomer orientation diagram (a-b principal plane) inside the inner disk."""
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

    # Reference C=O vertical axis (theta_COM = 0 deg, North)
    ax_in.plot([0.0, 0.0], [0.0, 1.22], color="#555555", lw=0.65, ls="--", zorder=2)
    ax_in.text(0.07, 1.14, r"$0^\circ$", fontsize=5.8, color="#333333", ha="left", va="center", zorder=6)

    c_pos = (0.0, 0.0)
    o_carb = (0.0, 0.46)
    o_hyd = (-0.42, -0.24)
    h_hyd = (-0.68, 0.04)
    h_c = (0.38, -0.24)

    th0 = np.radians(64.24)
    r_s = 1.04
    s_pos = (-r_s * np.sin(th0), r_s * np.cos(th0))
    h_s1 = (s_pos[0] + 0.34, s_pos[1] + 0.14)
    h_s2 = (s_pos[0] - 0.16, s_pos[1] + 0.32)

    for p1, p2, lw in [
        (c_pos, o_carb, 1.7),
        (c_pos, o_hyd, 1.2),
        (o_hyd, h_hyd, 1.0),
        (c_pos, h_c, 1.0),
        (s_pos, h_s1, 1.0),
        (s_pos, h_s2, 1.0),
    ]:
        ax_in.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#333333", lw=lw, zorder=3)

    ax_in.plot([h_hyd[0], s_pos[0]], [h_hyd[1], s_pos[1]], color="#0072B2", lw=0.85, ls=":", zorder=3)
    ax_in.plot([h_s1[0], o_carb[0]], [h_s1[1], o_carb[1]], color="#0072B2", lw=0.85, ls=":", zorder=3)

    arr = FancyArrowPatch(
        c_pos, s_pos, arrowstyle="-|>", mutation_scale=7.0,
        color="#D55E00", lw=1.1, shrinkA=3, shrinkB=5, zorder=5
    )
    ax_in.add_patch(arr)
    ax_in.text(
        -0.46, 0.30, r"$R_{\mathrm{COM}}$", fontsize=5.8, fontweight="bold", color="#D55E00",
        ha="center", va="center", zorder=7,
        path_effects=[patheffects.withStroke(linewidth=1.8, foreground="white")],
    )

    arc = Arc((0.0, 0.0), 0.72, 0.72, angle=0.0, theta1=90.0, theta2=90.0 + 64.24,
              color="#0072B2", lw=1.0, zorder=5)
    ax_in.add_patch(arc)
    ax_in.text(
        -0.23, 0.56, r"$\theta_{\mathrm{COM}}$", fontsize=5.8, fontweight="bold", color="#0072B2",
        ha="center", va="center", zorder=7,
        path_effects=[patheffects.withStroke(linewidth=1.8, foreground="white")],
    )

    atoms = [
        (c_pos, 0.11, "#666666", "C", "white"),
        (o_carb, 0.11, "#CC3311", "O", "white"),
        (o_hyd, 0.11, "#CC3311", "O", "white"),
        (h_hyd, 0.075, "#F2F2F2", "", "black"),
        (h_c, 0.075, "#F2F2F2", "", "black"),
        (s_pos, 0.135, "#E69F00", "S", "black"),
        (h_s1, 0.07, "#F2F2F2", "", "black"),
        (h_s2, 0.07, "#F2F2F2", "", "black"),
    ]
    for (ax_x, ax_y), rad, col, sym, tcol in atoms:
        ax_in.add_patch(Circle((ax_x, ax_y), rad, facecolor=col, edgecolor="#222222", lw=0.55, zorder=6))
        if sym:
            ax_in.text(ax_x, ax_y, sym, fontsize=4.6, fontweight="bold", color=tcol,
                       ha="center", va="center", zorder=7)

    ax_in.text(0.0, -0.78, r"HCOOH $a$–$b$ Plane", fontsize=5.6, fontweight="bold",
               color="#222222", ha="center", va="center", zorder=7)
    ax_in.text(0.0, -1.03, r"$\mathrm{C=O}: 0^\circ,\ \mathrm{OH}: 90^\circ$", fontsize=5.1,
               color="#444444", ha="center", va="center", zorder=7)


def render_panel(ax: plt.Axes, data: dict[str, Any], *, add_colorbar: bool = True) -> dict[str, Any]:
    """Render Panel F3A(a) onto a polar Axes."""
    grid = data["theta_grid"]
    minima = data["minima"]
    ts_conv = data["transition_states"]["converged"]

    r_vals = np.array(grid["R_A"], dtype=float)
    t_vals = np.array(grid["theta_deg"], dtype=float)
    z = np.array([[np.nan if v is None else float(v) for v in row] for row in grid["dE_kcal_matrix"]], dtype=float)

    vmin, vmax = 0.0, 10.0
    cm = matplotlib.colormaps["viridis"].with_extremes(bad="#DCDCDC")

    t_edges = _centres_to_edges(t_vals)
    sub = 5
    t_fine = np.concatenate(
        [np.linspace(t_edges[i], t_edges[i + 1], sub + 1)[:-1] for i in range(t_edges.size - 1)]
        + [t_edges[-1:]]
    )
    z_fine = np.ma.masked_invalid(np.repeat(z, sub, axis=1))
    r_edges = _centres_to_edges(r_vals)
    r_edges[0] = max(r_edges[0], 0.0)

    ax.set_theta_zero_location("N")
    ax.set_theta_direction(1)
    mesh = ax.pcolormesh(
        np.radians(t_fine), r_edges, z_fine, cmap=cm, norm=Normalize(vmin, vmax),
        shading="flat", zorder=1
    )
    mesh.set_edgecolor("face")
    mesh.set_linewidth(0.08)

    t_c = np.append(t_vals, t_vals[0] + 360.0)
    z_c = np.hstack([z, z[:, :1]])
    levels = np.arange(1.0, 10.0, 1.5)
    ax.contour(np.radians(t_c), r_vals, np.ma.masked_invalid(z_c), levels=levels,
               colors="white", linewidths=0.45, alpha=0.82, zorder=2)

    family_colors = {
        "OH_X": ps.PALETTE["OH_X"],
        "XH_O": ps.PALETTE["XH_O"],
        "cis": ps.PALETTE["cis"],
    }
    label_offsets = {
        "00": (13, -10),
        "01": (13, -10),
        "02": (13, -5),
        "05": (-13, 12),
        "06": (-12, 12),
        "08": (-13, -7),
        "10": (-16, -2),
        "13": (-13, -11),
    }
    for m in minima:
        col = family_colors.get(m["motif_family"], ps.OKABE_ITO["grey"])
        r_m = float(m["R_COM_xyz_A"])
        t_m = float(m["theta_COM_ab_deg"])
        ax.plot(np.radians(t_m), r_m, ls="none", marker="*", ms=8.5,
                mfc=col, mec="white", mew=0.75, zorder=6, clip_on=False)
        if m.get("is_stacked", False):
            ax.plot(np.radians(t_m), r_m, ls="none", marker="o", ms=11.5,
                    mfc="none", mec="white", mew=0.95, zorder=5.8, clip_on=False)
        dx_pt, dy_pt = label_offsets.get(m["short_id"], (8, 5))
        tag = f"{m['conformer_tag']}*" if m.get("is_stacked", False) else m["conformer_tag"]
        ax.annotate(
            tag,
            (np.radians(t_m), r_m),
            xytext=(dx_pt, dy_pt),
            textcoords="offset points",
            fontsize=6.8,
            fontweight="bold",
            color=col,
            ha="center",
            va="center",
            zorder=8,
            path_effects=[patheffects.withStroke(linewidth=2.2, foreground="white")],
        )

    for ts in ts_conv:
        ax.plot(
            np.radians(float(ts["ts_theta_deg"])), float(ts["ts_R_A"]),
            ls="none", marker="D", ms=5.5, mfc=ps.OKABE_ITO["yellow"],
            mec="black", mew=0.65, zorder=7, clip_on=False
        )
        ax.annotate(
            "TS",
            (np.radians(float(ts["ts_theta_deg"])), float(ts["ts_R_A"])),
            xytext=(13, 7),
            textcoords="offset points",
            fontsize=6.2,
            fontweight="bold",
            color="#222222",
            ha="center",
            va="center",
            zorder=8,
            path_effects=[patheffects.withStroke(linewidth=2.0, foreground="white")],
        )

    ax.set_ylim(0.0, float(r_edges[-1]))
    ax.yaxis.set_major_locator(FixedLocator([3.0, 4.0]))
    ax.set_yticklabels(["3.0 Å", "4.0 Å"], fontsize=6.4, color="#222222")
    for lbl in ax.get_yticklabels():
        lbl.set_path_effects([patheffects.withStroke(linewidth=1.8, foreground="white")])
    ax.set_rlabel_position(22.5)
    ax.set_thetagrids(np.arange(0, 360, 45), fontsize=7.2)
    ax.grid(True, color="0.55", lw=0.32, alpha=0.55)
    ax.set_axisbelow(False)
    ax.spines["polar"].set_linewidth(0.75)
    ax.tick_params(axis="x", pad=2.0)

    n_conv = grid["n_converged"]
    n_val = grid["n_valid_non_clashing"]
    ax.set_title(
        rf"(a) Polar $(R_{{\mathrm{{COM}}}},\theta_{{\mathrm{{COM}}}})$ PES — $\omega$B97X-V ({n_conv}/{n_val})",
        loc="left", fontsize=8.3, fontweight="bold", pad=13
    )

    if add_colorbar:
        cb = ax.figure.colorbar(mesh, ax=ax, pad=0.11, fraction=0.052, shrink=0.84, extend="max")
        cb.set_label(r"$\Delta E$ (kcal/mol)", fontsize=7.8)
        cb.outline.set_linewidth(0.6)
        cb.ax.tick_params(direction="in", width=0.6, labelsize=7.0)

    return {"mesh": mesh, "draw_center_diagram": lambda: _draw_center_ab_diagram(ax.figure, ax)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone Layer 2 renderer for Panel F3A(a).")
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
    ps.save(fig, args.out_dir / "panel_f3a_a_polar", close=True)
    print(f"OK wrote {args.out_dir / 'panel_f3a_a_polar.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
