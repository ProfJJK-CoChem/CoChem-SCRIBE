"""
Layer 3 Assembler: F2 Multi-Level Energy Ladder + Harmonic ZPE (assemble_f2.py).

Assembles hcooh-hsh_F2_modular.png and hcooh-hsh_F2_modular.pdf at exact ACS
double-column 7.0 in width, 300 DPI, STIX serif, Okabe-Ito palette, open spines.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch

from .._common import BundleState, stamp_bundle_footer, write_figure_manifest
from .._common import pubstyle as ps
from .panel_f2_a_ladder import render_f2_a_ladder
from .panel_f2_b_zpe import render_f2_b_zpe
from .verify_and_extract_f1_f2 import extract_f1_f2_datasource


def assemble_f2(
    data_dir: Path | None,
    out_dir: Path,
    *,
    datasource_path: Path | None = None,
    prefix: str = "hcooh-hsh",
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> tuple[Path, Path]:
    ps.use()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    ds_path = datasource_path or (out_dir / "f1_f2_datasource.json")
    if not ds_path.is_file():
        if data_dir is None:
            raise FileNotFoundError(f"Datasource not found: {ds_path}")
        ds_path = extract_f1_f2_datasource(data_dir, out_dir)

    datasource = json.loads(ds_path.read_text(encoding="utf-8"))
    isomers = datasource["isomers"]
    levels = datasource["ladder_levels"]

    fig = plt.figure(figsize=(ps.DOUBLE_COLUMN_IN, 5.25))
    gs = fig.add_gridspec(
        2,
        2,
        height_ratios=[2.35, 1.05],
        width_ratios=[2.35, 1.05],
        left=0.075,
        right=0.985,
        top=0.875,
        bottom=0.025,
        wspace=0.38,
        hspace=0.40,
    )
    ax_ladder = fig.add_subplot(gs[0, 0])
    ax_zpe = fig.add_subplot(gs[0, 1])
    ax_key = fig.add_subplot(gs[1, :])

    render_f2_a_ladder(ax_ladder, datasource)
    render_f2_b_zpe(ax_zpe, datasource)

    # Top legend strip
    legend_handles: list[Line2D] = []
    if levels and levels[0]["key"] == "GFN2-xTB":
        legend_handles.append(Line2D([], [], color=ps.GREY_SEARCH, lw=2.0, label="GFN2-xTB (search)"))
    active_motifs = {ps.motif_key(iso["motif_family"]) for iso in isomers}
    for k in ps.MOTIF_KEYS:
        if k in active_motifs:
            legend_handles.append(Line2D([], [], color=ps.PALETTE[k], lw=2.2, label=ps.DISPLAY_NAMES[k]))
    legend_handles.append(
        Line2D(
            [],
            [],
            ls="none",
            marker="o",
            ms=3.8,
            mfc="white",
            mec="0.2",
            mew=0.85,
            label=r"$\Delta E_0$ (with ZPE)",
        )
    )
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.50, 0.988),
        ncol=len(legend_handles),
        frameon=True,
        facecolor="#F8F9FA",
        edgecolor="#CCCCCC",
        fontsize=6.5,
        handlelength=1.3,
        columnspacing=0.95,
    )

    # Bottom Isomer Identification Key box
    ax_key.axis("off")
    ax_key.set_xlim(0.0, 1.0)
    ax_key.set_ylim(0.0, 1.0)
    ax_key.add_patch(
        FancyBboxPatch(
            (0.005, 0.02),
            0.99,
            0.94,
            boxstyle="round,pad=0.010,rounding_size=0.014",
            facecolor="#F8F9FA",
            edgecolor="#B0B8C0",
            linewidth=0.75,
            zorder=1,
        )
    )
    ax_key.text(
        0.018,
        0.90,
        f"Isomer Identification Key & Uniqueness Summary ({datasource['complex_name']}): "
        f"All {len(isomers)} working-set isomers are distinct true minima at revDSD-PBEP86-D4/jun-cc-pV(T+d)Z.",
        fontsize=6.2,
        fontweight="bold",
        color="#1A2530",
        va="top",
        ha="left",
        zorder=3,
    )

    n_cols = 2
    n_rows = max(1, math.ceil(len(isomers) / n_cols))
    y_top = 0.67
    y_span = 0.56
    for idx, iso in enumerate(isomers):
        col_idx = idx // n_rows
        row_idx = idx % n_rows
        x_base = 0.022 + col_idx * 0.495
        y_base = y_top - row_idx * (y_span / n_rows)
        m_col = ps.PALETTE[ps.motif_key(iso["motif_family"])]
        ax_key.plot([x_base], [y_base], marker="s", ms=4.2, mfc=m_col, mec="black", mew=0.4, zorder=4)
        ax_key.text(
            x_base + 0.015,
            y_base,
            iso["key_desc"],
            fontsize=5.6,
            color="#222222",
            va="center",
            ha="left",
            zorder=4,
        )

    stamp_bundle_footer(fig, bundle_state, "F2")
    out_base = out_dir / f"{prefix}_F2_modular"
    pdf_path, png_path = ps.save(fig, out_base, dpi=ps.DPI, tight=False, close=True)
    write_figure_manifest(
        out_dir,
        archetype_id="F2",
        pathway_id="vdw_topos",
        companion_table_id="T1A",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=ds_path,
        bundle_state=bundle_state,
    )
    return pdf_path, png_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Layer 3: Assemble F2 Energy Ladder + ZPE PNG + PDF.")
    parser.add_argument("--data-dir", required=True, type=Path, help="Input data directory.")
    parser.add_argument("--out-dir", required=True, type=Path, help="Output directory.")
    parser.add_argument("--datasource", type=Path, default=None, help="Optional f1_f2_datasource.json.")
    parser.add_argument("--prefix", default="hcooh-hsh", help="Output filename prefix.")
    args = parser.parse_args(argv)
    pdf_path, png_path = assemble_f2(args.data_dir, args.out_dir, datasource_path=args.datasource, prefix=args.prefix)
    print(f"OK Layer 3 F2 assembled: {png_path} | {pdf_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
