#!/usr/bin/env python3
"""Layer 2: Per-panel renderers for Keratin_F2_QM_vs_ATR_Authentic.

Plots ONLY real measured experimental ATR-FTIR CSVs (kimmel_enamel.csv,
S1E_extracted_keratin.csv, 20261029-50HA-50Kar-Marv-64scans-10pack.csv,
2026-10-09-Marv-HA-64-10pack-10.csv) against real Snell-Fresnel diamond-ATR
forward-modeled QM curves computed via atr.py from real harmonic line CSVs.
Uncomputed full-assembly ONIOM Hessians (hap792, hair26616) are marked PENDING.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Dict
import numpy as np
from matplotlib.axes import Axes

from .verify_and_extract_keratin_authentic import (
    QM_SPECIES,
    forward_model_atr_from_qm,
    load_ftir_csv,
    load_kimmel_enamel,
    load_s1e_keratin,
)


def _norm_window(wn: np.ndarray, y: np.ndarray, lo: float = 900.0, hi: float = 1800.0):
    m = (wn >= lo) & (wn <= hi)
    xw, yw = wn[m], y[m]
    y0 = yw - np.min(yw)
    peak = float(np.max(y0))
    return xw, (y0 / peak if peak > 0 else y0)


def _style_ir_axis(ax: Axes) -> None:
    ax.set_xlim(1800.0, 900.0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, linestyle=":", alpha=0.35, linewidth=0.6)
    ax.tick_params(direction="out", length=4, width=0.8, labelsize=8.5)


def plot_panel_a_measured_experimental(ax: Axes, data_dir: Path) -> None:
    """Panel (a): Stacked real measured experimental ATR-FTIR spectra (zero synthetic composites)."""
    curves = [
        ("Kimmel Human Enamel (kimmel_enamel.csv)", *load_kimmel_enamel(data_dir / "kimmel_enamel.csv"), "#1b9e77", 0.0),
        ("Synthetic HAp 10-pack (Marv, 64 scans)", *load_ftir_csv(data_dir / "2026-10-09-Marv-HA-64-10pack-10.csv"), "#d95f02", 1.38),
        ("Real 50 wt% Ker / 50 wt% HAp Mixture (Marv)", *load_ftir_csv(data_dir / "20261029-50HA-50Kar-Marv-64scans-10pack.csv"), "#7570b3", 2.76),
        ("Extracted Keratin (S1E_extracted_keratin.csv)", *load_s1e_keratin(data_dir / "S1E_extracted_keratin.csv"), "#08519c", 4.14),
    ]

    for label, wn, y, color, offset in curves:
        xw, yn = _norm_window(wn, y)
        ax.plot(xw, yn + offset, color=color, linewidth=1.45)
        ax.axhline(offset, color="#cccccc", linewidth=0.5, zorder=0)
        # Place label cleanly in the open band above the right/left quiet region
        x_lbl = 1785.0 if offset < 4.0 else 1380.0
        ax.text(x_lbl, offset + 1.04 if offset < 4.0 else offset + 0.55, label,
                fontsize=7.6, color=color, fontweight="bold", ha="left", va="bottom")

    # Key diagnostic marker bands (non-overlapping top labels)
    for wn_b, txt, y_t in [
        (1635, "Amide I", 5.26),
        (1535, "Amide II", 5.06),
        (1415, r"CO$_3^{2-}$", 5.26),
        (1026, r"$\nu_3$ PO$_4^{3-}$", 5.26),
    ]:
        ax.axvline(wn_b, color="#666666", linestyle="--", linewidth=0.7, alpha=0.45)
        ax.text(wn_b, y_t, txt, ha="center", va="bottom", fontsize=7.5, color="#222222")

    _style_ir_axis(ax)
    ax.set_ylim(-0.12, 5.56)
    ax.set_yticks([])
    ax.set_xlabel(r"Wavenumber ($\mathrm{cm}^{-1}$)", fontsize=9.5)
    ax.set_ylabel("Normalized ATR Absorbance (offset)", fontsize=9.5)
    ax.set_title("(a) Real Measured ATR-FTIR (Zero Synthetic Mixes)", fontsize=9.8, fontweight="bold", loc="left", pad=6)


def plot_panel_b_qm_fresnel_atr(ax: Axes, data_dir: Path) -> List[Dict[str, object]]:
    """Panel (b): Real QM harmonic lines forward-modeled via atr.py Snell-Fresnel diamond ATR."""
    wn_grid = np.linspace(900.0, 1800.0, 1801)
    colors = ["#08519c", "#e7298a", "#7570b3", "#d95f02", "#1b9e77"]
    qm_results: List[Dict[str, object]] = []
    step = 1.40

    for idx, (spec, col) in enumerate(zip(QM_SPECIES, colors)):
        res = forward_model_atr_from_qm(data_dir, wn_grid, spec)
        qm_results.append(res)
        offset = idx * step
        ab = np.asarray(res["atr_absorbance"], dtype=float)
        ab_norm = (ab - np.min(ab)) / max(float(np.max(ab - np.min(ab))), 1e-12)
        ax.plot(wn_grid, ab_norm + offset, color=col, linewidth=1.45)
        ax.axhline(offset, color="#cccccc", linewidth=0.5, zorder=0)

        hf = np.asarray(res["harmonic_freq"], dtype=float)
        hi = np.asarray(res["harmonic_intensity"], dtype=float)
        if len(hi) > 0 and np.max(hi) > 0:
            hi_norm = 0.72 * (hi / np.max(hi))
            ax.vlines(hf, offset, offset + hi_norm, color=col, alpha=0.35, linewidth=0.8)

        shift = res["dispersion_shift_cm1"]
        tag = f"{res['label']}  ({shift:+.1f} cm$^{{-1}}$)"
        ax.text(1788.0, offset + 1.04, tag, fontsize=7.4, color=col, fontweight="bold", ha="left", va="bottom")

    _style_ir_axis(ax)
    ax.set_ylim(-0.12, len(QM_SPECIES) * step + 0.12)
    ax.set_yticks([])
    ax.set_xlabel(r"Wavenumber ($\mathrm{cm}^{-1}$)", fontsize=9.5)
    ax.set_ylabel("Fresnel ATR & Harmonic Sticks (offset)", fontsize=9.5)
    ax.set_title(r"(b) QM Harmonics $\rightarrow$ Diamond ATR (atr.py, $45^\circ$)", fontsize=9.8, fontweight="bold", loc="left", pad=6)
    return qm_results


def plot_panel_c_dispersion_and_pending(ax: Axes, qm_results: List[Dict[str, object]]) -> None:
    """Panel (c): Snell-Fresnel dispersion shifts of computed QM species + honest PENDING slots."""
    labels = [
        "sp1: alpha-Amide",
        "sp3: Cysteic Acid",
        "sp3b: Ca-Cyst-PO4",
        "sp4b: Ca-O-P Apatite",
        "sp4c: B-CO3 Apatite",
        "hap792 ONIOM",
        "hair26616 ONIOM",
    ]
    shifts = [float(r["dispersion_shift_cm1"]) for r in qm_results] + [0.0, 0.0]
    colors = ["#08519c", "#e7298a", "#7570b3", "#d95f02", "#1b9e77", "#cccccc", "#cccccc"]
    y_pos = np.arange(len(labels))

    bars = ax.barh(y_pos[:5], shifts[:5], color=colors[:5], height=0.58, edgecolor="#333333", linewidth=0.6)
    for bar, s in zip(bars, shifts[:5]):
        ax.text(s - 0.6, bar.get_y() + bar.get_height() / 2.0, f"{s:+.1f} cm$^{{-1}}$",
                va="center", ha="right", fontsize=7.9, fontweight="bold", color="#222222")

    for idx_p in (5, 6):
        ax.barh(idx_p, -26.0, color="#f2f2f2", edgecolor="#888888", linestyle="--", linewidth=0.9, height=0.58)
        ax.text(-13.0, idx_p, "PENDING (A100 ONIOM Hessian)", ha="center", va="center",
                fontsize=7.6, fontweight="bold", color="#666666")

    ax.axvline(0.0, color="#222222", linewidth=0.9)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=8.2)
    ax.invert_yaxis()
    ax.set_xlim(-39.5, 2.0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, axis="x", linestyle=":", alpha=0.35, linewidth=0.6)
    ax.tick_params(direction="out", length=4, width=0.8, labelsize=8.5)
    ax.set_xlabel(r"Snell–Fresnel ATR Shift $\Delta\tilde{\nu}_{\mathrm{ATR}}$ ($\mathrm{cm}^{-1}$)", fontsize=9.0)
    ax.set_title("(c) ATR Red-Shifts & Pending ONIOM Runs", fontsize=9.8, fontweight="bold", loc="left", pad=6)
