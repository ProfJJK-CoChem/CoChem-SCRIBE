#!/usr/bin/env python3
"""Layer 3: Assemble L1-L7 Figure 1 (`l1_l7_Fig1_master_modular.png/.pdf`).

Combines the 3-Challenge Physics Ribbon + Panel (a) Master Hold-Out RMSD +
Panel (b) Completed-Complex % B0 Accuracy + Panel (c) True Non-Dominated Pareto
Front. Zero embedded matplotlib tables (companion: l1_l7_Table1_master_SCRIBE_pub.pdf).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional, Sequence, Tuple

import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt

from .._common import BundleState, stamp_bundle_footer, write_figure_manifest
from . import panel_l1l7_fig1_a_rmsd as panel_a
from . import panel_l1l7_fig1_b_b0_acc as panel_b
from . import panel_l1l7_fig1_c_pareto as panel_c
from . import panel_l1l7_fig1_ribbon as panel_ribbon
from .pubstyle_l1_l7 import PALETTE, apply_pubstyle
from .verify_and_extract_l1_l7 import extract_l1_l7_datasource


def assemble_fig1(
    data_dir: Path | None,
    out_dir: Path,
    campaign_slug: str = "l1_l7_pure_abinitio",
    *,
    datasource: Path | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> Tuple[Path, Path]:
    apply_pubstyle()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ds_path = Path(datasource) if datasource is not None else (out_dir / "l1_l7_datasource.json")
    if ds_path.exists():
        ds = json.loads(ds_path.read_text(encoding="utf-8"))
    else:
        if data_dir is None:
            raise FileNotFoundError(f"Datasource not found: {ds_path}")
        ds, _ = extract_l1_l7_datasource(data_dir, out_dir, campaign_slug)

    fig = plt.figure(figsize=(16.8, 11.6), facecolor="white")
    outer = gridspec.GridSpec(
        3,
        1,
        figure=fig,
        height_ratios=[0.62, 1.95, 1.72],
        hspace=0.40,
        left=0.115,
        right=0.985,
        top=0.935,
        bottom=0.088,
    )

    ax_ribbon = fig.add_subplot(outer[0, 0])
    ax_a = fig.add_subplot(outer[1, 0])
    bottom_gs = gridspec.GridSpecFromSubplotSpec(
        1, 2, subplot_spec=outer[2, 0], width_ratios=[1.10, 1.0], wspace=0.22
    )
    ax_b = fig.add_subplot(bottom_gs[0, 0])
    ax_c = fig.add_subplot(bottom_gs[0, 1])

    panel_ribbon.draw_panel(ax_ribbon, ds)
    panel_a.draw_panel(ax_a, ds)
    panel_b.draw_panel(ax_b, ds)
    panel_c.draw_panel(ax_c, ds)

    fig.suptitle(
        "L1–L7 Pure Ab Initio FTMW Methodology Benchmark: Physics Challenges, Hold-Out RMSD, % B₀ Accuracy & Pareto Front",
        fontsize=13.2,
        fontweight="bold",
        color=PALETTE["slate"],
        y=0.976,
    )
    fig.text(
        0.54,
        0.016,
        "Zero experimental grafting, zero SPFIT refinement. Companion standalone booktabs table: l1_l7_Table1_master_SCRIBE_pub.pdf.",
        ha="center",
        va="bottom",
        fontsize=8.1,
        fontstyle="italic",
        color=PALETTE["muted"],
    )

    stamp_bundle_footer(fig, bundle_state, "L1_FIG1")
    out_png = out_dir / "l1_l7_Fig1_master_modular.png"
    out_pdf = out_dir / "l1_l7_Fig1_master_modular.pdf"
    fig.savefig(out_png, dpi=300)
    fig.savefig(out_pdf)
    plt.close(fig)
    write_figure_manifest(
        out_dir,
        archetype_id="L1_FIG1",
        pathway_id="rotational_torq",
        companion_table_id="L1_L7_T1",
        png_path=out_png,
        pdf_path=out_pdf,
        datasource_path=ds_path if ds_path.is_file() else None,
        bundle_state=bundle_state,
    )
    return out_png, out_pdf


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Assemble L1-L7 Figure 1")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--campaign-slug", type=str, default="l1_l7_pure_abinitio")
    args = parser.parse_args(argv)

    out_png, out_pdf = assemble_fig1(args.data_dir, args.out_dir, args.campaign_slug)
    print(f"[assemble_l1_l7_fig1] Wrote {out_png} and {out_pdf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
