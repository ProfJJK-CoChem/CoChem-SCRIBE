"""Build clean booktabs LaTeX `_tabular.tex` fragment and DataFrame for Table T3 (NBO, QTAIM & LED)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pandas as pd

from cochem_scribe.ledger.cochem_scribe_verifier import assert_zero_provenance_clutter
from cochem_scribe.tables.extract import extract_tables_datasource

T3_COLUMNS: tuple[str, ...] = (
    "isomer_label",
    "primary_nbo",
    "E2_primary_kcal",
    "secondary_nbo",
    "E2_secondary_kcal",
    "Delta_q_NPA_me",
    "QTAIM_rho_BCP_au",
    "QTAIM_laplacian_BCP_au",
    "QTAIM_H_BCP_au",
    "QTAIM_ellipticity",
    "LED_E_elstat_kcal",
    "LED_E_exch_kcal",
    "LED_E_disp_total_kcal",
    "LED_E_CT_total_kcal",
    "LED_dE_triples_kcal",
)

T3_HEADERS: dict[str, str] = {
    "isomer_label": "Isomer",
    "primary_nbo": "Primary NBO",
    "E2_primary_kcal": "E(2)_1 (kcal/mol)",
    "secondary_nbo": "Secondary NBO",
    "E2_secondary_kcal": "E(2)_2 (kcal/mol)",
    "Delta_q_NPA_me": "Delta q_NPA (me)",
    "QTAIM_rho_BCP_au": "rho_BCP (a.u.)",
    "QTAIM_laplacian_BCP_au": "laplacian_BCP (a.u.)",
    "QTAIM_H_BCP_au": "H_BCP (a.u.)",
    "QTAIM_ellipticity": "ellipticity",
    "LED_E_elstat_kcal": "E_elstat (kcal/mol)",
    "LED_E_exch_kcal": "E_exch (kcal/mol)",
    "LED_E_disp_total_kcal": "E_disp (kcal/mol)",
    "LED_E_CT_total_kcal": "E_CT (kcal/mol)",
    "LED_dE_triples_kcal": "dE_(T) (kcal/mol)",
}


def _format_isomer(label: str) -> str:
    return label.replace("isomer-", "Iso-").replace("_", r"\_")


def _format_nbo_interaction(raw: str) -> str:
    """Convert Unicode NBO donor-acceptor strings to clean LaTeX math."""
    s = raw.strip()
    exact_map = {
        "n_S(3p) \u2192 \u03c3*(O-H)": r"$n_{\mathrm{S}}(3p)\!\to\!\sigma^*(\text{O--H})$",
        "n_O=C \u2192 \u03c3*(S-H)": r"$n_{\mathrm{O=C}}\!\to\!\sigma^*(\text{S--H})$",
        "n_O-H \u2192 \u03c3*(S-H)": r"$n_{\mathrm{O-H}}\!\to\!\sigma^*(\text{S--H})$",
        "C-H \u22ef S": r"$\text{C--H}\cdots\text{S}$",
    }
    if s in exact_map:
        return exact_map[s]
    s = s.replace("\u2192", r"$\to$")
    s = s.replace("\u03c3*", r"$\sigma^*$")
    s = s.replace("\u22ef", r"$\cdots$")
    s = s.replace("_", r"\_")
    return s


def _fmt_num(val: float | None, decimals: int = 2) -> str:
    if val is None:
        return "---"
    if val < 0:
        return f"$-{abs(val):.{decimals}f}$"
    return f"${val:.{decimals}f}$"


def _fmt_sci_latex(val: float) -> str:
    mantissa, exp = f"{val:.2e}".split("e")
    return f"{mantissa} \\times 10^{{{int(exp)}}}"


def t3_records_to_dataframe(records: list[dict[str, Any]]) -> pd.DataFrame:
    """Return a clean publication DataFrame for Table T3 with zero ORACLE provenance columns."""
    clean_rows = [{col: r.get(col) for col in T3_COLUMNS} for r in records]
    return pd.DataFrame(clean_rows, columns=list(T3_COLUMNS))


def generate_t3_tabular(records: list[dict[str, Any]], campaign_slug: str) -> str:
    """Generate standalone manuscript-ready booktabs `_tabular.tex` for Table T3."""
    caveats = sorted({r.get("mandatory_caveat", "") for r in records if r.get("mandatory_caveat")})
    caveat_text = (
        caveats[0]
        if caveats
        else "Only total energy is observable; LED and NBO decompositions are interpretation frameworks."
    )

    residuals = [
        abs(r["LED_Sum_Rule_Residual_Eh"])
        for r in records
        if r.get("LED_Sum_Rule_Residual_Eh") is not None
    ]
    max_res_note = (
        f"LED sum-rule residuals are all $\\le {_fmt_sci_latex(max(residuals))}\\,E_h$."
        if residuals
        else ""
    )

    lines: list[str] = [
        f"% CoChem-SCRIBE v1.0 Publication Table T3 ({campaign_slug}) -- booktabs \\input{{}} fragment",
        "% Clean 9.5-10 pt publication formatting; zero provenance columns.",
        r"\begin{tabular}{@{}llrlrrrrrrrrrrr@{}}",
        r"\toprule",
        (
            r" & \multicolumn{5}{c}{\textbf{NBO 7 Donor--Acceptor \& NPA}} & "
            r"\multicolumn{4}{c}{\textbf{QTAIM BCP (a.u.)}} & "
            r"\multicolumn{5}{c}{\textbf{DLPNO-CCSD(T) LED ($\mathrm{kcal\,mol^{-1}}$)}} \\"
        ),
        r"\cmidrule(lr){2-6}\cmidrule(lr){7-10}\cmidrule(lr){11-15}",
        (
            r"\textbf{Isomer} & "
            r"\textbf{Primary NBO} & "
            r"\shortstack{$E^{(2)}_1$\\(kcal)} & "
            r"\textbf{Secondary} & "
            r"\shortstack{$E^{(2)}_2$\\(kcal)} & "
            r"\shortstack{$\Delta q_{\mathrm{NPA}}$\\(m$e$)} & "
            r"$\rho$ & "
            r"$\nabla^2\rho$ & "
            r"$H$ & "
            r"$\varepsilon$ & "
            r"$E_{\mathrm{elstat}}$ & "
            r"$E_{\mathrm{exch}}$ & "
            r"$E_{\mathrm{disp}}$ & "
            r"$E_{\mathrm{CT}}$ & "
            r"$\Delta E_{(T)}$ \\"
        ),
        r"\midrule",
    ]

    for r in records:
        row_cells = [
            _format_isomer(r["isomer_label"]),
            _format_nbo_interaction(r["primary_nbo"]),
            _fmt_num(r["E2_primary_kcal"], 1),
            _format_nbo_interaction(r["secondary_nbo"]),
            _fmt_num(r["E2_secondary_kcal"], 1),
            _fmt_num(r["Delta_q_NPA_me"], 2),
            f"{r['QTAIM_rho_BCP_au']:.4f}",
            f"{r['QTAIM_laplacian_BCP_au']:.4f}",
            _fmt_num(r["QTAIM_H_BCP_au"], 4),
            f"{r['QTAIM_ellipticity']:.3f}",
            _fmt_num(r["LED_E_elstat_kcal"], 2),
            _fmt_num(r["LED_E_exch_kcal"], 2),
            _fmt_num(r["LED_E_disp_total_kcal"], 2),
            _fmt_num(r["LED_E_CT_total_kcal"], 2),
            _fmt_num(r["LED_dE_triples_kcal"], 2),
        ]
        lines.append(" & ".join(row_cells) + r" \\")

    lines.extend(
        [
            r"\bottomrule",
            r"\end{tabular}",
            r"\par\vspace{5pt}",
            (
                r"{\footnotesize\raggedright\textit{Notes:} $E^{(2)}_1, E^{(2)}_2$ in $\mathrm{kcal\,mol^{-1}}$; "
                r"$\Delta q_{\mathrm{NPA}}$ in milli-electrons (m$e$). Dashes (---) denote isomers without "
                r"DLPNO-CCSD(T) LED partitioning in this campaign stage. "
                + max_res_note
                + " "
                + caveat_text
                + r"\par}"
            ),
        ]
    )
    tex = "\n".join(lines) + "\n"
    assert_zero_provenance_clutter(tex, label=f"{campaign_slug}_T3_SCRIBE_tabular.tex")
    return tex


def build_t3(data_dir: str | Path, out_dir: str | Path, campaign_slug: str) -> Path:
    """Build and atomically write `{campaign_slug}_T3_SCRIBE_tabular.tex`."""
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    ds_path = out_root / "tables_datasource.json"
    if ds_path.exists():
        ds = json.loads(ds_path.read_text(encoding="utf-8"))
    else:
        ds = extract_tables_datasource(data_dir, out_root, campaign_slug)

    tex = generate_t3_tabular(ds["tables"]["T3"], campaign_slug)
    out_path = out_root / f"{campaign_slug}_T3_SCRIBE_tabular.tex"
    tmp = out_path.with_suffix(".tex.tmp")
    tmp.write_text(tex, encoding="utf-8", newline="\n")
    os.replace(tmp, out_path)
    return out_path


__all__ = [
    "T3_COLUMNS",
    "T3_HEADERS",
    "build_t3",
    "generate_t3_tabular",
    "t3_records_to_dataframe",
]
