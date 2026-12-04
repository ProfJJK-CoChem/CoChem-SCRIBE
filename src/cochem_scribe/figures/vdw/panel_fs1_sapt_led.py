"""
Layer 2 Panel Module: F_S1 — Orthogonal SAPT2+(3)dMP2 vs. DLPNO-LED Cross-Check.
Plots real staged DLPNO-LED components from hcooh-hsh_T3_nbo_qtaim_led.csv (4 completed
isomers + 4 honest PENDING slots) and marks SAPT2+(3)dMP2 honestly PENDING (0/8)
with zero fabricated points.
"""
from __future__ import annotations

from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch, Rectangle

from .._common import pubstyle as ps


def _led_components() -> list[tuple[str, str, str]]:
    return [
        ("LED_E_elstat_kcal", r"$E_{\mathrm{elstat}}$", ps.OKABE_ITO["blue"]),
        ("LED_E_CT_total_kcal", r"$E_{\mathrm{CT}}$", ps.OKABE_ITO["vermillion"]),
        ("LED_E_exch_kcal", r"$E_{\mathrm{exch}}$", ps.OKABE_ITO["orange"]),
        ("LED_E_disp_total_kcal", r"$E_{\mathrm{disp}}$", ps.OKABE_ITO["bluish_green"]),
        ("LED_dE_triples_kcal", r"$\Delta E_{\mathrm{(T)}}$", ps.OKABE_ITO["reddish_purple"]),
    ]


def render_led_bars(ax: plt.Axes, data: dict[str, Any]) -> None:
    """Render Panel (a): Staged DLPNO-CCSD(T1) LED components + honest PENDING slots."""
    isomers = data["isomers"]
    n = len(isomers)
    x = np.arange(n, dtype=float)
    labels = [r["short_id"] for r in isomers]

    ax.axhline(0.0, color="0.25", lw=0.75, zorder=1)
    ax.grid(axis="y", color="0.88", lw=0.45, ls="--", zorder=0)

    bar_w = 0.62
    for i, r in enumerate(isomers):
        led = r["nbo_qtaim_led"]
        if led["LED_complete"]:
            bottom = 0.0
            for key, _, col in _led_components():
                val = float(led[key])
                ax.bar(
                    x[i],
                    val,
                    width=bar_w,
                    bottom=bottom,
                    color=col,
                    edgecolor="black",
                    linewidth=0.4,
                    zorder=3,
                )
                bottom += val
            # Annotate total attractive sum cleanly below bar
            ax.text(
                x[i],
                bottom - 1.2,
                f"{bottom:.1f}",
                ha="center",
                va="top",
                fontsize=7.3,
                fontweight="bold",
                color="0.15",
            )
        else:
            # Reserved PENDING slot (SCRIBE DEC-04)
            rect = Rectangle(
                (x[i] - bar_w / 2.0, -24.0),
                bar_w,
                24.0,
                facecolor="#F2F2F2",
                edgecolor="0.6",
                linewidth=0.75,
                linestyle="--",
                hatch="///",
                zorder=2,
            )
            ax.add_patch(rect)
            ax.text(
                x[i],
                -12.0,
                "PENDING",
                ha="center",
                va="center",
                rotation=90,
                fontsize=7.3,
                fontweight="bold",
                color="0.4",
                bbox={"boxstyle": "round,pad=0.12", "facecolor": "white", "edgecolor": "none", "alpha": 0.85},
            )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=28, ha="right", fontsize=8.2)
    ax.set_ylim(-57.0, 4.0)
    ax.set_ylabel(r"DLPNO-LED attractive terms ($\mathrm{kcal\ mol^{-1}}$)", fontsize=8.8)
    ax.set_title(r"(a) Staged DLPNO-CCSD(T1) LED (4/8 complete)", fontsize=9.3, pad=6)

    handles = [Patch(facecolor=col, edgecolor="black", lw=0.4, label=lbl) for _, lbl, col in _led_components()]
    handles.append(
        Patch(facecolor="#F2F2F2", edgecolor="0.6", lw=0.75, ls="--", hatch="///", label="LED PENDING (4/8)")
    )
    ax.legend(handles=handles, loc="lower right", ncol=2, fontsize=6.9, frameon=True,
              facecolor="white", edgecolor="0.85", framealpha=0.94)


def render_sapt_crosscheck(ax: plt.Axes, data: dict[str, Any]) -> None:
    """Render Panel (b): Orthogonal SAPT2+(3)dMP2 vs DLPNO-LED cross-check (honestly PENDING)."""
    isomers = data["isomers"]
    completed = [r for r in isomers if r["nbo_qtaim_led"]["LED_complete"]]

    lim = (-55.0, 2.0)
    ax.grid(color="0.9", lw=0.45, ls="--", zorder=0)
    ax.plot(lim, lim, color="0.45", lw=0.9, ls="--", label="1:1 reference", zorder=1)
    ax.fill_between(lim, [lim[0] - 2.0, lim[1] - 2.0], [lim[0] + 2.0, lim[1] + 2.0],
                    color="#EAEAEA", alpha=0.65, lw=0, zorder=0, label=r"$\pm 2\ \mathrm{kcal\ mol^{-1}}$ band")

    # Plot real DLPNO-LED x-coordinates along the bottom margin (rug markers) so real data is anchored
    for r in completed:
        x_led = float(r["nbo_qtaim_led"]["LED_E_total_attr_kcal"])
        col = ps.motif_color(r["motif_family"])
        ax.plot([x_led, x_led], [-55.0, -51.5], color=col, lw=1.8, zorder=3)
        ax.scatter(x_led, -51.5, s=26, marker="^", color=col, edgecolor="black", lw=0.45, zorder=4)
        lbl = r["short_id"].replace("Iso-", "")
        dy = 3.2 if lbl != "05" else 6.8
        ax.text(x_led, -51.5 + dy, lbl, ha="center", va="bottom", fontsize=7.0, color="0.2", zorder=5)

    # Central honest PENDING banner (ZERO fabricated SAPT points)
    ax.text(
        0.50,
        0.58,
        "SAPT2+(3)$\\delta$MP2\nPENDING (0/8 computed)\n\n"
        "Awaiting Psi4 SAPT2+(3)$\\delta$MP2/aTZ\n"
        "runs for orthogonal cross-check.\n"
        "Triangles show staged DLPNO-LED\n"
        "x-anchors (Iso-00, 01, 02, 05).",
        transform=ax.transAxes,
        ha="center",
        va="center",
        fontsize=8.0,
        color="0.25",
        bbox={
            "boxstyle": "round,pad=0.55",
            "facecolor": "#FFF9EB",
            "edgecolor": ps.OKABE_ITO["orange"],
            "linewidth": 1.1,
            "linestyle": "--",
        },
        zorder=6,
    )

    ax.set_xlim(*lim)
    ax.set_ylim(*lim)
    ax.set_xlabel(r"Staged DLPNO-LED $\sum E_{\mathrm{attr}}$ ($\mathrm{kcal\ mol^{-1}}$)", fontsize=8.8)
    ax.set_ylabel(r"SAPT2+(3)$\delta$MP2 $E_{\mathrm{int}}$ ($\mathrm{kcal\ mol^{-1}}$)", fontsize=8.8)
    ax.set_title(r"(b) Orthogonal SAPT2+(3)$\delta$MP2 vs. LED", fontsize=9.3, pad=6)
    ax.legend(loc="upper left", fontsize=7.2, frameon=True, facecolor="white", edgecolor="0.85")
