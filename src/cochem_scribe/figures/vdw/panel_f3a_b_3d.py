#!/usr/bin/env python3
"""
Layer 2 Panel F3A(b): Smoothly-capped 3D PES surface in (R_COM, theta_COM, Delta E)
coordinates (Delta E <= 10 kcal/mol).

ZERO mocks, ZERO synthetic data, ZERO random numbers.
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


def _capped_surface_triangles(z: np.ndarray, vmax: float) -> tuple[np.ndarray, np.ndarray]:
    """Wrap theta=360 and smoothly cap finite energies at vmax (10.0 kcal/mol)."""
    zz = np.concatenate([z, z[:, :1]], axis=1)
    ok = np.isfinite(zz)
    zz_cap = np.where(ok, np.clip(zz, 0.0, vmax), np.nan)
    idx = np.arange(zz.size).reshape(zz.shape)
    tris: list[tuple[int, int, int]] = []
    for i in range(zz.shape[0] - 1):
        for j in range(zz.shape[1] - 1):
            a, b, c, d = idx[i, j], idx[i + 1, j], idx[i, j + 1], idx[i + 1, j + 1]
            for tri in ((a, b, c), (b, d, c)):
                if all(ok.flat[v] for v in tri):
                    tris.append(tri)
    return zz_cap, np.array(tris, dtype=int)


def render_panel(ax: plt.Axes, data: dict[str, Any]) -> dict[str, Any]:
    """Render Panel F3A(b) smoothly-capped 3D PES onto a 3D Axes."""
    grid = data["theta_grid"]
    r_vals = np.array(grid["R_A"], dtype=float)
    t_vals = np.array(grid["theta_deg"], dtype=float)
    z = np.array([[np.nan if v is None else float(v) for v in row] for row in grid["dE_kcal_matrix"]], dtype=float)

    vmax = 10.0
    tt, rr = np.meshgrid(np.append(t_vals, 360.0), r_vals)
    zz_cap, tris = _capped_surface_triangles(z, vmax)

    surf = ax.plot_trisurf(
        Triangulation(tt.ravel(), rr.ravel(), tris),
        np.nan_to_num(zz_cap.ravel(), nan=vmax),
        cmap="viridis",
        vmin=0.0,
        vmax=vmax,
        linewidth=0.16,
        edgecolor="#3A3A3A",
        antialiased=True,
        alpha=0.96,
    )
    ax.set_xlim(0.0, 360.0)
    ax.set_ylim(float(r_vals[0]), float(r_vals[-1]))
    ax.set_zlim(0.0, vmax)
    ax.set_xticks([0, 90, 180, 270, 360])
    ax.set_yticks([3.0, 3.6, 4.2, 4.8])
    ax.set_zticks([0, 2, 4, 6, 8, 10])
    ax.set_xlabel(r"$\theta_{\mathrm{COM}}$ ($^\circ$)", fontsize=7.4, labelpad=-2)
    ax.set_ylabel(r"$R_{\mathrm{COM}}$ ($\mathrm{\AA}$)", fontsize=7.4, labelpad=-2)
    ax.set_zlabel(r"$\Delta E$ (kcal/mol)", fontsize=7.4, labelpad=-3)
    ax.tick_params(labelsize=6.5, pad=0)
    ax.view_init(elev=27, azim=-56)
    ax.xaxis.pane.fill = False
    ax.yaxis.pane.fill = False
    ax.zaxis.pane.fill = False
    ax.set_title(
        r"(b) 3D $(R_{\mathrm{COM}},\theta_{\mathrm{COM}})$ Surface ($\Delta E \leq 10$ kcal/mol)",
        loc="left", fontsize=8.3, fontweight="bold", pad=4
    )
    return {"surf": surf, "n_triangles": len(tris)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone Layer 2 renderer for Panel F3A(b).")
    ap.add_argument("--datasource", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    ps.use()
    data = json.loads(args.datasource.read_text(encoding="utf-8"))
    fig = plt.figure(figsize=(4.0, 3.6))
    ax = fig.add_subplot(111, projection="3d")
    render_panel(ax, data)
    ps.save(fig, args.out_dir / "panel_f3a_b_3d", close=True)
    print(f"OK wrote {args.out_dir / 'panel_f3a_b_3d.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
