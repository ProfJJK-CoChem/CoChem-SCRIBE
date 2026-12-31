"""Build clean booktabs LaTeX `_tabular.tex` fragment and DataFrame for Table T2A (Rotational Constants)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pandas as pd

from cochem_scribe.ledger.cochem_scribe_verifier import assert_zero_provenance_clutter
from cochem_scribe.tables.extract import extract_tables_datasource

T2A_COLUMNS: tuple[str, ...] = (
    "isomer_label",
    "motif_family",
    "A_e_revDSD_MHz",
    "B_e_revDSD_MHz",
    "C_e_revDSD_MHz",
    "A_0_revDSD_MHz",
    "B_0_revDSD_MHz",
    "C_0_revDSD_MHz",
    "Ray_kappa",
    "Inertial_Defect_Delta0_uA2",
    "Planar_Moment_Pcc_uA2",
    "Percent_Error_Be_GFN2",
    "Percent_Error_Be_MACE24M",
    "Percent_Error_Be_r2SCAN3c",
    "Percent_Error_Be_wB97XV",
)

T2A_HEADERS: dict[str, str] = {
    "isomer_label": "Isomer",
    "motif_family": "Motif",
    "A_e_revDSD_MHz": "A_e (MHz)",
    "B_e_revDSD_MHz": "B_e (MHz)",
    "C_e_revDSD_MHz": "C_e (MHz)",
    "A_0_revDSD_MHz": "A_0 (MHz)",
    "B_0_revDSD_MHz": "B_0 (MHz)",
    "C_0_revDSD_MHz": "C_0 (MHz)",
    "Ray_kappa": "Ray kappa",
    "Inertial_Defect_Delta0_uA2": "Delta_0 (u A^2)",
    "Planar_Moment_Pcc_uA2": "P_cc (u A^2)",
    "Percent_Error_Be_GFN2": "GFN2-xTB %Err B_e",
    "Percent_Error_Be_MACE24M": "MACE-24M %Err B_e",
    "Percent_Error_Be_r2SCAN3c": "r2SCAN-3c %Err B_e",
    "Percent_Error_Be_wB97XV": "wB97X-V %Err B_e",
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


def _fmt_math_num(val: float | None, decimals: int = 2, signed: bool = False) -> str:
    if val is None:
        return "---"
    if signed:
        sign = "+" if val >= 0 else "-"
        return f"${sign}{abs(val):.{decimals}f}$"
    if val < 0:
        return f"$-{abs(val):.{decimals}f}$"
    return f"${val:.{decimals}f}$"


def t2a_records_to_dataframe(records: list[dict[str, Any]]) -> pd.DataFrame:
    """Return a clean publication DataFrame for Table T2A with zero ORACLE provenance columns."""
    clean_rows = [{col: r.get(col) for col in T2A_COLUMNS} for r in records]
    return pd.DataFrame(clean_rows, columns=list(T2A_COLUMNS))


def generate_t2a_tabular(records: list[dict[str, Any]], campaign_slug: str) -> str:
    """Generate standalone manuscript-ready booktabs `_tabular.tex` for Table T2A."""
    uncertainties = sorted({r.get("uncertainty_label", "") for r in records if r.get("uncertainty_label")})
    if uncertainties:
        raw_u = uncertainties[0].replace("\u00b1", r"$\pm$").replace("\u2013", "--")
        unc_note = raw_u.replace(" %", r"\,\%") if " %" in raw_u else raw_u.replace("%", r"\%")
    else:
        unc_note = r"$\pm 0.5$--$2\,\%$ [E]"

    lines: list[str] = [
        f"% CoChem-SCRIBE v1.0 Publication Table T2A ({campaign_slug}) -- booktabs \\input{{}} fragment",
        "% Clean 9.5-10 pt publication formatting; zero provenance columns.",
        r"\begin{tabular}{@{}llrrrrrrrrrrrrr@{}}",
        r"\toprule",
        (
            r" & & \multicolumn{3}{c}{\textbf{revDSD Equil.\ (MHz)}} & "
            r"\multicolumn{3}{c}{\textbf{revDSD VPT2 (MHz)}} & "
            r"\multicolumn{3}{c}{\textbf{Asymmetry \& Planarity}} & "
            r"\multicolumn{4}{c}{\textbf{Signed \% Error in $B_e$}} \\"
        ),
        r"\cmidrule(lr){3-5}\cmidrule(lr){6-8}\cmidrule(lr){9-11}\cmidrule(lr){12-15}",
        (
            r"\textbf{Isomer} & \textbf{Motif} & "
            r"$A_e$ & $B_e$ & $C_e$ & "
            r"$A_0$ & $B_0$ & $C_0$ & "
            r"$\kappa$ & "
            r"\shortstack{$\Delta_0$\\($\mathrm{u\,\AA^2}$)} & "
            r"\shortstack{$P_{cc}$\\($\mathrm{u\,\AA^2}$)} & "
            r"\shortstack{\textbf{GFN2}\\\textbf{-xTB}} & "
            r"\shortstack{\textbf{MACE}\\\textbf{24M}} & "
            r"\shortstack{\textbf{$r^2$SCAN}\\\textbf{-3c}} & "
            r"\shortstack{\textbf{$\omega$B97}\\\textbf{X-V}} \\"
        ),
        r"\midrule",
    ]

    for r in records:
        row_cells = [
            _format_isomer(r["isomer_label"]),
            _format_motif(r["motif_family"]),
            f"{r['A_e_revDSD_MHz']:.1f}",
            f"{r['B_e_revDSD_MHz']:.2f}",
            f"{r['C_e_revDSD_MHz']:.2f}",
            f"{r['A_0_revDSD_MHz']:.1f}",
            f"{r['B_0_revDSD_MHz']:.2f}",
            f"{r['C_0_revDSD_MHz']:.2f}",
            _fmt_math_num(r["Ray_kappa"], 4),
            _fmt_math_num(r["Inertial_Defect_Delta0_uA2"], 2),
            f"{r['Planar_Moment_Pcc_uA2']:.2f}",
            _fmt_math_num(r["Percent_Error_Be_GFN2"], 2, signed=True),
            _fmt_math_num(r["Percent_Error_Be_MACE24M"], 2, signed=True),
            _fmt_math_num(r["Percent_Error_Be_r2SCAN3c"], 2, signed=True),
            _fmt_math_num(r["Percent_Error_Be_wB97XV"], 2, signed=True),
        ]
        lines.append(" & ".join(row_cells) + r" \\")

    lines.extend(
        [
            r"\bottomrule",
            r"\end{tabular}",
            r"\par\vspace{5pt}",
            (
                r"{\footnotesize\raggedright\textit{Notes:} Equilibrium ($A_e, B_e, C_e$) and vibrationally averaged "
                r"ground-state ($A_0, B_0, C_0$) rotational constants computed at the revDSD-PBEP86-D4 reference level. "
                r"Ray's asymmetry parameter $\kappa$, inertial defect $\Delta_0 = I_c - I_a - I_b$, and out-of-plane "
                r"planar moment $P_{cc} = -\Delta_0/2$. Signed percentage errors in $B_e$ are referenced to revDSD-PBEP86-D4. "
                r"Estimated reference uncertainty: "
                + unc_note
                + r".\par}"
            ),
        ]
    )
    tex = "\n".join(lines) + "\n"
    assert_zero_provenance_clutter(tex, label=f"{campaign_slug}_T2A_SCRIBE_tabular.tex")
    return tex


def build_t2a(data_dir: str | Path, out_dir: str | Path, campaign_slug: str) -> Path:
    """Build and atomically write `{campaign_slug}_T2A_SCRIBE_tabular.tex`."""
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    ds_path = out_root / "tables_datasource.json"
    if ds_path.exists():
        ds = json.loads(ds_path.read_text(encoding="utf-8"))
    else:
        ds = extract_tables_datasource(data_dir, out_root, campaign_slug)

    tex = generate_t2a_tabular(ds["tables"]["T2A"], campaign_slug)
    out_path = out_root / f"{campaign_slug}_T2A_SCRIBE_tabular.tex"
    tmp = out_path.with_suffix(".tex.tmp")
    tmp.write_text(tex, encoding="utf-8", newline="\n")
    os.replace(tmp, out_path)
    return out_path


__all__ = [
    "T2A_COLUMNS",
    "T2A_HEADERS",
    "build_t2a",
    "generate_t2a_tabular",
    "t2a_records_to_dataframe",
]
