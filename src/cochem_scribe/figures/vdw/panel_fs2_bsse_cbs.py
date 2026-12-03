"""
Layer 2 Panel Module: F_S2 — Boys-Bernardi BSSE & Monomer Deformation E_def
Convergence (aTZ -> aQZ -> CBS) from real hcooh-hsh_T1B_complexation_bsse.csv.
"""
from __future__ import annotations

from typing import Any

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
import numpy as np

from .._common import pubstyle as ps


def render_binding_comparison(ax: plt.Axes, data: dict[str, Any]) -> None:
    """Render Panel (a): Binding energies D_e(raw), D_e(CP), D_0 across all 8 isomers."""
    isomers = data["isomers"]
    n = len(isomers)
    x = np.arange(n, dtype=float)
    labels = [r["short_id"] for r in isomers]

    ax.grid(axis="y", color="0.88", lw=0.45, ls="--", zorder=0)

    w = 0.28
    for i, r in enumerate(isomers):
        cb = r["complexation_bsse"]
        col = ps.motif_color(r["motif_family"])
        de_raw = cb["D_e_raw_kcal"]
        de_cp = cb["D_e_CP_kcal"]
        d0 = cb["D_0_kcal"]

        if de_raw is not None:
            ax.bar(
                x[i] - w,
                de_raw,
                width=w,
                color=col,
                alpha=0.45,
                edgecolor=col,
                linewidth=0.75,
                zorder=2,
            )
        if de_cp is not None:
            ax.bar(
                x[i],
                de_cp,
                width=w,
                color=col,
                edgecolor="black",
                linewidth=0.5,
                zorder=3,
            )
        else:
            rect = Rectangle(
                (x[i] - w / 2.0, 0.0),
                w,
                (de_raw if de_raw is not None else 2.5),
                facecolor="#F2F2F2",
                edgecolor="0.55",
                linewidth=0.65,
                linestyle="--",
                hatch="///",
                zorder=2,
            )
            ax.add_patch(rect)

        if d0 is not None:
            ax.bar(
                x[i] + w,
                d0,
                width=w,
                color="white",
                edgecolor=col,
                linewidth=0.95,
                hatch="...",
                zorder=3,
            )

    ax.plot(
        0.0,
        5.56,
        marker="D",
        ms=5.5,
        mfc=ps.OKABE_ITO["yellow"],
        mec="black",
        mew=0.7,
        zorder=6,
    )
    ax.annotate(
        "Kohli & Mittal (2022)\n5.56 kcal/mol",
        xy=(0.0, 5.56),
        xytext=(0.78, 6.72),
        fontsize=6.7,
        ha="left",
        va="center",
        arrowprops={"arrowstyle": "->", "color": "0.3", "lw": 0.7},
        bbox={"boxstyle": "round,pad=0.16", "facecolor": "white", "edgecolor": "0.8", "lw": 0.5},
        zorder=6,
    )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=28, ha="right", fontsize=8.2)
    ax.set_ylim(0.0, 7.55)
    ax.set_ylabel(r"Dissociation energy ($\mathrm{kcal\ mol^{-1}}$)", fontsize=8.8)
    ax.set_title(r"(a) Complexation $D_e$(raw), $D_e$(CP) & $D_0$", fontsize=9.3, pad=6)

    handles = [
        Patch(facecolor="0.45", alpha=0.45, edgecolor="0.3", lw=0.7, label=r"$D_e(\mathrm{raw})$"),
        Patch(facecolor="0.45", edgecolor="black", lw=0.5, label=r"$D_e(\mathrm{CP})$ [CBS, 3/8]"),
        Patch(facecolor="#F2F2F2", edgecolor="0.55", lw=0.65, ls="--", hatch="///", label=r"$D_e(\mathrm{CP})$ PENDING (5/8)"),
        Patch(facecolor="white", edgecolor="0.3", lw=0.9, hatch="...", label=r"$D_0$ (ZPE-corrected)"),
        Line2D([], [], ls="none", marker="D", ms=4.8, mfc=ps.OKABE_ITO["yellow"], mec="black", mew=0.6, label="Lit. benchmark"),
    ]
    ax.legend(handles=handles, loc="upper right", fontsize=6.4, frameon=True,
              facecolor="white", edgecolor="0.85", framealpha=0.95)


def render_bsse_edef_convergence(ax: plt.Axes, data: dict[str, Any]) -> None:
    """Render Panel (b): Boys-Bernardi BSSE & E_def across aTZ -> aQZ -> CBS(aTZ,aQZ)."""
    isomers = data["isomers"]
    cp_rows = [r for r in isomers if r["complexation_bsse"]["cp_complete"]]

    ax.axhline(0.0, color="0.25", lw=0.75, zorder=1)
    ax.grid(axis="y", color="0.88", lw=0.45, ls="--", zorder=0)

    for xpos, lbl in [(0.0, "aTZ\nPENDING"), (1.0, "aQZ\nPENDING")]:
        rect = Rectangle(
            (xpos - 0.34, -0.045),
            0.68,
            0.29,
            facecolor="#F4F4F4",
            edgecolor="0.65",
            linewidth=0.8,
            linestyle="--",
            hatch="///",
            zorder=1,
        )
        ax.add_patch(rect)
        ax.text(
            xpos,
            0.105,
            lbl,
            ha="center",
            va="center",
            fontsize=7.6,
            fontweight="bold",
            color="0.42",
            bbox={"boxstyle": "round,pad=0.2", "facecolor": "white", "edgecolor": "none", "alpha": 0.9},
            zorder=3,
        )

    offsets = [-0.21, 0.0, 0.21]
    for dx, r in zip(offsets, cp_rows):
        cb = r["complexation_bsse"]
        col = ps.motif_color(r["motif_family"])
        sid = r["short_id"].replace("Iso-", "")
        e_def = float(cb["E_def_kcal"])
        bsse = float(cb["BSSE_kcal"])

        ax.bar(
            2.0 + dx,
            e_def,
            width=0.16,
            color=col,
            edgecolor="black",
            linewidth=0.5,
            zorder=3,
        )
        ax.plot(
            2.0 + dx,
            bsse,
            marker="s",
            ms=5.2,
            mfc="white",
            mec=col,
            mew=1.2,
            zorder=5,
        )
        ax.text(
            2.0 + dx,
            e_def + 0.008,
            f"{sid}\n{e_def:.3f}",
            ha="center",
            va="bottom",
            fontsize=6.3,
            color="0.15",
            bbox={"boxstyle": "round,pad=0.06", "facecolor": "white", "edgecolor": "none", "alpha": 0.85},
            zorder=6,
        )

    ax.annotate(
        r"CBS BSSE: $-0.001$ to $-0.015\ \mathrm{kcal/mol}$",
        xy=(2.0, -0.015),
        xytext=(0.78, -0.068),
        fontsize=7.0,
        ha="center",
        va="center",
        arrowprops={"arrowstyle": "->", "color": "0.35", "lw": 0.7},
        bbox={"boxstyle": "round,pad=0.18", "facecolor": "white", "edgecolor": "0.8", "lw": 0.5},
        zorder=6,
    )

    ax.set_xticks([0.0, 1.0, 2.0])
    ax.set_xticklabels(["aug-cc-pVTZ\n(PENDING)", "aug-cc-pVQZ\n(PENDING)", "CBS(aTZ,aQZ)\n(Staged: 00, 01, 08)"], fontsize=8.0)
    ax.set_xlim(-0.55, 2.60)
    ax.set_ylim(-0.095, 0.285)
    ax.set_ylabel(r"$E_{\mathrm{def}}$ & Boys–Bernardi BSSE ($\mathrm{kcal\ mol^{-1}}$)", fontsize=8.6)
    ax.set_title(r"(b) $E_{\mathrm{def}}$ & BSSE convergence ($\mathrm{aTZ \to aQZ \to CBS}$)", fontsize=9.3, pad=6)

    handles = [
        Patch(facecolor=ps.PALETTE["OH_X"], edgecolor="black", lw=0.45, label=r"$E_{\mathrm{def}}$ (Iso-00)"),
        Patch(facecolor=ps.PALETTE["XH_O"], edgecolor="black", lw=0.45, label=r"$E_{\mathrm{def}}$ (Iso-01)"),
        Patch(facecolor=ps.PALETTE["cis"], edgecolor="black", lw=0.45, label=r"$E_{\mathrm{def}}$ (Iso-08)"),
        Line2D([], [], ls="none", marker="s", ms=4.8, mfc="white", mec="0.2", mew=1.1, label="BSSE (CBS)"),
    ]
    ax.legend(handles=handles, loc="upper left", fontsize=6.8, frameon=True,
              facecolor="white", edgecolor="0.85", framealpha=0.94)
