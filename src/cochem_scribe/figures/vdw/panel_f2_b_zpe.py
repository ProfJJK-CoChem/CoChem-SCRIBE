"""
Layer 2 Panel Script: F2(b) Harmonic Delta ZPE Horizontal Bar Panel (panel_f2_b_zpe.py).

Renders the real harmonic Delta ZPE = Delta E_0 - Delta E_e horizontal bar panel
from f1_f2_datasource.json, aligned cleanly with Panel (a).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from .._common import pubstyle as ps


def render_f2_b_zpe(ax, datasource: dict[str, Any]) -> None:
    """Draw Panel (b): Harmonic ZPE differential horizontal bars onto `ax`."""
    isomers = datasource["isomers"]
    y_pos = np.arange(len(isomers))
    labels: list[str] = []
    dzpes: list[float] = []
    colors: list[str] = []
    pending_mask: list[bool] = []

    for iso in isomers:
        labels.append(iso["short_label"])
        fam = ps.motif_key(iso["motif_family"])
        colors.append(ps.PALETTE[fam])
        dz = iso["energies"].get("revDSD-PBEP86-D4", {}).get("dZPE_kcal")
        if dz is None:
            dz = iso["energies"].get("DLPNO-CCSD(T1)/CBS", {}).get("dZPE_kcal")
        if dz is None or not np.isfinite(dz):
            dzpes.append(0.0)
            pending_mask.append(True)
        else:
            dzpes.append(float(dz))
            pending_mask.append(False)

    ax.barh(y_pos, dzpes, height=0.60, color=colors, edgecolor="black", lw=0.45, alpha=0.88, zorder=3)
    ax.axvline(0.0, color="0.35", lw=0.75, ls="--", zorder=2)

    min_val = min(dzpes) if dzpes else -0.7
    max_val = max(dzpes) if dzpes else 0.0
    x_lo = min(-0.98, min_val - 0.28)
    x_hi = max(0.08, max_val + 0.14)
    ax.set_xlim(x_lo, x_hi)

    for idx, (val, is_pend) in enumerate(zip(dzpes, pending_mask)):
        if is_pend:
            ax.text(0.02, idx, "PENDING", ha="left", va="center", fontsize=5.8, color="#666666")
        elif abs(val) < 1e-4:
            ax.text(-0.025, idx, "0.00", ha="right", va="center", fontsize=6.0, color="#222222")
        elif val < 0:
            ax.text(val - 0.025, idx, f"{val:.2f}", ha="right", va="center", fontsize=6.0, color="#1A1A1A")
        else:
            ax.text(val + 0.025, idx, f"+{val:.2f}", ha="left", va="center", fontsize=6.0, color="#1A1A1A")

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=6.4)
    ax.invert_yaxis()
    ax.set_xlabel(r"$\Delta\mathrm{ZPE} = \Delta E_0 - \Delta E_e$ (kcal/mol)", fontsize=7.2)
    ax.tick_params(axis="x", labelsize=6.8)
    ax.grid(axis="x", color="0.90", lw=0.45, ls=":", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_title(
        "(b) Harmonic ZPE Differential",
        loc="left",
        fontsize=8.3,
        fontweight="bold",
        pad=8,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Layer 2: Render standalone F2(b) Harmonic ZPE panel.")
    parser.add_argument("--data-dir", required=True, type=Path, help="Input data directory.")
    parser.add_argument("--out-dir", required=True, type=Path, help="Output directory.")
    parser.add_argument("--datasource", type=Path, default=None, help="Optional path to f1_f2_datasource.json.")
    args = parser.parse_args(argv)

    ds_path = args.datasource or (args.out_dir / "f1_f2_datasource.json")
    if not ds_path.is_file():
        from .verify_and_extract_f1_f2 import extract_f1_f2_datasource

        ds_path = extract_f1_f2_datasource(args.data_dir, args.out_dir)

    ps.use()
    datasource = json.loads(ds_path.read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(2.8, 3.6))
    render_f2_b_zpe(ax, datasource)
    fig.subplots_adjust(left=0.36, right=0.96, top=0.90, bottom=0.16)
    out_png = args.out_dir / "panel_f2_b_zpe.png"
    fig.savefig(out_png, dpi=ps.DPI)
    plt.close(fig)
    print(f"OK Layer 2 panel F2(b): {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
