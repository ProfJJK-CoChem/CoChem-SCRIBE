"""
Layer 2 Panel Module: F9 / F_VIB — Complexation-Induced Vibrational Shifts
(Delta nu_OH, Delta nu_sec [C=O / S-H]) + NBO E^(2) & QTAIM rho_BCP correlation inset.
"""
from __future__ import annotations

from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

from .._common import pubstyle as ps


def render_vib_shifts(ax: plt.Axes, data: dict[str, Any]) -> None:
    """Render Panel (a): Complexation-induced harmonic vibrational shifts for all 8 isomers."""
    isomers = data["isomers"]
    n = len(isomers)
    y = np.arange(n, dtype=float)
    bar_h = 0.36

    labels = [r["short_id"] for r in isomers]
    d_oh = np.array([r["geometry_dipole_vib"]["nu_OH_shift_cm1"] for r in isomers], float)
    d_sec = np.array([r["geometry_dipole_vib"]["nu_secondary_shift_cm1"] for r in isomers], float)
    colors = [ps.motif_color(r["motif_family"]) for r in isomers]

    ax.axvline(0.0, color="0.25", lw=0.75, zorder=1)
    ax.grid(axis="x", color="0.88", lw=0.45, ls="--", zorder=0)

    ax.barh(
        y - bar_h / 2.0,
        d_oh,
        height=bar_h,
        color=colors,
        edgecolor="black",
        linewidth=0.45,
        zorder=3,
    )
    ax.barh(
        y + bar_h / 2.0,
        d_sec,
        height=bar_h,
        color="white",
        edgecolor=colors,
        linewidth=0.85,
        hatch="////",
        zorder=3,
    )

    for i, (v_oh, v_sec) in enumerate(zip(d_oh, d_sec)):
        if v_oh < -40.0:
            ax.text(
                v_oh - 4.0,
                y[i] - bar_h / 2.0,
                f"{v_oh:.1f}",
                va="center",
                ha="right",
                fontsize=7.6,
                fontweight="bold",
                color="0.1",
            )
        else:
            ax.text(
                v_oh - 3.5,
                y[i] - bar_h / 2.0,
                f"{v_oh:.1f}",
                va="center",
                ha="right",
                fontsize=7.2,
                color="0.2",
            )
        ax.text(
            v_sec - 3.5,
            y[i] + bar_h / 2.0,
            f"{v_sec:.1f}",
            va="center",
            ha="right",
            fontsize=7.0,
            color="0.35",
        )

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlim(-248.0, 14.0)
    ax.set_xlabel(r"Harmonic complexation shift $\Delta\nu$ ($\mathrm{cm^{-1}}$)", fontsize=9.0)
    ax.set_title(r"(a) Complexation shifts $\Delta\nu_{\mathrm{O{-}H}}$ & $\Delta\nu_{\mathrm{sec}}$", fontsize=9.5, pad=6)

    ax.text(
        0.02,
        0.03,
        r"Note: Separate $\Delta\nu_{\mathrm{C=O}}$ / $\Delta\nu_{\mathrm{S{-}H}}$ mode split PENDING",
        transform=ax.transAxes,
        fontsize=6.8,
        color="0.35",
        ha="left",
        va="bottom",
        bbox={"boxstyle": "round,pad=0.2", "facecolor": "#F7F7F7", "edgecolor": "0.8", "lw": 0.5},
    )

    handles = [
        Patch(facecolor=ps.PALETTE["OH_X"], edgecolor="black", lw=0.45, label=r"$\mathrm{O{-}H\cdots S}$ ($\Delta\nu_{\mathrm{O{-}H}}$)"),
        Patch(facecolor=ps.PALETTE["XH_O"], edgecolor="black", lw=0.45, label=r"$\mathrm{S{-}H\cdots O}$ ($\Delta\nu_{\mathrm{O{-}H}}$)"),
        Patch(facecolor=ps.PALETTE["cis"], edgecolor="black", lw=0.45, label=r"cis-HCOOH ($\Delta\nu_{\mathrm{O{-}H}}$)"),
        Patch(facecolor="white", edgecolor="0.3", lw=0.8, hatch="////", label=r"$\Delta\nu_{\mathrm{sec}}$ ($\mathrm{C{=}O / S{-}H}$)"),
    ]
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.01, 0.13), fontsize=7.0, frameon=True,
              facecolor="white", edgecolor="0.85", framealpha=0.92)


def render_electronic_correlation(ax_top: plt.Axes, ax_bot: plt.Axes, data: dict[str, Any]) -> None:
    """Render Panel (b) & (c): |Delta nu_OH| vs QTAIM rho_BCP and vs NBO E^(2)."""
    isomers = data["isomers"]
    abs_oh = np.array([abs(r["geometry_dipole_vib"]["nu_OH_shift_cm1"]) for r in isomers], float)
    e2 = np.array([r["nbo_qtaim_led"]["E2_primary_kcal"] for r in isomers], float)
    rho = np.array([r["nbo_qtaim_led"]["QTAIM_rho_BCP_au"] for r in isomers], float) * 1e3
    sids = [r["short_id"].replace("Iso-", "") for r in isomers]
    colors = [ps.motif_color(r["motif_family"]) for r in isomers]

    r_rho = data["summary_stats"]["pearson_r_abs_dnuOH_vs_QTAIM_rho"]
    r_e2 = data["summary_stats"]["pearson_r_abs_dnuOH_vs_E2_primary"]

    # Top subplot: |Delta nu_OH| vs QTAIM rho_BCP
    ax_top.grid(color="0.9", lw=0.45, ls="--", zorder=0)
    slope, intercept = np.polyfit(rho, abs_oh, 1)
    xx = np.linspace(0.0, 21.5, 100)
    ax_top.plot(xx, np.clip(slope * xx + intercept, 0, None), color="0.45", lw=0.9, ls="--", zorder=1)

    for xv, yv, col in zip(rho, abs_oh, colors):
        ax_top.scatter(xv, yv, s=36, color=col, edgecolor="black", linewidth=0.55, zorder=3)

    top_offsets = {
        "00": (-16, -2),
        "08": (-16, -10),
        "01": (0, 9),
        "06": (9, 9),
        "05": (-9, 9),
        "02": (4, 8),
        "13": (4, 8),
        "10": (4, 8),
    }
    for xv, yv, lbl in zip(rho, abs_oh, sids):
        ox, oy = top_offsets.get(lbl, (4, 4))
        ax_top.annotate(
            lbl,
            (xv, yv),
            xytext=(ox, oy),
            textcoords="offset points",
            fontsize=7.2,
            ha="center",
            va="center",
            zorder=5,
        )

    ax_top.set_xlim(1.0, 22.0)
    ax_top.set_ylim(-15.0, 232.0)
    ax_top.set_xlabel(r"QTAIM $\rho_{\mathrm{BCP}}$ ($10^{-3}\ \mathrm{a.u.}$)", fontsize=8.5)
    ax_top.set_ylabel(r"$|\Delta\nu_{\mathrm{O{-}H}}|$ ($\mathrm{cm^{-1}}$)", fontsize=8.5)
    ax_top.set_title(r"(b) QTAIM $\rho_{\mathrm{BCP}}$ correlation", fontsize=9.2, pad=5)
    ax_top.text(
        0.04,
        0.92,
        f"$r = {r_rho:.2f}$ ($n = 8$)",
        transform=ax_top.transAxes,
        fontsize=7.8,
        ha="left",
        va="top",
        bbox={"boxstyle": "round,pad=0.2", "facecolor": "white", "edgecolor": "0.8", "lw": 0.5},
    )

    # Bottom subplot: |Delta nu_OH| vs NBO E^(2)
    ax_bot.grid(color="0.9", lw=0.45, ls="--", zorder=0)
    slope2, intercept2 = np.polyfit(e2, abs_oh, 1)
    xx2 = np.linspace(3.0, 14.0, 100)
    ax_bot.plot(xx2, np.clip(slope2 * xx2 + intercept2, 0, None), color="0.45", lw=0.9, ls="--", zorder=1)

    for xv, yv, col in zip(e2, abs_oh, colors):
        ax_bot.scatter(xv, yv, s=36, color=col, edgecolor="black", linewidth=0.55, zorder=3)

    bot_offsets = {
        "00": (-13, -3),
        "08": (-12, 4),
        "05": (0, 10),
        "13": (0, 10),
        "01": (9, 9),
        "06": (3, 18),
        "10": (-4, 18),
        "02": (-10, 9),
    }
    for xv, yv, lbl in zip(e2, abs_oh, sids):
        ox, oy = bot_offsets.get(lbl, (4, 4))
        ax_bot.annotate(
            lbl,
            (xv, yv),
            xytext=(ox, oy),
            textcoords="offset points",
            fontsize=7.1,
            ha="center",
            va="center",
            zorder=5,
        )

    ax_bot.set_xlim(3.0, 14.2)
    ax_bot.set_ylim(-15.0, 232.0)
    ax_bot.set_xlabel(r"Primary NBO $E^{(2)}$ ($\mathrm{kcal\ mol^{-1}}$)", fontsize=8.5)
    ax_bot.set_ylabel(r"$|\Delta\nu_{\mathrm{O{-}H}}|$ ($\mathrm{cm^{-1}}$)", fontsize=8.5)
    ax_bot.set_title(r"(c) NBO $E^{(2)}$ correlation", fontsize=9.2, pad=5)
    ax_bot.text(
        0.04,
        0.92,
        f"$r = {r_e2:.2f}$ ($n = 8$)",
        transform=ax_bot.transAxes,
        fontsize=7.8,
        ha="left",
        va="top",
        bbox={"boxstyle": "round,pad=0.2", "facecolor": "white", "edgecolor": "0.8", "lw": 0.5},
    )
