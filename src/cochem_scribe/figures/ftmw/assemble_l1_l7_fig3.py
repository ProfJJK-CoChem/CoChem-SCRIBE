#!/usr/bin/env python3
"""Layer 3: Assemble L1-L7 Figure 3 (`l1_l7_Fig3_challenge2_modular.png/.pdf`).

Challenge 2 (HCOOH-C4H6O, 84 lines):
  Panel (a): Double-well potential physics schematic
  Panel (b): L1 -> L2 blow-up (1266.4 MHz) -> L3 rescue (277.5 MHz) diagnostic
  Panel (c): Band-resolved Hold-Out RMSD (All, Intrastate, Interstate) with L4-L7 Q & Reserved slots
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional, Sequence, Tuple

import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt

from .._common import BundleState, stamp_bundle_footer, write_figure_manifest
from . import panel_l1l7_fig3_a_doublewell as panel_a
from . import panel_l1l7_fig3_b_diagnostic as panel_b
from . import panel_l1l7_fig3_c_bands as panel_c
from .pubstyle_l1_l7 import PALETTE, apply_pubstyle
from .verify_and_extract_l1_l7 import extract_l1_l7_datasource


def assemble_fig3(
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

    fig = plt.figure(figsize=(16.5, 6.2), facecolor="white")
    outer = gridspec.GridSpec(
        1,
        3,
        figure=fig,
        width_ratios=[1.05, 0.98, 1.32],
        wspace=0.25,
        left=0.048,
        right=0.985,
        top=0.845,
        bottom=0.135,
    )

    ax_a = fig.add_subplot(outer[0, 0])
    b_gs = gridspec.GridSpecFromSubplotSpec(
        2, 1, subplot_spec=outer[0, 1], height_ratios=[1.35, 1.0], hspace=0.38
    )
    ax_b_top = fig.add_subplot(b_gs[0, 0])
    ax_b_bot = fig.add_subplot(b_gs[1, 0])
    ax_c = fig.add_subplot(outer[0, 2])

    panel_a.draw_panel(ax_a, ds)
    panel_b.draw_panel(ax_b_top, ax_b_bot, ds)
    panel_c.draw_panel(ax_c, ds)

    fig.suptitle(
        "Challenge 2 (HCOOH–C₄H₆O, 84 Hold-Out Lines): Double-Well Tunneling, L2 VPT2 Blow-Up & L3 1D-DVR/LAM Rescue",
        fontsize=12.8,
        fontweight="bold",
        color=PALETTE["slate"],
        y=0.955,
    )
    fig.text(
        0.5,
        0.022,
        "Experimental reference: Li et al., J. Chem. Phys. 2018, 148, 014304 (84 lines). Companion standalone booktabs table: l1_l7_Table3_challenge2_SCRIBE_pub.pdf.",
        ha="center",
        va="bottom",
        fontsize=8.0,
        fontstyle="italic",
        color=PALETTE["muted"],
    )

    stamp_bundle_footer(fig, bundle_state, "L1_FIG3")
    out_png = out_dir / "l1_l7_Fig3_challenge2_modular.png"
    out_pdf = out_dir / "l1_l7_Fig3_challenge2_modular.pdf"
    fig.savefig(out_png, dpi=300)
    fig.savefig(out_pdf)
    plt.close(fig)
    write_figure_manifest(
        out_dir,
        archetype_id="L1_FIG3",
        pathway_id="rotational_torq",
        companion_table_id="L1_L7_T3",
        png_path=out_png,
        pdf_path=out_pdf,
        datasource_path=ds_path if ds_path.is_file() else None,
        bundle_state=bundle_state,
    )
    return out_png, out_pdf


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Assemble L1-L7 Figure 3")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--campaign-slug", type=str, default="l1_l7_pure_abinitio")
    args = parser.parse_args(argv)

    out_png, out_pdf = assemble_fig3(args.data_dir, args.out_dir, args.campaign_slug)
    print(f"[assemble_l1_l7_fig3] Wrote {out_png} and {out_pdf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
