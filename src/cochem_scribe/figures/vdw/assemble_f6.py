#!/usr/bin/env python3
"""
Layer 3 Assembler: assemble_f6.py
Assembles Figure F6 (4-Panel Statistical Benchmarking Suite vs. DLPNO-CCSD(T1)/CBS
and 0%-centered symlog B_e) from Layer 2 panel modules.
Emits hcooh-hsh_F6_modular.png (300 DPI, 7.0 in wide) and hcooh-hsh_F6_modular.pdf.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt


from .._common import BundleState, stamp_bundle_footer, write_figure_manifest
from . import panel_f6_a_parity
from . import panel_f6_b_be_symlog
from . import panel_f6_c_bland_altman
from . import panel_f6_d_rank
from .verify_and_extract_f6_f7 import DATASOURCE_FILENAME, extract_f6_f7_datasource

OUT_BASENAME = "hcooh-hsh_F6_modular"


def _import_pubstyle(data_dir: Path | None = None):
    from .._common import load_pubstyle
    return load_pubstyle()


def assemble_f6(
    data_dir: Path | None,
    out_dir: Path,
    datasource_path: Path | None = None,
    close: bool = True,
    *,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> dict[str, Any]:
    """Assemble and save Figure F6 (7.0 in x 5.75 in, 300 DPI)."""
    ps = _import_pubstyle(data_dir)
    ps.use()

    out_dir = Path(out_dir)
    ds_path = datasource_path or (out_dir / DATASOURCE_FILENAME)
    if not ds_path.is_file():
        if data_dir is None:
            raise FileNotFoundError(f"Datasource not found: {ds_path}")
        datasource = extract_f6_f7_datasource(data_dir, out_dir)
    else:
        datasource = json.loads(ds_path.read_text(encoding="utf-8"))

    fig, ((ax_a, ax_b), (ax_c, ax_d)) = plt.subplots(
        2,
        2,
        figsize=(ps.DOUBLE_COLUMN_IN, 5.75),
    )
    fig.subplots_adjust(left=0.090, right=0.985, top=0.942, bottom=0.125, wspace=0.29, hspace=0.45)

    res_a = panel_f6_a_parity.draw_panel(ax_a, datasource, ps)
    res_b = panel_f6_b_be_symlog.draw_panel(ax_b, datasource, ps)
    res_c = panel_f6_c_bland_altman.draw_panel(ax_c, datasource, ps)
    res_d = panel_f6_d_rank.draw_panel(ax_d, datasource, ps)

    state = stamp_bundle_footer(fig, bundle_state, "F6")
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path, png_path = ps.save(fig, out_dir / OUT_BASENAME, dpi=ps.DPI, tight=False, close=close)
    manifest_path = write_figure_manifest(
        out_dir,
        archetype_id="F6",
        pathway_id="vdw_topos",
        companion_table_id="T_STAT",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=ds_path if ds_path.is_file() else None,
        bundle_state=state,
    )

    return {
        "status": "final",
        "bundle_state": state,
        "manifest": manifest_path,
        "pdf": pdf_path,
        "png": png_path,
        "fig": None if close else fig,
        "panels": {"a": res_a, "b": res_b, "c": res_c, "d": res_d},
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Layer 3 Assembler: Build hcooh-hsh_F6_modular.png/.pdf.")
    parser.add_argument("--data-dir", type=Path, required=True, help="Directory with staged CSVs and pubstyle.py.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for F6 figures.")
    parser.add_argument("--datasource", type=Path, default=None, help="Optional path to f6_f7_datasource.json.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    res = assemble_f6(args.data_dir, args.out_dir, datasource_path=args.datasource, close=True)
    print(f"OK {res['png'].name} & {res['pdf'].name} (symlog ylim={res['panels']['b']['ylim']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
