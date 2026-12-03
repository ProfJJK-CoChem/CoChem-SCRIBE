"""Build clean booktabs LaTeX `_tabular.tex` fragment and DataFrame for L1-L7 Table 1 (Master Benchmark)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pandas as pd

from cochem_scribe.ledger.cochem_scribe_verifier import assert_zero_provenance_clutter
from cochem_scribe.tables.extract import extract_l1_l7_datasource

COMPLEX_LATEX_NAMES: dict[str, str] = {
    "fm_co2_iso1": r"Formamide--$\mathrm{CO_2}$ Iso I",
    "fm_co2_iso2": r"Formamide--$\mathrm{CO_2}$ Iso II",
    "hcooh_dme": r"$\mathrm{HCOOH\cdots O(CH_3)_2}$",
    "dcooh_dme": r"$\mathrm{DCOOH\cdots O(CH_3)_2}$",
    "hcooh_cbu": r"$\mathrm{HCOOH\cdots C_4H_6O}$",
    "hcooh_nh3": r"$\mathrm{HCOOH\cdots NH_3}$",
}

CHALLENGE_SHORT: dict[str, str] = {
    "fm_co2_iso1": r"C1 ($^{14}\mathrm{N}$ HFS)",
    "fm_co2_iso2": r"C1 ($^{14}\mathrm{N}$ HFS)",
    "hcooh_dme": r"C3 (Floppy LAM)",
    "dcooh_dme": r"C1+C3 ($^{2}\mathrm{H}$/LAM)",
    "hcooh_cbu": r"C2+C3 (DVR/LAM)",
    "hcooh_nh3": r"C1+C2 (HFS/Rotor)",
}

CHALLENGE_PLAIN: dict[str, str] = {
    "fm_co2_iso1": "C1 (14N HFS)",
    "fm_co2_iso2": "C1 (14N HFS)",
    "hcooh_dme": "C3 (Floppy LAM)",
    "dcooh_dme": "C1+C3 (2H/LAM)",
    "hcooh_cbu": "C2+C3 (DVR/LAM)",
    "hcooh_nh3": "C1+C2 (HFS/Rotor)",
}

L1L7_T1_COLUMNS: tuple[str, ...] = (
    "Complex",
    "Challenge",
    "N_lines",
    "L1_RMSD_MHz",
    "L2_RMSD_MHz",
    "L3_RMSD_MHz",
    "L4_RMSD_MHz",
    "L5_RMSD_MHz",
    "L6_RMSD_MHz",
    "L7_RMSD_MHz",
    "L1_dB_pct",
    "L2_dB_pct",
    "L3_dB_pct",
    "L4_dB_pct",
)


def _fmt_rmsd(lv_data: dict[str, Any], is_pending_lines: bool) -> str:
    val = lv_data.get("rmsd_MHz")
    if val is None:
        return "PEND" if is_pending_lines else "Q"
    s = f"{val:.1f}"
    if lv_data.get("audit_flagged"):
        return r"\textcolor{red!75!black}{\textbf{" + s + r"}$^{\dagger}$}"
    return s


def _fmt_db(lv_data: dict[str, Any]) -> str:
    val = lv_data.get("dB_pct")
    if val is None:
        return "Q"
    s = f"{val:+.2f}"
    if lv_data.get("audit_flagged"):
        return r"\textcolor{red!75!black}{\textbf{" + s + r"}$^{\dagger}$}"
    return s


def _cell_rmsd_plain(lv_data: dict[str, Any], is_pending_lines: bool) -> Any:
    val = lv_data.get("rmsd_MHz")
    if val is None:
        return "PENDING" if is_pending_lines else "Q"
    return round(float(val), 1)


def _cell_db_plain(lv_data: dict[str, Any]) -> Any:
    val = lv_data.get("dB_pct")
    if val is None:
        return "Q"
    return round(float(val), 2)


def l1_l7_t1_to_dataframe(ds: dict[str, Any]) -> pd.DataFrame:
    """Return a clean publication DataFrame for L1-L7 Table 1 (zero ORACLE provenance clutter)."""
    rows: list[dict[str, Any]] = []
    for comp in ds["complexes"]:
        cid = comp["complex_id"]
        n_lines = comp["n_exp_lines"]
        is_pend = n_lines == 0
        lvs = comp["levels"]
        rows.append(
            {
                "Complex": comp.get("plain_name", cid),
                "Challenge": CHALLENGE_PLAIN.get(cid, "Benchmark"),
                "N_lines": n_lines if n_lines > 0 else "PENDING",
                "L1_RMSD_MHz": _cell_rmsd_plain(lvs["L1"], is_pend),
                "L2_RMSD_MHz": _cell_rmsd_plain(lvs["L2"], is_pend),
                "L3_RMSD_MHz": _cell_rmsd_plain(lvs["L3"], is_pend),
                "L4_RMSD_MHz": _cell_rmsd_plain(lvs["L4"], False),
                "L5_RMSD_MHz": _cell_rmsd_plain(lvs["L5"], False),
                "L6_RMSD_MHz": _cell_rmsd_plain(lvs["L6"], False),
                "L7_RMSD_MHz": _cell_rmsd_plain(lvs["L7"], False),
                "L1_dB_pct": _cell_db_plain(lvs["L1"]),
                "L2_dB_pct": _cell_db_plain(lvs["L2"]),
                "L3_dB_pct": _cell_db_plain(lvs["L3"]),
                "L4_dB_pct": _cell_db_plain(lvs["L4"]),
            }
        )
    p_common = {p["tier"]: p for p in ds["pareto_common_fm_co2"]}
    p_full5 = {p["tier"]: p for p in ds["pareto_full5"]}
    rows.append(
        {
            "Complex": "Mean (Common L1-L5, 2)",
            "Challenge": "Pareto Eval.",
            "N_lines": 730,
            "L1_RMSD_MHz": round(float(p_common["L1"]["rmsd_MHz"]), 1),
            "L2_RMSD_MHz": round(float(p_common["L2"]["rmsd_MHz"]), 1),
            "L3_RMSD_MHz": round(float(p_common["L3"]["rmsd_MHz"]), 1),
            "L4_RMSD_MHz": round(float(p_common["L4"]["rmsd_MHz"]), 1),
            "L5_RMSD_MHz": round(float(p_common["L5"]["rmsd_MHz"]), 1),
            "L6_RMSD_MHz": "Q",
            "L7_RMSD_MHz": "Q",
            "L1_dB_pct": "--",
            "L2_dB_pct": "--",
            "L3_dB_pct": "--",
            "L4_dB_pct": "--",
        }
    )
    rows.append(
        {
            "Complex": "Mean (All Active, 5)",
            "Challenge": "Full Suite",
            "N_lines": 871,
            "L1_RMSD_MHz": round(float(p_full5["L1"]["rmsd_MHz"]), 1),
            "L2_RMSD_MHz": round(float(p_full5["L2"]["rmsd_MHz"]), 1),
            "L3_RMSD_MHz": round(float(p_full5["L3"]["rmsd_MHz"]), 1),
            "L4_RMSD_MHz": "Q",
            "L5_RMSD_MHz": "Q",
            "L6_RMSD_MHz": "Q",
            "L7_RMSD_MHz": "Q",
            "L1_dB_pct": "--",
            "L2_dB_pct": "--",
            "L3_dB_pct": "--",
            "L4_dB_pct": "--",
        }
    )
    for idx in (1, 2):
        rows.append(
            {
                "Complex": f"Reserved Target {idx}",
                "Challenge": "Blind Campaign",
                "N_lines": "PENDING",
                "L1_RMSD_MHz": "Q",
                "L2_RMSD_MHz": "Q",
                "L3_RMSD_MHz": "Q",
                "L4_RMSD_MHz": "Q",
                "L5_RMSD_MHz": "Q",
                "L6_RMSD_MHz": "Q",
                "L7_RMSD_MHz": "Q",
                "L1_dB_pct": "Q",
                "L2_dB_pct": "Q",
                "L3_dB_pct": "Q",
                "L4_dB_pct": "Q",
            }
        )
    return pd.DataFrame(rows, columns=list(L1L7_T1_COLUMNS))


def generate_l1_l7_table1_tabular(ds: dict[str, Any]) -> str:
    """Generate clean 9.5 pt booktabs `_tabular.tex` fragment for L1-L7 Table 1."""
    lines: list[str] = [
        "% CoChem-SCRIBE v1.0 Publication Table 1 (L1-L7 Master Benchmark) -- booktabs \\input{} fragment",
        "% Clean 9.5 pt publication formatting; zero provenance clutter.",
        r"\begin{tabular}{@{}llrcccccccrrrr@{}}",
        r"\toprule",
        (
            r" & & & \multicolumn{7}{c}{\textbf{Hold-Out Transition RMSD (MHz)}} & "
            r"\multicolumn{4}{c}{\textbf{Signed $\Delta B_0 / B_0^{\mathrm{exp}}$ (\%)}} \\"
        ),
        r"\cmidrule(lr){4-10}\cmidrule(lr){11-14}",
        (
            r"\textbf{Complex} & \textbf{Challenge} & \textbf{$N_{\mathrm{lines}}$} & "
            r"\textbf{L1} & \textbf{L2} & \textbf{L3} & \textbf{L4} & \textbf{L5} & \textbf{L6} & \textbf{L7} & "
            r"\textbf{L1} & \textbf{L2} & \textbf{L3} & \textbf{L4} \\"
        ),
        r"\midrule",
    ]

    for comp in ds["complexes"]:
        cid = comp["complex_id"]
        n_lines = comp["n_exp_lines"]
        n_str = str(n_lines) if n_lines > 0 else "PEND"
        is_pend_lines = n_lines == 0
        lvs = comp["levels"]
        row = [
            COMPLEX_LATEX_NAMES.get(cid, comp["plain_name"]),
            CHALLENGE_SHORT.get(cid, "Benchmark"),
            n_str,
            _fmt_rmsd(lvs["L1"], is_pend_lines),
            _fmt_rmsd(lvs["L2"], is_pend_lines),
            _fmt_rmsd(lvs["L3"], is_pend_lines),
            _fmt_rmsd(lvs["L4"], False),
            _fmt_rmsd(lvs["L5"], False),
            _fmt_rmsd(lvs["L6"], False),
            _fmt_rmsd(lvs["L7"], False),
            _fmt_db(lvs["L1"]),
            _fmt_db(lvs["L2"]),
            _fmt_db(lvs["L3"]),
            _fmt_db(lvs["L4"]),
        ]
        lines.append(" & ".join(row) + r" \\")

    lines.append(r"\midrule")
    p_common = {p["tier"]: p for p in ds["pareto_common_fm_co2"]}
    p_full5 = {p["tier"]: p for p in ds["pareto_full5"]}
    lines.append(
        " & ".join(
            [
                r"\textbf{Mean (Common L1--L5, 2)}",
                r"Pareto Eval.",
                "730",
                f"{p_common['L1']['rmsd_MHz']:.1f}",
                f"{p_common['L2']['rmsd_MHz']:.1f}",
                r"\textbf{" + f"{p_common['L3']['rmsd_MHz']:.1f}" + r"}",
                r"\textcolor{red!75!black}{\textbf{" + f"{p_common['L4']['rmsd_MHz']:.1f}" + r"}$^{\dagger}$}",
                r"\textcolor{red!75!black}{\textbf{" + f"{p_common['L5']['rmsd_MHz']:.1f}" + r"}$^{\dagger}$}",
                "Q",
                "Q",
                "--",
                "--",
                "--",
                "--",
            ]
        )
        + r" \\"
    )
    lines.append(
        " & ".join(
            [
                r"\textbf{Mean (All Active, 5)}",
                r"Full Suite",
                "871",
                f"{p_full5['L1']['rmsd_MHz']:.1f}",
                f"{p_full5['L2']['rmsd_MHz']:.1f}",
                r"\textbf{" + f"{p_full5['L3']['rmsd_MHz']:.1f}" + r"}",
                "Q",
                "Q",
                "Q",
                "Q",
                "--",
                "--",
                "--",
                "--",
            ]
        )
        + r" \\"
    )
    lines.append(r"\midrule")
    lines.append(
        r"\textit{Reserved Target 1} & \textit{Blind Campaign} & PEND & Q & Q & Q & Q & Q & Q & Q & Q & Q & Q & Q \\"
    )
    lines.append(
        r"\textit{Reserved Target 2} & \textit{Blind Campaign} & PEND & Q & Q & Q & Q & Q & Q & Q & Q & Q & Q & Q \\"
    )

    lines.extend(
        [
            r"\bottomrule",
            r"\end{tabular}",
            r"\par\vspace{5pt}",
            (
                r"{\footnotesize\raggedright\textit{Notes:} Pure \textit{ab initio} forward prediction "
                r"(zero experimental grafting, zero SPFIT). Tiers: L1 $\omega$B97X-V/def2-TZVPP $B_e$; "
                r"L2 + GPU VPT2; L3 + Specialist Physics (EFG HFS / 1D-DVR / LAM projection); "
                r"L4/L5 revDSD-PBEP86-D4/jun-cc-pV(T+d)Z composite; L6/L7 DLPNO-CCSD(T1)/TightPNO/aug-cc-pVTZ. "
                r"$^{\dagger}$Flagged \texttt{AUDIT FAIL} by CoChem-ORACLE \texttt{GATE-TIER-REGRESSION} "
                r"(revDSD $B_e$ paired with mismatched B3LYP-D4 VPT2 $\Delta B_{\mathrm{vib}}$). "
                r"Q = queued tier; PEND = hold-out line list pending ($\mathrm{HCOOH\cdots NH_3}$ $B_0$ constants completed).\par}"
            ),
        ]
    )
    tex = "\n".join(lines) + "\n"
    assert_zero_provenance_clutter(tex, label="l1_l7_Table1_master_SCRIBE_tabular.tex")
    return tex


def build_table1(
    data_dir: str | Path,
    out_dir: str | Path,
    campaign_slug: str = "l1_l7_pure_abinitio",
) -> Path:
    """Build and atomically write `l1_l7_Table1_master_SCRIBE_tabular.tex`."""
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    ds_path = out_root / "l1_l7_datasource.json"
    if ds_path.exists():
        ds = json.loads(ds_path.read_text(encoding="utf-8"))
    else:
        ds, _ = extract_l1_l7_datasource(data_dir, out_root, campaign_slug)

    tex = generate_l1_l7_table1_tabular(ds)
    out_path = out_root / "l1_l7_Table1_master_SCRIBE_tabular.tex"
    tmp = out_path.with_suffix(".tex.tmp")
    tmp.write_text(tex, encoding="utf-8", newline="\n")
    os.replace(tmp, out_path)
    return out_path


__all__ = [
    "CHALLENGE_PLAIN",
    "CHALLENGE_SHORT",
    "COMPLEX_LATEX_NAMES",
    "L1L7_T1_COLUMNS",
    "build_table1",
    "generate_l1_l7_table1_tabular",
    "l1_l7_t1_to_dataframe",
]
