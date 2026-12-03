#!/usr/bin/env python3
"""
Layer 2 Panel F3C(b): 3D PES surface (projection='3d') over
(theta_COM, phi_COM, E_rel).

Auto-plots a smoothly-capped 3D triangulated surface when a real Tier 1-4 dense
2D (theta_COM, phi_COM) scan grid is supplied; otherwise plots ONLY real
extracted minima (with drop-lines to Delta E = 0), converged TS saddle, and
the real phi_COM=0 deg 15-deg valley curve, with an honest PENDING annotation.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.tri import Triangulation
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
import numpy as np

from .._common import pubstyle as ps


def _capped_surface_triangles(z: np.ndarray, vmax: float) -> tuple[np.ndarray, np.ndarray]:
    """Triangulate finite grid cells capped at vmax (omitting NaNs)."""
    ok = np.isfinite(z)
    z_cap = np.where(ok, np.clip(z, 0.0, vmax), np.nan)
    idx = np.arange(z.size).reshape(z.shape)
    tris: list[tuple[int, int, int]] = []
    for i in range(z.shape[0] - 1):
        for j in range(z.shape[1] - 1):
            a, b, c, d = idx[i, j], idx[i + 1, j], idx[i, j + 1], idx[i + 1, j + 1]
            for tri in ((a, b, c), (b, d, c)):
                if all(ok.flat[v] for v in tri):
                    tris.append(tri)
    return z_cap, np.array(tris, dtype=int)


def render_panel(ax: plt.Axes, data: dict[str, Any]) -> dict[str, Any]:
    """Render Panel F3C(b) 3D PES over (theta_COM, phi_COM, Delta E)."""
    minima = data["minima"]
    ts_conv = data["transition_states"]["converged"]
    valley = data["in_plane_valley"]
    dense = data.get("dense_angle_grid", {})

    vmax = 10.0
    cm = matplotlib.colormaps["viridis"]
    norm = Normalize(0.0, vmax)

    has_dense = (
        dense.get("status") == "REAL"
        and len(dense.get("theta_deg", [])) >= 2
        and len(dense.get("phi_deg", [])) >= 2
        and len(dense.get("dE_kcal_matrix", [])) == len(dense.get("phi_deg", []))
    )

    n_triangles = 0
    if has_dense:
        t_vals = np.asarray(dense["theta_deg"], dtype=float)
        p_vals = np.asarray(dense["phi_deg"], dtype=float)
        z = np.array(
            [[np.nan if v is None else float(v) for v in row] for row in dense["dE_kcal_matrix"]],
            dtype=float,
        )
        tt, pp = np.meshgrid(t_vals, p_vals)
        z_cap, tris = _capped_surface_triangles(z, vmax)
        n_triangles = len(tris)
        if n_triangles > 0:
            ax.plot_trisurf(
                Triangulation(tt.ravel(), pp.ravel(), tris),
                np.nan_to_num(z_cap.ravel(), nan=vmax),
                cmap="viridis",
                vmin=0.0,
                vmax=vmax,
                linewidth=0.16,
                edgecolor="#3A3A3A",
                antialiased=True,
                alpha=0.92,
            )
    else:
        # Plot ONLY real phi_COM=0 15-deg valley curve in 3D space (zero synthetic surface)
        v_th = np.append(np.asarray(valley["theta_COM_deg"], dtype=float), 360.0)
        v_de = np.append(np.asarray(valley["dE_kcal"], dtype=float), float(valley["dE_kcal"][0]))
        v_ph = np.zeros_like(v_th)
        ax.plot(v_th, v_ph, v_de, color="#1B365D", lw=1.25, zorder=3)
        ax.scatter(
            v_th[:-1], v_ph[:-1], v_de[:-1],
            c=v_de[:-1], cmap=cm, norm=norm,
            s=14, edgecolors="#222222", linewidths=0.3, depthshade=False, zorder=4,
        )

        ax.text2D(
            0.50, 0.91,
            "Awaiting Tier 1-4 dense ($\\theta_{\\mathrm{COM}}$, $\\phi_{\\mathrm{COM}}$) scan grid (PENDING)",
            transform=ax.transAxes,
            fontsize=5.4,
            fontweight="bold",
            color="#7A4F00",
            ha="center",
            va="center",
            bbox={
                "boxstyle": "round,pad=0.22",
                "facecolor": "#FFF6DB",
                "edgecolor": "#D99B00",
                "lw": 0.7,
                "alpha": 0.95,
            },
        )

    family_colors = {
        "OH_X": ps.PALETTE["OH_X"],
        "XH_O": ps.PALETTE["XH_O"],
        "cis": ps.PALETTE["cis"],
    }

    # Plot all 8 real extracted minima with vertical drop-lines to Delta E = 0
    label_3d_offsets: dict[str, tuple[float, float, float]] = {
        "00": (-24.0, -20.0, 1.05),
        "01": (16.0, -26.0, 1.15),
        "02": (10.0, 12.0, 0.60),
        "05": (-20.0, 12.0, 0.65),
        "06": (14.0, 14.0, 0.60),
        "08": (-14.0, -18.0, 0.60),
        "10": (12.0, 18.0, 0.65),
        "13": (-42.0, -6.0, 0.65),
    }

    for m in minima:
        sid = m["short_id"]
        col = family_colors.get(m["motif_family"], ps.OKABE_ITO["grey"])
        th = float(m["theta_COM_deg"])
        ph = float(m["phi_COM_deg"])
        de = float(m["dE_DLPNO_CBS_kcal"])
        ax.plot([th, th], [ph, ph], [0.0, de], color=col, lw=0.75, ls=":", alpha=0.80, zorder=4)
        ax.scatter(
            [th], [ph], [de],
            marker="*", s=62, c=[col], edgecolors="black", linewidths=0.45,
            depthshade=False, zorder=6,
        )
        dth, dph, dze = label_3d_offsets.get(sid, (8.0, 8.0, 0.5))
        if sid in ("00", "01", "02", "08", "13"):
            tag = f"{m['conformer_tag']}" if sid != "13" else "5c (+81°)"
            ax.text(
                th + dth, ph + dph, de + dze, tag,
                fontsize=5.8, fontweight="bold", color=col, ha="center", va="bottom",
            )

    for ts in ts_conv:
        th_ts = float(ts["theta_COM_deg"])
        ph_ts = float(ts["phi_COM_deg"])
        e_ts = float(ts["barrier_kcal"])
        ax.scatter(
            [th_ts], [ph_ts], [e_ts],
            marker="D", s=26, c=[ps.OKABE_ITO["yellow"]], edgecolors="black",
            linewidths=0.6, depthshade=False, zorder=7,
        )

    ax.set_xlim(0.0, 360.0)
    ax.set_ylim(-90.0, 90.0)
    ax.set_zlim(0.0, vmax)
    ax.set_xticks([0, 90, 180, 270, 360])
    ax.set_yticks([-90, -45, 0, 45, 90])
    ax.set_zticks([0, 2, 4, 6, 8, 10])
    ax.set_xlabel(r"$\theta_{\mathrm{COM}}$ ($^\circ$)", fontsize=7.2, labelpad=-2)
    ax.set_ylabel(r"$\phi_{\mathrm{COM}}$ ($^\circ$)", fontsize=7.2, labelpad=-2)
    ax.set_zlabel(r"$\Delta E$ (kcal/mol)", fontsize=7.2, labelpad=-3)
    ax.tick_params(labelsize=6.3, pad=0)
    ax.view_init(elev=25, azim=-56)
    ax.xaxis.pane.fill = False
    ax.yaxis.pane.fill = False
    ax.zaxis.pane.fill = False

    ax.set_title(
        r"(b) 3D Surface over ($\theta_{\mathrm{COM}}$, $\phi_{\mathrm{COM}}$, $\Delta E$)",
        loc="left", fontsize=8.3, fontweight="bold", pad=4,
    )
    return {"mode": "REAL_DENSE" if has_dense else "PENDING_SPARSE", "n_triangles": n_triangles}


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone Layer 2 renderer for Panel F3C(b).")
    ap.add_argument("--datasource", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    ps.use()
    data = json.loads(args.datasource.read_text(encoding="utf-8"))
    fig = plt.figure(figsize=(4.0, 3.6))
    ax = fig.add_subplot(111, projection="3d")
    render_panel(ax, data)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    ps.save(fig, args.out_dir / "panel_f3c_b_3d_angles", dpi=300, close=True)
    print(f"OK wrote {args.out_dir / 'panel_f3c_b_3d_angles.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
