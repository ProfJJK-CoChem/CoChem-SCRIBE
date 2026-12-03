#!/usr/bin/env python3
"""Layer 2: Per-panel renderers for Keratin_Fig02A_Authentic (ATR-FTIR packing curves).

Plots 100% real measured Nicolet iS50 diamond ATR-FTIR CSVs:
- Panel (a): 7 real human hair packing spectra (20261015_keratin_Farid_32-1pack..7pack.csv)
- Panel (b): 10 real HAp packing spectra (2026-10-09-Marv-HA-64-10pack-01..10.csv)
- Panel (c): Packing-force saturation curve on [0, 1.15] AU y-axis.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from matplotlib.axes import Axes

from .verify_and_extract_keratin_authentic import (
    HAIR_PACK_FILES,
    HAP_PACK_FILES,
    load_ftir_csv,
)

HAIR_COLORS = ["#c6dbef", "#9ecae1", "#6baed6", "#4292c6", "#2171b5", "#08519c", "#08306b"]
HAP_COLORS = [
    "#fdd0a2", "#fdae6b", "#fd8d3c", "#f16913", "#d94801",
    "#a63603", "#8c2d04", "#7f2704", "#662506", "#4a1486",
]


def _style_ir_axis(ax: Axes, wn_max: float = 1800.0, wn_min: float = 900.0) -> None:
    ax.set_xlim(wn_max, wn_min)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, linestyle=":", alpha=0.35, linewidth=0.6)
    ax.tick_params(direction="out", length=4, width=0.8, labelsize=8.5)


def plot_panel_a_hair_packing(ax: Axes, data_dir: Path) -> None:
    """Panel (a): Real Farid 7-pack hair diamond ATR-FTIR (1800-900 cm-1)."""
    for (pack_idx, fname), col in zip(HAIR_PACK_FILES, HAIR_COLORS):
        wn, ab = load_ftir_csv(data_dir / fname)
        mask = (wn >= 900.0) & (wn <= 1800.0)
        lw = 1.8 if pack_idx in (5, 7) else 1.15
        alpha = 0.98 if pack_idx >= 5 else 0.85
        ax.plot(wn[mask], ab[mask], color=col, linewidth=lw, alpha=alpha, label=f"Pack {pack_idx}")

    _style_ir_axis(ax)
    ax.set_ylim(-0.02, 0.65)
    ax.set_xlabel(r"Wavenumber ($\mathrm{cm}^{-1}$)", fontsize=9.5)
    ax.set_ylabel("ATR Absorbance (AU)", fontsize=9.5)
    ax.set_title("(a) Hair Keratin Packing Series (Farid, 32 scans, 1–7 pack)", fontsize=10, fontweight="bold", loc="left", pad=6)

    for wn_b, txt, y_pos in [
        (1622.3, "Amide I\n1622", 0.41),
        (1515.0, "Amide II", 0.35),
        (1216.4, "1216", 0.565),
        (1081.4, "1081", 0.39),
    ]:
        ax.axvline(wn_b, color="#666666", linestyle="--", linewidth=0.7, alpha=0.55)
        ax.text(wn_b, y_pos, txt, ha="center", va="bottom", fontsize=7.5, color="#222222")

    ax.legend(frameon=True, facecolor="white", framealpha=0.92, fontsize=7.5, ncol=2, loc="upper left")


def plot_panel_b_hap_packing(ax: Axes, data_dir: Path) -> None:
    """Panel (b): Real Marv 10-pack HAp diamond ATR-FTIR (1800-900 cm-1)."""
    for (pack_idx, fname), col in zip(HAP_PACK_FILES, HAP_COLORS):
        wn, ab = load_ftir_csv(data_dir / fname)
        mask = (wn >= 900.0) & (wn <= 1800.0)
        lw = 1.6 if pack_idx in (1, 6, 10) else 0.95
        lbl = f"Pack {pack_idx:02d}" if pack_idx in (1, 3, 6, 8, 10) else None
        ax.plot(wn[mask], ab[mask], color=col, linewidth=lw, alpha=0.88, label=lbl)

    _style_ir_axis(ax)
    ax.set_ylim(-0.03, 1.15)
    ax.set_xlabel(r"Wavenumber ($\mathrm{cm}^{-1}$)", fontsize=9.5)
    ax.set_ylabel("ATR Absorbance (AU)", fontsize=9.5)
    ax.set_title("(b) Synthetic HAp Packing Series (Marv, 64 scans, 1–10 pack)", fontsize=10, fontweight="bold", loc="left", pad=6)

    ax.axvline(1020.0, color="#666666", linestyle="--", linewidth=0.7, alpha=0.55)
    ax.text(1045.0, 1.07, r"$\nu_3$ PO$_4^{3-}$ (1020 cm$^{-1}$)", ha="right", va="bottom", fontsize=8.0, color="#222222")
    ax.axvline(962.0, color="#666666", linestyle=":", linewidth=0.7, alpha=0.55)
    ax.text(952.0, 0.25, r"$\nu_1$", ha="left", va="bottom", fontsize=7.5, color="#444444")

    ax.legend(frameon=True, facecolor="white", framealpha=0.92, fontsize=7.5, loc="upper left", title="Selected packs", title_fontsize=7.5)


def plot_panel_c_saturation(ax: Axes, data_dir: Path) -> None:
    """Panel (c): Packing-force saturation curves on [0, 1.15] AU y-axis."""
    hair_x, hair_am1, hair_max = [], [], []
    for idx, fname in HAIR_PACK_FILES:
        wn, ab = load_ftir_csv(data_dir / fname)
        m_am1 = (wn >= 1600.0) & (wn <= 1700.0)
        m_win = (wn >= 900.0) & (wn <= 1800.0)
        hair_x.append(idx)
        hair_am1.append(float(np.max(ab[m_am1])))
        hair_max.append(float(np.max(ab[m_win])))

    hap_x, hap_po4 = [], []
    for idx, fname in HAP_PACK_FILES:
        wn, ab = load_ftir_csv(data_dir / fname)
        m_po4 = (wn >= 980.0) & (wn <= 1080.0)
        hap_x.append(idx)
        hap_po4.append(float(np.max(ab[m_po4])))

    ax.plot(hap_x, hap_po4, "o-", color="#d95f02", linewidth=1.8, markersize=5.5, label=r"HAp $\nu_3$ PO$_4^{3-}$ (1020 cm$^{-1}$)")
    ax.plot(hair_x, hair_max, "s-", color="#08519c", linewidth=1.8, markersize=5.5, label=r"Hair max (1216 cm$^{-1}$)")
    ax.plot(hair_x, hair_am1, "^--", color="#4292c6", linewidth=1.5, markersize=5.5, label=r"Hair Amide I (1608–1653 cm$^{-1}$)")

    ax.axvspan(4.8, 7.2, color="#deebf7", alpha=0.55, zorder=0)
    ax.text(6.0, 0.72, "Hair contact\nplateau\n(packs 5–7)", ha="center", va="bottom", fontsize=8.0, color="#08306b", fontweight="bold")

    ax.set_xlim(0.5, 10.5)
    ax.set_xticks(range(1, 11))
    ax.set_ylim(0.0, 1.15)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, linestyle=":", alpha=0.35, linewidth=0.6)
    ax.tick_params(direction="out", length=4, width=0.8, labelsize=8.5)
    ax.set_xlabel("Sequential ATR Anvil Pack Number", fontsize=9.5)
    ax.set_ylabel("Peak ATR Absorbance (AU)", fontsize=9.5)
    ax.set_title("(c) Optical Contact Saturation (Real Measured Peaks)", fontsize=10, fontweight="bold", loc="left", pad=6)
    ax.legend(frameon=True, facecolor="white", framealpha=0.95, fontsize=7.6, loc="lower right")
