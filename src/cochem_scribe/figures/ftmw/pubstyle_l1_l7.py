#!/usr/bin/env python3
"""Shared CoChem-SCRIBE v1.0 publication styling for L1-L7 modular figures."""

from __future__ import annotations

import matplotlib as mpl
import matplotlib.pyplot as plt


# Okabe-Ito inspired colorblind-safe publication palette
PALETTE = {
    "L1": "#56B4E9",        # Sky blue (Equilibrium wB97X-V)
    "L2": "#E69F00",        # Orange (wB97X-V + GPU VPT2)
    "L3": "#009E73",        # Bluish green (wB97X-V + Specialist Physics)
    "L4": "#CC79A7",        # Reddish purple (revDSD + B3LYP VPT2)
    "L5": "#D55E00",        # Vermilion (revDSD + Specialist)
    "L6": "#0072B2",        # Deep blue (DLPNO-CCSD(T1) Base)
    "L7": "#332288",        # Indigo (DLPNO-CCSD(T1) + Specialist)
    "flagged": "#B2182B",   # Crimson alert for GATE-TIER-REGRESSION
    "pending_bg": "#F1F3F5",
    "pending_edge": "#868E96",
    "slate": "#2B3A4A",
    "muted": "#5C6B73",
    "grid": "#DEE2E6",
    "ribbon_c1": "#E8F4F8",
    "ribbon_c2": "#FFF3E0",
    "ribbon_c3": "#E8F5E9",
    "ribbon_c1_edge": "#0072B2",
    "ribbon_c2_edge": "#D55E00",
    "ribbon_c3_edge": "#009E73",
}

LEVEL_ORDER = ("L1", "L2", "L3", "L4", "L5", "L6", "L7")

LEVEL_SHORT_LABELS = {
    "L1": "L1: ωB97X-V $B_e$",
    "L2": "L2: +GPU VPT2",
    "L3": "L3: +Specialist",
    "L4": "L4: revDSD*",
    "L5": "L5: revDSD+Spec*",
    "L6": "L6: DLPNO [Q]",
    "L7": "L7: DLPNO+Spec [Q]",
}


def apply_pubstyle() -> None:
    """Apply clean CoChem-SCRIBE v1.0 matplotlib rcParams."""
    mpl.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.0,
            "axes.titlesize": 10.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.5,
            "axes.labelweight": "bold",
            "xtick.labelsize": 8.2,
            "ytick.labelsize": 8.2,
            "legend.fontsize": 8.0,
            "legend.frameon": True,
            "legend.framealpha": 0.94,
            "legend.edgecolor": "#CED4DA",
            "axes.edgecolor": "#343A40",
            "axes.linewidth": 0.9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "grid.color": PALETTE["grid"],
            "grid.linewidth": 0.65,
            "grid.linestyle": "--",
            "savefig.dpi": 300,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "mathtext.default": "regular",
        }
    )


def style_axes(ax: plt.Axes, *, grid_axis: str = "y") -> None:
    """Apply standard publication axis polish."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(direction="out", length=3.5, width=0.8, colors="#212529")
    if grid_axis in ("x", "y", "both"):
        ax.grid(True, axis=grid_axis, alpha=0.65, zorder=0)
        ax.set_axisbelow(True)
