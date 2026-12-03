#!/usr/bin/env python3
"""
Layer 2 Panel F3B(b): 3D PES surface / real stationary-point stems in
(R_COM, phi_COM, Delta E) coordinates.

ZERO-MOCK / ANTI-SYNTHESIS: Plots ONLY real extracted isomers and converged TS when
dense phi_COM scan grid is PENDING; automatically renders smoothly-capped 3D trisurf
when phi_grid.available=True.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.tri import Triangulation
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
import numpy as np

from .._common import pubstyle as ps

PENDING_BANNER = "Awaiting Tier 1-4 dense phi_COM scan grid (PENDING)"


def _capped_surface_triangles(z: np.ndarray, vmax: float) -> tuple[np.ndarray, np.ndarray]:
    ok = np.isfinite(z)
    zz_cap = np.where(ok, np.clip(z, 0.0, vmax), np.nan)
    idx = np.arange(z.size).reshape(z.shape)
    tris: list[tuple[int, int, int]] = []
    for i in range(z.shape[0] - 1):
        for j in range(z.shape[1] - 1):
            a, b, c, d = idx[i, j], idx[i + 1, j], idx[i, j + 1], idx[i + 1, j + 1]
            for tri in ((a, b, c), (b, d, c)):
                if all(ok.flat[v] for v in tri):
                    tris.append(tri)
    return zz_cap, np.array(tris, dtype=int)


def render_panel(ax: plt.Axes, data: dict[str, Any]) -> dict[str, Any]:
    """Render Panel F3B(b) onto a 3D Axes."""
    phi_grid = data["phi_grid"]
    minima = data["minima"]
    ts_conv = data["transition_states"]["converged"]
    vmax = 10.0

    family_colors = {
        "OH_X": ps.PALETTE["OH_X"],
        "XH_O": ps.PALETTE["XH_O"],
        "cis": ps.PALETTE["cis"],
    }

    n_tris = 0
    if phi_grid.get("available", False) and len(phi_grid.get("R_A", [])) > 1 and len(phi_grid.get("angle_deg", [])) > 1:
        r_vals = np.array(phi_grid["R_A"], dtype=float)
        p_vals = np.array(phi_grid["angle_deg"], dtype=float)
        z = np.array(
            [[np.nan if v is None else float(v) for v in row] for row in phi_grid["dE_kcal_matrix"]],
            dtype=float,
        )
        pp, rr = np.meshgrid(p_vals, r_vals)
        zz_cap, tris = _capped_surface_triangles(z, vmax)
        n_tris = len(tris)
        ax.plot_trisurf(
            Triangulation(pp.ravel(), rr.ravel(), tris),
            np.nan_to_num(zz_cap.ravel(), nan=vmax),
            cmap="viridis",
            vmin=0.0,
            vmax=vmax,
            linewidth=0.16,
            edgecolor="#3A3A3A",
            antialiased=True,
            alpha=0.92,
        )

    # Always plot real extracted isomers and converged TS as 3D points + drop stems
    for m in minima:
        col = family_colors.get(m["motif_family"], ps.OKABE_ITO["grey"])
        p_m = float(m["phi_COM_deg"])
        r_m = float(m["R_COM_xyz_A"])
        e_m = float(m["dE_wB97XV_kcal"])
        ax.plot([p_m, p_m], [r_m, r_m], [0.0, e_m], color=col, lw=0.85, ls=":", alpha=0.75)
        ax.scatter(
            [p_m], [r_m], [e_m],
            marker="*", s=78 if m.get("is_stacked") else 58,
            c=[col], edgecolors="#222222", linewidths=0.5, depthshade=False, zorder=6,
        )
        if m["short_id"] in ("00", "01", "02", "08", "10", "13"):
            dz = 0.90 if m["short_id"] == "10" else (0.55 if m["short_id"] != "02" else 0.70)
            dx = -6.0 if m["short_id"] == "13" else (14.0 if m["short_id"] == "10" else 3.0)
            ax.text(
                p_m + dx, r_m, e_m + dz, m["conformer_tag"],
                fontsize=6.0, fontweight="bold", color=col, ha="center", va="bottom",
            )

    for ts in ts_conv:
        p_ts = float(ts.get("ts_phi_COM_deg", 0.0))
        r_ts = float(ts["ts_R_A"])
        e_ts = float(ts["barrier_kcal"])
        ax.plot([p_ts, p_ts], [r_ts, r_ts], [0.0, e_ts], color="#8C7A00", lw=0.8, ls=":")
        ax.scatter(
            [p_ts], [r_ts], [e_ts],
            marker="D", s=34, c=[ps.OKABE_ITO["yellow"]], edgecolors="black",
            linewidths=0.6, depthshade=False, zorder=7,
        )

    ax.set_xlim(-90.0, 90.0)
    ax.set_ylim(2.8, 4.8)
    ax.set_zlim(0.0, vmax)
    ax.set_xticks([-90, -45, 0, 45, 90])
    ax.set_yticks([3.0, 3.6, 4.2, 4.8])
    ax.set_zticks([0, 2, 4, 6, 8, 10])
    ax.set_xlabel(r"$\phi_{\mathrm{COM}}$ ($^\circ$)", fontsize=7.4, labelpad=-2)
    ax.set_ylabel(r"$R_{\mathrm{COM}}$ ($\mathrm{\AA}$)", fontsize=7.4, labelpad=-2)
    ax.set_zlabel(r"$\Delta E$ (kcal/mol)", fontsize=7.4, labelpad=-3)
    ax.tick_params(labelsize=6.5, pad=0)
    ax.view_init(elev=27, azim=-56)
    ax.xaxis.pane.fill = False
    ax.yaxis.pane.fill = False
    ax.zaxis.pane.fill = False

    if not phi_grid.get("available", False):
        ax.text2D(
            0.50, 0.93,
            PENDING_BANNER,
            transform=ax.transAxes,
            fontsize=5.4,
            fontweight="bold",
            color="#7A4F00",
            ha="center",
            va="top",
            bbox={"boxstyle": "round,pad=0.18", "facecolor": "#FFF4D6", "edgecolor": "#D99B00", "lw": 0.65, "alpha": 0.95},
        )
        title_str = r"(b) 3D $(R_{\mathrm{COM}},\phi_{\mathrm{COM}},\Delta E)$ — Real Points"
    else:
        title_str = r"(b) 3D $(R_{\mathrm{COM}},\phi_{\mathrm{COM}})$ Surface ($\Delta E \leq 10$ kcal/mol)"

    ax.set_title(title_str, loc="left", fontsize=8.3, fontweight="bold", pad=4)
    return {"n_triangles": n_tris, "n_minima": len(minima)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone Layer 2 renderer for Panel F3B(b).")
    ap.add_argument("--datasource", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    ps.use()
    data = json.loads(args.datasource.read_text(encoding="utf-8"))
    fig = plt.figure(figsize=(4.0, 3.6))
    ax = fig.add_subplot(111, projection="3d")
    render_panel(ax, data)
    ps.save(fig, args.out_dir / "panel_f3b_b_3d", close=True)
    print(f"OK wrote {args.out_dir / 'panel_f3b_b_3d.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
