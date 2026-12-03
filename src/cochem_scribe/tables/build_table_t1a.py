"""Build clean booktabs LaTeX `_tabular.tex` fragment and DataFrame for Table T1A (Relative Energetics)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pandas as pd

from cochem_scribe.ledger.cochem_scribe_verifier import assert_zero_provenance_clutter
from cochem_scribe.tables.extract import extract_tables_datasource

T1A_COLUMNS: tuple[str, ...] = (
    "isomer_label",
    "motif_family",
    "hcooh_form",
    "dE_e_MMFF94s_kcal",
    "dE_e_GFNFF_kcal",
    "dE_e_GFN2_kcal",
    "dE_e_ANI2x_kcal",
    "dE_e_AIMNet2_kcal",
    "dE_e_MACE23L_kcal",
    "dE_e_MACE24M_kcal",
    "dE_e_r2SCAN3c_kcal",
    "dE_e_wB97XV_kcal",
    "dE_e_revDSD_kcal",
    "dE_0_revDSD_kcal",
    "dE_e_DLPNO_kcal",
    "dE_0_DLPNO_kcal",
)

T1A_HEADERS: dict[str, str] = {
    "isomer_label": "Isomer",
    "motif_family": "Motif",
    "hcooh_form": "Form",
    "dE_e_MMFF94s_kcal": "MMFF94s (kcal/mol)",
    "dE_e_GFNFF_kcal": "GFN-FF (kcal/mol)",
    "dE_e_GFN2_kcal": "GFN2-xTB (kcal/mol)",
    "dE_e_ANI2x_kcal": "ANI-2x (kcal/mol)",
    "dE_e_AIMNet2_kcal": "AIMNet2 (kcal/mol)",
    "dE_e_MACE23L_kcal": "MACE-23L (kcal/mol)",
    "dE_e_MACE24M_kcal": "MACE-24M (kcal/mol)",
    "dE_e_r2SCAN3c_kcal": "r2SCAN-3c (kcal/mol)",
    "dE_e_wB97XV_kcal": "wB97X-V (kcal/mol)",
    "dE_e_revDSD_kcal": "revDSD dE_e (kcal/mol)",
    "dE_0_revDSD_kcal": "revDSD dE_0 (kcal/mol)",
    "dE_e_DLPNO_kcal": "DLPNO dE_e (kcal/mol)",
    "dE_0_DLPNO_kcal": "DLPNO dE_0 (kcal/mol)",
}


def _format_isomer(label: str) -> str:
    return label.replace("isomer-", "Iso-").replace("_", r"\_")


def _format_motif(motif: str) -> str:
    mapping = {
        "OH_X": r"O--H$\cdots$S",
        "XH_O": r"S--H$\cdots$O",
        "CH_X": r"C--H$\cdots$X",
        "side_on": "Side-on",
        "cis": r"\textit{cis}-HCOOH",
    }
    return mapping.get(motif, motif.replace("_", r"\_"))


def _format_form(form: str) -> str:
    return r"\textit{" + form + "}"


def _fmt_num(val: float | None, decimals: int = 2) -> str:
    if val is None:
        return "---"
    return f"{val:.{decimals}f}"


def t1a_records_to_dataframe(records: list[dict[str, Any]]) -> pd.DataFrame:
    """Return a clean publication DataFrame for Table T1A with zero ORACLE provenance columns."""
    clean_rows = [{col: r.get(col) for col in T1A_COLUMNS} for r in records]
    return pd.DataFrame(clean_rows, columns=list(T1A_COLUMNS))


def generate_t1a_tabular(records: list[dict[str, Any]], campaign_slug: str) -> str:
    """Generate standalone manuscript-ready booktabs `_tabular.tex` for Table T1A."""
    uncertainties = sorted({r.get("uncertainty_label", "") for r in records if r.get("uncertainty_label")})
    unc_note = (
        uncertainties[0].replace("\u00b1", r"$\pm$").replace("\u2013", "--").replace("kcal/mol", r"$\mathrm{kcal\,mol^{-1}}$")
        if uncertainties
        else r"$\pm 0.2$--$0.5\,\mathrm{kcal\,mol^{-1}}$ [E]"
    )

    lines: list[str] = [
        f"% CoChem-SCRIBE v1.0 Publication Table T1A ({campaign_slug}) -- booktabs \\input{{}} fragment",
        "% Clean 9.5-10 pt publication formatting; zero provenance columns.",
        r"\begin{tabular}{@{}lllrrrrrrrrrrrrr@{}}",
        r"\toprule",
        (
            r" & & & \multicolumn{3}{c}{\textbf{FF / SQM}} & "
            r"\multicolumn{4}{c}{\textbf{MLFF}} & "
            r"\multicolumn{6}{c}{\textbf{DFT / WFT}} \\"
        ),
        r"\cmidrule(lr){4-6}\cmidrule(lr){7-10}\cmidrule(lr){11-16}",
        (
            r"\textbf{Isomer} & \textbf{Motif} & \textbf{Form} & "
            r"\shortstack{\textbf{MMFF}\\\textbf{94s}} & "
            r"\shortstack{\textbf{GFN-}\\\textbf{FF}} & "
            r"\shortstack{\textbf{GFN2}\\\textbf{-xTB}} & "
            r"\shortstack{\textbf{ANI}\\\textbf{-2x}} & "
            r"\shortstack{\textbf{AIM}\\\textbf{Net2}} & "
            r"\shortstack{\textbf{MACE}\\\textbf{23L}} & "
            r"\shortstack{\textbf{MACE}\\\textbf{24M}} & "
            r"\shortstack{\textbf{$r^2$SCAN}\\\textbf{-3c}} & "
            r"\shortstack{\textbf{$\omega$B97}\\\textbf{X-V}} & "
            r"\shortstack{\textbf{revDSD}\\$\Delta E_e$} & "
            r"\shortstack{\textbf{revDSD}\\$\Delta E_0$} & "
            r"\shortstack{\textbf{DLPNO}\\$\Delta E_e$} & "
            r"\shortstack{\textbf{DLPNO}\\$\Delta E_0$} \\"
        ),
        r"\midrule",
    ]

    for r in records:
        row_cells = [
            _format_isomer(r["isomer_label"]),
            _format_motif(r["motif_family"]),
            _format_form(r["hcooh_form"]),
            _fmt_num(r["dE_e_MMFF94s_kcal"]),
            _fmt_num(r["dE_e_GFNFF_kcal"]),
            _fmt_num(r["dE_e_GFN2_kcal"]),
            _fmt_num(r["dE_e_ANI2x_kcal"]),
            _fmt_num(r["dE_e_AIMNet2_kcal"]),
            _fmt_num(r["dE_e_MACE23L_kcal"]),
            _fmt_num(r["dE_e_MACE24M_kcal"]),
            _fmt_num(r["dE_e_r2SCAN3c_kcal"]),
            _fmt_num(r["dE_e_wB97XV_kcal"]),
            _fmt_num(r["dE_e_revDSD_kcal"]),
            _fmt_num(r["dE_0_revDSD_kcal"]),
            _fmt_num(r["dE_e_DLPNO_kcal"]),
            _fmt_num(r["dE_0_DLPNO_kcal"]),
        ]
        lines.append(" & ".join(row_cells) + r" \\")

    lines.extend(
        [
            r"\bottomrule",
            r"\end{tabular}",
            r"\par\vspace{5pt}",
            (
                r"{\footnotesize\raggedright\textit{Notes:} All relative energies in $\mathrm{kcal\,mol^{-1}}$ "
                r"referenced to the global minimum (Iso-00). $\Delta E_e$: electronic energy; $\Delta E_0$: "
                r"zero-point corrected energy (revDSD-PBEP86-D4 harmonic ZPVE). Estimated reference uncertainty: "
                + unc_note
                + r".\par}"
            ),
        ]
    )
    tex = "\n".join(lines) + "\n"
    assert_zero_provenance_clutter(tex, label=f"{campaign_slug}_T1A_SCRIBE_tabular.tex")
    return tex


def build_t1a(data_dir: str | Path, out_dir: str | Path, campaign_slug: str) -> Path:
    """Build and atomically write `{campaign_slug}_T1A_SCRIBE_tabular.tex`."""
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    ds_path = out_root / "tables_datasource.json"
    if ds_path.exists():
        ds = json.loads(ds_path.read_text(encoding="utf-8"))
    else:
        ds = extract_tables_datasource(data_dir, out_root, campaign_slug)

    tex = generate_t1a_tabular(ds["tables"]["T1A"], campaign_slug)
    out_path = out_root / f"{campaign_slug}_T1A_SCRIBE_tabular.tex"
    tmp = out_path.with_suffix(".tex.tmp")
    tmp.write_text(tex, encoding="utf-8", newline="\n")
    os.replace(tmp, out_path)
    return out_path


__all__ = [
    "T1A_COLUMNS",
    "T1A_HEADERS",
    "build_t1a",
    "generate_t1a_tabular",
    "t1a_records_to_dataframe",
]
