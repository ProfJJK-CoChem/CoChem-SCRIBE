"""
Layer 2 Panel Module: F_S3(a) — 298 K -> 2 K Supersonic-Jet Relaxation Network.
Plots real DLPNO-CCSD(T1)/CBS Delta E_0 levels, 298 K Boltzmann populations,
and dipole moments separated into trans-HCOOH and cis-HCOOH manifolds, with
honest NEB barrier PENDING labels (zero fabricated barrier heights).
"""
from __future__ import annotations

from typing import Any

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

from .._common import pubstyle as ps


def render_jet_network(ax: plt.Axes, data: dict[str, Any]) -> None:
    """Render Panel (a): 298 K -> 2 K supersonic-jet relaxation & kinetic trapping network."""
    isomers = data["isomers"]
    trans = sorted(
        [r for r in isomers if r["hcooh_form"] == "trans"],
        key=lambda r: r["energetics"]["dE_0_DLPNO_kcal"],
    )
    cis = sorted(
        [r for r in isomers if r["hcooh_form"] == "cis"],
        key=lambda r: r["energetics"]["dE_0_DLPNO_kcal"],
    )

    ax.grid(axis="y", color="0.9", lw=0.45, ls="--", zorder=0)

    # Background manifold shading (well-separated x zones)
    ax.axvspan(-0.55, 1.98, color="#F3F8FC", alpha=0.8, zorder=0)
    ax.axvspan(2.42, 4.75, color="#FDF6F3", alpha=0.8, zorder=0)

    # High cis <-> trans torsional kinetic trapping wall (schematic; dimer NEB PENDING)
    wall = Rectangle(
        (2.02, -0.38),
        0.36,
        7.58,
        facecolor="#EAEAEA",
        edgecolor="0.5",
        linewidth=0.8,
        linestyle="--",
        hatch="///",
        zorder=1,
    )
    ax.add_patch(wall)
    ax.text(
        2.20,
        3.40,
        "High cis/trans barrier\n(kinetic trapping;\ndimer NEB PENDING)",
        ha="center",
        va="center",
        rotation=90,
        fontsize=6.6,
        fontweight="bold",
        color="0.3",
        bbox={"boxstyle": "round,pad=0.14", "facecolor": "white", "edgecolor": "none", "alpha": 0.92},
        zorder=4,
    )

    # Plot trans-HCOOH levels (x = 0.42)
    x_trans = 0.42
    bar_w = 0.50
    for r in trans:
        e0 = float(r["energetics"]["dE_0_DLPNO_kcal"])
        w298 = float(r["jet_kinetics"]["w_298K"]) * 100.0
        col = ps.motif_color(r["motif_family"])
        sid = r["short_id"]
        mu = float(r["geometry_dipole_vib"]["mu_tot_D"])
        ax.hlines(e0, x_trans - bar_w / 2.0, x_trans + bar_w / 2.0, colors=col, lw=2.6, zorder=3)
        lbl = f"{sid}\n{w298:.1f}%, {mu:.2f} D" if w298 >= 1.0 else f"{sid}\n{w298:.2f}%, {mu:.2f} D"
        ax.text(x_trans + bar_w / 2.0 + 0.08, e0, lbl, va="center", ha="left", fontsize=6.7, color="0.12")

    # Narrow-barrier relaxation arrows within trans manifold (schematic)
    for e_hi, e_lo in [(trans[2]["energetics"]["dE_0_DLPNO_kcal"], trans[1]["energetics"]["dE_0_DLPNO_kcal"]),
                       (trans[1]["energetics"]["dE_0_DLPNO_kcal"], trans[0]["energetics"]["dE_0_DLPNO_kcal"])]:
        arr = FancyArrowPatch(
            (x_trans - 0.16, e_hi - 0.08),
            (x_trans - 0.16, e_lo + 0.10),
            connectionstyle="arc3,rad=0.25",
            arrowstyle="-|>",
            mutation_scale=8.5,
            lw=0.95,
            color=ps.OKABE_ITO["blue"],
            ls="--",
            zorder=4,
        )
        ax.add_patch(arr)
    ax.text(-0.18, 1.35, "Jet cool\n(NEB\nPEND)", fontsize=6.2, ha="center", va="center", color=ps.OKABE_ITO["blue"])

    # Plot cis-HCOOH levels (x = 2.95) with de-overlapped labels
    x_cis = 2.95
    cis_label_y = {
        "Iso-08": 4.35,
        "Iso-06": 5.50,
        "Iso-05": 6.00,
        "Iso-10": 6.46,
        "Iso-13": 6.92,
    }
    for r in cis:
        e0 = float(r["energetics"]["dE_0_DLPNO_kcal"])
        w298 = float(r["jet_kinetics"]["w_298K"]) * 100.0
        col = ps.motif_color(r["motif_family"])
        sid = r["short_id"]
        mu = float(r["geometry_dipole_vib"]["mu_tot_D"])
        ax.hlines(e0, x_cis - bar_w / 2.0, x_cis + bar_w / 2.0, colors=col, lw=2.4, zorder=3)
        ly = cis_label_y.get(sid, e0)
        if abs(ly - e0) > 0.05:
            ax.plot([x_cis + bar_w / 2.0, x_cis + bar_w / 2.0 + 0.08], [e0, ly], color="0.5", lw=0.5, zorder=2)
        if sid == "Iso-08":
            lbl = f"{sid} ({mu:.2f} D)\ncis trap: 0.076%"
            ax.text(x_cis + bar_w / 2.0 + 0.10, ly, lbl, va="center", ha="left", fontsize=6.8,
                    fontweight="bold", color=ps.OKABE_ITO["vermillion"])
        else:
            lbl = f"{sid} ({w298:.4f}%)"
            ax.text(x_cis + bar_w / 2.0 + 0.10, ly, lbl, va="center", ha="left", fontsize=6.5, color="0.2")

    # Relaxation arrow inside cis manifold toward Iso-08
    arr_cis = FancyArrowPatch(
        (x_cis - 0.16, 5.72),
        (x_cis - 0.16, 4.46),
        connectionstyle="arc3,rad=0.22",
        arrowstyle="-|>",
        mutation_scale=8.5,
        lw=0.95,
        color=ps.OKABE_ITO["vermillion"],
        ls="--",
        zorder=4,
    )
    ax.add_patch(arr_cis)

    # Clean non-overlapping two-line manifold headers above y = 7.35
    ax.text(0.72, 7.98, "trans-HCOOH manifold\n(99.92% @ 298 K)", ha="center", va="top",
            fontsize=7.2, fontweight="bold", color=ps.OKABE_ITO["blue"])
    ax.text(3.58, 7.98, "cis-HCOOH manifold\n(0.076% @ 298 K)", ha="center", va="top",
            fontsize=7.2, fontweight="bold", color=ps.OKABE_ITO["vermillion"])

    ax.set_xlim(-0.55, 4.75)
    ax.set_ylim(-0.48, 8.20)
    ax.set_xticks([])
    ax.set_ylabel(r"DLPNO-CCSD(T1)/CBS $\Delta E_0$ ($\mathrm{kcal\ mol^{-1}}$)", fontsize=8.8)
    ax.set_title(r"(a) 298 K $\to$ 2 K Jet Relaxation & Trapping", fontsize=9.3, pad=6)
