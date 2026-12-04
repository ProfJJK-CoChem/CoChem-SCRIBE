#!/usr/bin/env python3
"""Layer 3 Assembler: Figure F_S2 — Boys-Bernardi BSSE & Monomer Deformation E_def Convergence."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt

from .._common import BundleState, stamp_bundle_footer, write_figure_manifest
from .._common import pubstyle as ps
from . import panel_fs2_bsse_cbs as p_fs2
from . import verify_and_extract_vdw_extended as layer1


def load_or_extract(data_dir: Path | None, out_dir: Path, datasource: Path | None = None) -> tuple[dict, Path | None]:
    if datasource is not None and Path(datasource).is_file():
        return json.loads(Path(datasource).read_text(encoding="utf-8")), Path(datasource)
    ds_path = Path(out_dir) / "vdw_extended_datasource.json"
    if ds_path.exists():
        return json.loads(ds_path.read_text(encoding="utf-8")), ds_path
    if data_dir is None:
        raise FileNotFoundError(f"Datasource not found: {ds_path}")
    return layer1.extract_datasource(data_dir, out_dir), ds_path


def assemble(
    data_dir: Path | None,
    out_dir: Path,
    *,
    datasource: Path | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> tuple[Path, Path]:
    ps.use()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    data, ds_path = load_or_extract(data_dir, out_dir, datasource=datasource)

    fig, (ax_l, ax_r) = plt.subplots(
        1,
        2,
        figsize=(ps.DOUBLE_COLUMN_IN, 3.65),
        gridspec_kw={"width_ratios": [1.18, 1.0], "wspace": 0.30},
    )
    fig.subplots_adjust(left=0.08, right=0.98, top=0.84, bottom=0.19)

    p_fs2.render_binding_comparison(ax_l, data)
    p_fs2.render_bsse_edef_convergence(ax_r, data)

    fig.suptitle(
        r"$\mathrm{HCOOH\cdots H_2S}$ Counterpoise Binding Energies, BSSE & Monomer Deformation ($E_{\mathrm{def}}$)",
        fontsize=10.2,
        y=0.96,
    )

    stamp_bundle_footer(fig, bundle_state, "F_S2")
    pdf_path, png_path = ps.save(fig, out_dir / "F_S2_bsse_cbs_convergence", dpi=300, tight=False, close=True)
    write_figure_manifest(
        out_dir,
        archetype_id="F_S2",
        pathway_id="vdw_topos",
        companion_table_id="T1B",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=ds_path if ds_path and ds_path.is_file() else None,
        bundle_state=bundle_state,
    )
    return pdf_path, png_path


assemble_fs2 = assemble


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Assemble Figure F_S2.")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    pdf_p, png_p = assemble(args.data_dir, args.out_dir)
    print(f"OK {png_p.name} ({png_p.stat().st_size} B) + {pdf_p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
