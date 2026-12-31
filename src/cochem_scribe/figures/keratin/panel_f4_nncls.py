#!/usr/bin/env python3
"""Layer 2: Per-panel renderers for Keratin_F4_NNCLS_Authentic.

Runs Non-Negative Classical Least Squares (NN-CLS) strictly on REAL measured
keratin-in-HAp mixture ATR-FTIR CSVs (1, 5, 10, 20, 50 wt% Keratin) from Drive.
ZERO synthetic mixtures (no M @ true_fracs, no np.random).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from matplotlib.axes import Axes
from scipy.optimize import nnls

from .verify_and_extract_keratin_authentic import (
    MIXTURE_FILES,
    load_ftir_csv,
    run_real_nncls,
)

MIX_COLORS = ["#1b9e77", "#66a61e", "#e6ab02", "#d95f02", "#7570b3"]


def _style_ir_axis(ax: Axes) -> None:
    ax.set_xlim(1800.0, 900.0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, linestyle=":", alpha=0.35, linewidth=0.6)
    ax.tick_params(direction="out", length=4, width=0.8, labelsize=8.5)


def plot_panel_a_real_mixture_series(ax: Axes, data_dir: Path) -> None:
    """Panel (a): All 5 real measured Keratin-in-HAp mixture spectra + pure HAp 10-pack."""
    wn_ha, ab_ha = load_ftir_csv(data_dir / "2026-10-09-Marv-HA-64-10pack-10.csv")
    m = (wn_ha >= 900.0) & (wn_ha <= 1800.0)
    ax.plot(wn_ha[m], ab_ha[m], color="#444444", linewidth=1.2, linestyle="--", label="0 wt% Ker (Pure HAp 10-pack)")

    for (wt_pct, label, fname), col in zip(MIXTURE_FILES, MIX_COLORS):
        wn, ab = load_ftir_csv(data_dir / fname)
        mw = (wn >= 900.0) & (wn <= 1800.0)
        ax.plot(wn[mw], ab[mw], color=col, linewidth=1.45, label=f"{int(wt_pct)} wt% Ker (real)")

    _style_ir_axis(ax)
    ax.set_ylim(-0.04, 1.28)
    ax.set_xlabel(r"Wavenumber ($\mathrm{cm}^{-1}$)", fontsize=9.5)
    ax.set_ylabel("Measured ATR Absorbance (AU)", fontsize=9.5)
    ax.set_title("(a) Real Measured Keratin-in-HAp Series (Nicolet iS50, 64 scans)", fontsize=10, fontweight="bold", loc="left", pad=6)

    ax.annotate(
        r"Amide I/II growth" + "\n(1580–1660 cm$^{-1}$)",
        xy=(1600.0, 0.22), xytext=(1750.0, 0.52),
        arrowprops=dict(arrowstyle="->", color="#444444", lw=0.9),
        fontsize=7.8, color="#222222",
    )
    ax.annotate(
        r"$\nu_3$ PO$_4^{3-}$ attenuation" + "\n(1020–1026 cm$^{-1}$)",
        xy=(1026.0, 0.68), xytext=(1260.0, 1.05),
        arrowprops=dict(arrowstyle="->", color="#444444", lw=0.9),
        fontsize=7.8, color="#222222",
    )
    ax.legend(frameon=True, facecolor="white", framealpha=0.92, fontsize=7.4, loc="upper left")


def plot_panel_b_real_50_50_decomposition(ax: Axes, data_dir: Path) -> None:
    """Panel (b): Real NN-CLS fit & residual on measured 50 wt% Ker / 50 wt% HAp CSV."""
    x_ref, y_ha10 = load_ftir_csv(data_dir / "2026-10-09-Marv-HA-64-10pack-10.csv")
    _, y_ker7 = load_ftir_csv(data_dir / "20261015_keratin_Farid_32-7pack.csv")
    x_measured_50_50, y_measured_50_50 = load_ftir_csv(data_dir / "20261029-50HA-50Kar-Marv-64scans-10pack.csv")

    mask = (x_ref >= 900.0) & (x_ref <= 1800.0)
    xg = x_ref[mask]
    ha_b = y_ha10[mask]
    ker_b = y_ker7[mask]
    ym = np.interp(xg, x_measured_50_50, y_measured_50_50)

    basis = np.column_stack([ha_b, ker_b])
    coeffs, _ = nnls(basis, ym)
    fit = basis @ coeffs
    resid = ym - fit
    r2 = float(1.0 - np.sum(resid ** 2) / np.sum((ym - np.mean(ym)) ** 2))
    f_ker = float(coeffs[1] / (coeffs[0] + coeffs[1])) * 100.0

    ax.plot(xg, ym, color="#111111", linewidth=1.6, label="Measured 50/50 Mixture")
    ax.plot(xg, fit, color="#e7298a", linewidth=1.35, linestyle="--", label=f"NN-CLS Fit ($R^2={r2:.3f}$, Ker={f_ker:.1f}%)")
    ax.fill_between(xg, 0.0, coeffs[0] * ha_b, color="#d95f02", alpha=0.22, label=f"HAp component ($c={coeffs[0]:.2f}$)")
    ax.fill_between(xg, 0.0, coeffs[1] * ker_b, color="#08519c", alpha=0.25, label=f"Keratin component ($c={coeffs[1]:.2f}$)")
    ax.plot(xg, resid - 0.22, color="#666666", linewidth=0.95, label="Residual (offset −0.22 AU)")
    ax.axhline(-0.22, color="#bbbbbb", linewidth=0.6, linestyle=":")

    _style_ir_axis(ax)
    ax.set_ylim(-0.38, 0.78)
    ax.set_xlabel(r"Wavenumber ($\mathrm{cm}^{-1}$)", fontsize=9.5)
    ax.set_ylabel("ATR Absorbance (AU)", fontsize=9.5)
    ax.set_title("(b) Real NN-CLS Decomposition of 50 wt% Ker / 50 wt% HAp", fontsize=10, fontweight="bold", loc="left", pad=6)
    ax.legend(frameon=True, facecolor="white", framealpha=0.92, fontsize=7.3, loc="upper left")


def plot_panel_c_real_calibration(ax: Axes, data_dir: Path) -> None:
    """Panel (c): NN-CLS recovered keratin fraction vs nominal wt% across all 5 real mixtures."""
    summary = run_real_nncls(data_dir)
    mixes = summary["mixtures"]

    nom = np.array([m["nominal_keratin_wt_pct"] for m in mixes], dtype=float)
    rec_raw = np.array([m["nnls_raw_ker_fraction_pct"] for m in mixes], dtype=float)
    rec_s1e = np.array([m["nnls_s1e_ker_fraction_pct"] for m in mixes], dtype=float)
    r2_raw = [m["nnls_raw_r2"] for m in mixes]

    ax.plot([0, 55], [0, 55], color="#888888", linestyle="--", linewidth=1.0, label="1:1 Ideal Parity")
    ax.plot(nom, rec_raw, "o-", color="#08519c", linewidth=1.8, markersize=6.0,
            label="NN-CLS [HAp 10-pack + Hair 7-pack]")
    ax.plot(nom, rec_s1e, "s--", color="#1b9e77", linewidth=1.5, markersize=5.5,
            label="NN-CLS [HAp 10-pack + S1E Keratin]")

    offsets = {1.0: (1.5, 4.5), 5.0: (0.0, 5.2), 10.0: (-1.0, 4.0), 20.0: (0.0, 3.5), 50.0: (-2.5, -5.0)}
    for x_v, y_v, r2_v in zip(nom, rec_raw, r2_raw):
        dx, dy = offsets[x_v]
        ax.text(x_v + dx, y_v + dy, f"$R^2$={r2_v:.2f}", ha="center", va="bottom", fontsize=7.3, color="#08306b")

    ax.set_xlim(-2, 55)
    ax.set_ylim(-3, 55)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, linestyle=":", alpha=0.35, linewidth=0.6)
    ax.tick_params(direction="out", length=4, width=0.8, labelsize=8.5)
    ax.set_xlabel("Nominal Keratin Loading (wt%)", fontsize=9.5)
    ax.set_ylabel("NN-CLS Spectral Keratin Fraction (%)", fontsize=9.5)
    ax.set_title("(c) Authentic NN-CLS Recovery Across 5 Real Mixtures", fontsize=10, fontweight="bold", loc="left", pad=6)
    ax.legend(frameon=True, facecolor="white", framealpha=0.92, fontsize=7.4, loc="upper left")
