"""Layer 3: Assembler for Keratin_F2_QM_vs_ATR_Authentic.png/.pdf."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from .._common import BundleState, stamp_bundle_footer, write_figure_manifest
from .panel_f2_qm_vs_atr import (
    plot_panel_a_measured_experimental,
    plot_panel_b_qm_fresnel_atr,
    plot_panel_c_dispersion_and_pending,
)


def _plot_from_verified_datasource(axes: np.ndarray, datasource: dict) -> None:
    qm_models = datasource.get("qm_atr_forward_models", [])
    colors = ["#08519c", "#e7298a", "#7570b3", "#d95f02", "#1b9e77"]

    # Panel (a): Verified QM vs ATR peak frequencies
    y = np.arange(len(qm_models), dtype=float)
    qm_pk = [float(r["strongest_qm_freq_cm1"]) for r in qm_models]
    atr_pk = [float(r["atr_peak_near_strongest_cm1"]) for r in qm_models]
    lbls = [str(r["key"]) for r in qm_models]
    axes[0].barh(y - 0.18, qm_pk, height=0.34, color="#64748B", label="QM Harmonic Peak")
    axes[0].barh(y + 0.18, atr_pk, height=0.34, color="#08519c", label="Fresnel ATR Peak (45°)")
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(lbls, fontsize=8.2)
    axes[0].invert_yaxis()
    axes[0].set_xlabel(r"Peak Wavenumber ($\mathrm{cm}^{-1}$)", fontsize=9.5)
    axes[0].set_title("(a) Strongest QM Harmonic vs. ATR Peak", fontsize=9.8, fontweight="bold", loc="left", pad=6)
    axes[0].spines["top"].set_visible(False)
    axes[0].spines["right"].set_visible(False)
    axes[0].grid(True, axis="x", linestyle=":", alpha=0.35)
    axes[0].legend(frameon=True, facecolor="white", fontsize=7.6)

    # Panel (b): Global ATR maximum absorbance per species
    max_au = [float(r["global_atr_max_au"]) for r in qm_models]
    axes[1].bar(y, max_au, color=colors[: len(qm_models)], edgecolor="#333333", lw=0.6)
    axes[1].set_xticks(y)
    axes[1].set_xticklabels(lbls, fontsize=7.6, rotation=18, ha="right")
    axes[1].set_ylabel("Global Fresnel ATR Max (AU)", fontsize=9.5)
    axes[1].set_title("(b) Forward-Modeled Diamond ATR Peak Amplitude", fontsize=9.8, fontweight="bold", loc="left", pad=6)
    axes[1].spines["top"].set_visible(False)
    axes[1].spines["right"].set_visible(False)
    axes[1].grid(True, axis="y", linestyle=":", alpha=0.35)

    # Panel (c): Exact Snell-Fresnel dispersion shifts + honest PENDING ONIOM slots
    plot_panel_c_dispersion_and_pending(axes[2], qm_models)


def build_f2(
    data_dir: Path | None,
    out_dir: Path,
    *,
    datasource: Path | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> tuple[Path, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.edgecolor": "#333333",
            "axes.linewidth": 0.9,
            "savefig.facecolor": "white",
        }
    )

    fig, axes = plt.subplots(
        1,
        3,
        figsize=(17.2, 5.8),
        gridspec_kw={"width_ratios": [1.15, 1.25, 0.95]},
        constrained_layout=True,
    )
    raw_ready = data_dir is not None and (Path(data_dir) / "kimmel_enamel.csv").is_file()
    if raw_ready and data_dir is not None:
        plot_panel_a_measured_experimental(axes[0], Path(data_dir))
        qm_results = plot_panel_b_qm_fresnel_atr(axes[1], Path(data_dir))
        plot_panel_c_dispersion_and_pending(axes[2], qm_results)
    elif datasource is not None and Path(datasource).is_file():
        ds = json.loads(Path(datasource).read_text(encoding="utf-8"))
        _plot_from_verified_datasource(axes, ds)
    else:
        raise FileNotFoundError("Supply either --data-dir with raw CSVs or --datasource keratin_authentic_datasource.json")

    fig.suptitle(
        "Authentic Experimental Diamond ATR-FTIR vs. Snell–Fresnel Forward-Modeled QM Harmonic Spectra (atr.py)",
        fontsize=11.5,
        fontweight="bold",
        y=1.03,
    )
    stamp_bundle_footer(fig, bundle_state, "KER_F2")

    png_path = out_dir / "Keratin_F2_QM_vs_ATR_Authentic.png"
    pdf_path = out_dir / "Keratin_F2_QM_vs_ATR_Authentic.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    write_figure_manifest(
        out_dir,
        archetype_id="KER_F2",
        pathway_id="keratin_cure",
        companion_table_id="TK_ATR_5Region",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=datasource,
        bundle_state=bundle_state,
    )
    return png_path, pdf_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Assemble Keratin_F2_QM_vs_ATR_Authentic.png/.pdf.")
    ap.add_argument("--data-dir", type=Path, default=None)
    ap.add_argument("--datasource", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--bundle-state", type=str, default=BundleState.AWAITING_HUMAN_VERIFICATION.value)
    args = ap.parse_args(argv)
    p_png, p_pdf = build_f2(args.data_dir, args.out_dir, datasource=args.datasource, bundle_state=args.bundle_state)
    print(f"Wrote {p_png} and {p_pdf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
