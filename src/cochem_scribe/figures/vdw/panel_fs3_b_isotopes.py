"""
Layer 2 Panel Module: F_S3(b) — Predicted Visible Isotopologue Populations &
Relative CP-FTMW Signal (Parent, 34S, 13C, 18O, D-enriched 50%) vs. FTMW S/N floor.
Computed from real T1A DLPNO Boltzmann weights, real T2B dipole moments, and IUPAC abundances.
"""
from __future__ import annotations

from typing import Any

import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

from .._common import pubstyle as ps


SPECIES_ORDER = [
    ("Parent", "Parent"),
    ("D-enriched (50%)", "D (50%)"),
    ("34S", r"$^{34}\mathrm{S}$"),
    ("13C", r"$^{13}\mathrm{C}$"),
    ("18O (single site)", r"$^{18}\mathrm{O}$"),
]

def _conformer_order() -> list[tuple[str, str, str]]:
    return [
        ("Iso-00", "Iso-00 (2 K global)", ps.PALETTE["OH_X"]),
        ("Iso-01", "Iso-01 (298 K UB)", ps.PALETTE["XH_O"]),
        ("Iso-02", "Iso-02 (298 K UB)", ps.OKABE_ITO["sky_blue"]),
        ("Iso-08", "Iso-08 (2 K cis-trap)", ps.PALETTE["cis"]),
    ]


def render_isotopologues(ax: plt.Axes, data: dict[str, Any]) -> None:
    """Render Panel (b): Relative CP-FTMW isotopologue intensities vs S/N detection floor."""
    rows = data["isotopologues"]
    floor_rel = float(data["constants"]["ftmw_rel_sn_floor"])

    lookup = {(r["short_id"], r["isotopologue"]): r for r in rows}
    x = np.arange(len(SPECIES_ORDER), dtype=float)
    n_conf = len(_conformer_order())
    width = 0.19

    ax.grid(axis="y", which="major", color="0.88", lw=0.45, ls="--", zorder=0)

    # Shaded below-floor region
    ax.axhspan(1e-6, floor_rel, color="#F3F3F3", alpha=0.85, zorder=0)
    ax.axhline(floor_rel, color=ps.OKABE_ITO["black"], lw=1.05, ls="--", zorder=4)
    ax.text(
        len(SPECIES_ORDER) - 0.52,
        floor_rel * 1.25,
        r"CP-FTMW S/N floor ($10^{-3}$)",
        ha="right",
        va="bottom",
        fontsize=7.2,
        fontweight="bold",
        color="0.15",
        bbox={"boxstyle": "round,pad=0.12", "facecolor": "white", "edgecolor": "none", "alpha": 0.85},
        zorder=5,
    )

    for j, (sid, leg_lbl, col) in enumerate(_conformer_order()):
        offsets = (j - (n_conf - 1) / 2.0) * width
        vals = [max(float(lookup[(sid, sp_key)]["ftmw_rel_signal"]), 1e-6) for sp_key, _ in SPECIES_ORDER]
        hatch = "//" if sid in ("Iso-01", "Iso-02") else None
        ax.bar(
            x + offsets,
            vals,
            width=width * 0.92,
            color=col,
            edgecolor="black",
            linewidth=0.45,
            hatch=hatch,
            alpha=0.92 if hatch is None else 0.72,
            zorder=3,
            label=leg_lbl,
        )

    ax.set_yscale("log")
    ax.set_ylim(2e-6, 2.8)
    ax.set_xticks(x)
    ax.set_xticklabels([disp for _, disp in SPECIES_ORDER], fontsize=8.4)
    ax.set_ylabel(r"Rel. FTMW signal $w \cdot f_{\mathrm{iso}} \cdot (\mu/\mu_0)^2$", fontsize=8.6)
    ax.set_title(r"(b) Predicted Isotopologue Visibility (vs. S/N floor)", fontsize=9.3, pad=6)

    ax.legend(
        loc="upper right",
        fontsize=6.7,
        frameon=True,
        facecolor="white",
        edgecolor="0.85",
        framealpha=0.94,
    )
