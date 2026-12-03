"""Build clean booktabs LaTeX `_tabular.tex` fragment and DataFrame for L1-L7 Table 3 (Challenge 2: HCOOH-C4H6O)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pandas as pd

from cochem_scribe.ledger.cochem_scribe_verifier import assert_zero_provenance_clutter
from cochem_scribe.tables.extract import extract_l1_l7_datasource

L1L7_T3_COLUMNS: tuple[str, ...] = (
    "Subset_or_Branch",
    "N",
    "L1_RMSD_MHz",
    "L1_MAE_MHz",
    "L2_RMSD_MHz",
    "L2_MAE_MHz",
    "L3_RMSD_MHz",
    "L3_MAE_MHz",
    "L4_L5",
    "L6",
    "L7",
)


def l1_l7_t3_to_dataframe(ds: dict[str, Any]) -> pd.DataFrame:
    """Return a clean publication DataFrame for L1-L7 Table 3 (zero ORACLE provenance clutter)."""
    cbu = next(c for c in ds["complexes"] if c["complex_id"] == "hcooh_cbu")
    l1, l2, l3 = cbu["levels"]["L1"], cbu["levels"]["L2"], cbu["levels"]["L3"]
    bands = ds["challenge2_hcooh_cbu_bands"]

    def _sub(lv: dict[str, Any], key: str, metric: str) -> Any:
        val = lv.get("by_sub_type", {}).get(key, {}).get(metric)
        return round(float(val), 1) if val is not None else "--"

    def _br(lv: dict[str, Any], key: str, metric: str) -> Any:
        val = lv.get("by_branch", {}).get(key, {}).get(metric)
        return round(float(val), 1) if val is not None else "--"

    rows = [
        {
            "Subset_or_Branch": "All Hold-Out Lines",
            "N": 84,
            "L1_RMSD_MHz": round(float(l1["rmsd_MHz"]), 1),
            "L1_MAE_MHz": round(float(l1["mae_MHz"]), 1),
            "L2_RMSD_MHz": round(float(l2["rmsd_MHz"]), 1),
            "L2_MAE_MHz": round(float(l2["mae_MHz"]), 1),
            "L3_RMSD_MHz": round(float(l3["rmsd_MHz"]), 1),
            "L3_MAE_MHz": round(float(l3["mae_MHz"]), 1),
            "L4_L5": "Q",
            "L6": "Q",
            "L7": "Q",
        },
        {
            "Subset_or_Branch": "Intrastate (0+->0+, 0-->0- combined)",
            "N": 78,
            "L1_RMSD_MHz": round(float(bands["L1"]["intrastate_rmsd_MHz"]), 1),
            "L1_MAE_MHz": "--",
            "L2_RMSD_MHz": round(float(bands["L2"]["intrastate_rmsd_MHz"]), 1),
            "L2_MAE_MHz": "--",
            "L3_RMSD_MHz": round(float(bands["L3"]["intrastate_rmsd_MHz"]), 1),
            "L3_MAE_MHz": "--",
            "L4_L5": "Q",
            "L6": "Q",
            "L7": "Q",
        },
        {
            "Subset_or_Branch": "Intrastate 0+->0+",
            "N": 39,
            "L1_RMSD_MHz": _sub(l1, "intrastate (0+->0+)", "rmsd_MHz"),
            "L1_MAE_MHz": _sub(l1, "intrastate (0+->0+)", "mae_MHz"),
            "L2_RMSD_MHz": _sub(l2, "intrastate (0+->0+)", "rmsd_MHz"),
            "L2_MAE_MHz": _sub(l2, "intrastate (0+->0+)", "mae_MHz"),
            "L3_RMSD_MHz": _sub(l3, "intrastate (0+->0+)", "rmsd_MHz"),
            "L3_MAE_MHz": _sub(l3, "intrastate (0+->0+)", "mae_MHz"),
            "L4_L5": "Q",
            "L6": "Q",
            "L7": "Q",
        },
        {
            "Subset_or_Branch": "Intrastate 0-->0-",
            "N": 39,
            "L1_RMSD_MHz": _sub(l1, "intrastate (0-->0-)", "rmsd_MHz"),
            "L1_MAE_MHz": _sub(l1, "intrastate (0-->0-)", "mae_MHz"),
            "L2_RMSD_MHz": _sub(l2, "intrastate (0-->0-)", "rmsd_MHz"),
            "L2_MAE_MHz": _sub(l2, "intrastate (0-->0-)", "mae_MHz"),
            "L3_RMSD_MHz": _sub(l3, "intrastate (0-->0-)", "rmsd_MHz"),
            "L3_MAE_MHz": _sub(l3, "intrastate (0-->0-)", "mae_MHz"),
            "L4_L5": "Q",
            "L6": "Q",
            "L7": "Q",
        },
        {
            "Subset_or_Branch": "Interstate (0+<->0-, c-type R)",
            "N": 6,
            "L1_RMSD_MHz": _sub(l1, "interstate (0+<->0-)", "rmsd_MHz"),
            "L1_MAE_MHz": _sub(l1, "interstate (0+<->0-)", "mae_MHz"),
            "L2_RMSD_MHz": _sub(l2, "interstate (0+<->0-)", "rmsd_MHz"),
            "L2_MAE_MHz": _sub(l2, "interstate (0+<->0-)", "mae_MHz"),
            "L3_RMSD_MHz": _sub(l3, "interstate (0+<->0-)", "rmsd_MHz"),
            "L3_MAE_MHz": _sub(l3, "interstate (0+<->0-)", "mae_MHz"),
            "L4_L5": "Q",
            "L6": "Q",
            "L7": "Q",
        },
        {
            "Subset_or_Branch": "a-type R branch",
            "N": 62,
            "L1_RMSD_MHz": _br(l1, "a-type R", "rmsd_MHz"),
            "L1_MAE_MHz": _br(l1, "a-type R", "mae_MHz"),
            "L2_RMSD_MHz": _br(l2, "a-type R", "rmsd_MHz"),
            "L2_MAE_MHz": _br(l2, "a-type R", "mae_MHz"),
            "L3_RMSD_MHz": _br(l3, "a-type R", "rmsd_MHz"),
            "L3_MAE_MHz": _br(l3, "a-type R", "mae_MHz"),
            "L4_L5": "Q",
            "L6": "Q",
            "L7": "Q",
        },
        {
            "Subset_or_Branch": "b-type R branch",
            "N": 16,
            "L1_RMSD_MHz": _br(l1, "b-type R", "rmsd_MHz"),
            "L1_MAE_MHz": _br(l1, "b-type R", "mae_MHz"),
            "L2_RMSD_MHz": _br(l2, "b-type R", "rmsd_MHz"),
            "L2_MAE_MHz": _br(l2, "b-type R", "mae_MHz"),
            "L3_RMSD_MHz": _br(l3, "b-type R", "rmsd_MHz"),
            "L3_MAE_MHz": _br(l3, "b-type R", "mae_MHz"),
            "L4_L5": "Q",
            "L6": "Q",
            "L7": "Q",
        },
        {
            "Subset_or_Branch": "Reserved Challenge 2 Target",
            "N": "PENDING",
            "L1_RMSD_MHz": "Q",
            "L1_MAE_MHz": "Q",
            "L2_RMSD_MHz": "Q",
            "L2_MAE_MHz": "Q",
            "L3_RMSD_MHz": "Q",
            "L3_MAE_MHz": "Q",
            "L4_L5": "Q",
            "L6": "Q",
            "L7": "Q",
        },
    ]
    return pd.DataFrame(rows, columns=list(L1L7_T3_COLUMNS))


def generate_l1_l7_table3_tabular(ds: dict[str, Any]) -> str:
    """Generate clean 9.5 pt booktabs `_tabular.tex` fragment for L1-L7 Table 3."""
    cbu = next(c for c in ds["complexes"] if c["complex_id"] == "hcooh_cbu")
    l1 = cbu["levels"]["L1"]
    l2 = cbu["levels"]["L2"]
    l3 = cbu["levels"]["L3"]
    exp = cbu["experimental_reference"]
    bands = ds["challenge2_hcooh_cbu_bands"]

    def _sub(lv: dict[str, Any], key: str, metric: str) -> str:
        val = lv.get("by_sub_type", {}).get(key, {}).get(metric)
        return f"{val:.1f}" if val is not None else "--"

    def _br(lv: dict[str, Any], key: str, metric: str) -> str:
        val = lv.get("by_branch", {}).get(key, {}).get(metric)
        return f"{val:.1f}" if val is not None else "--"

    lines: list[str] = [
        "% CoChem-SCRIBE v1.0 Publication Table 3 (Challenge 2: HCOOH-C4H6O) -- booktabs \\input{} fragment",
        "% Clean 9.5 pt publication formatting; zero provenance clutter.",
        r"\begin{tabular}{@{}lrccccccccc@{}}",
        r"\toprule",
        (
            r" & & \multicolumn{2}{c}{\textbf{L1 ($\omega$B97X-V $B_e$)}} & "
            r"\multicolumn{2}{c}{\textbf{L2 (+GPU VPT2)}} & "
            r"\multicolumn{2}{c}{\textbf{L3 (+1D-DVR/LAM)}} & "
            r"\multicolumn{3}{c}{\textbf{Queued Tiers}} \\"
        ),
        r"\cmidrule(lr){3-4}\cmidrule(lr){5-6}\cmidrule(lr){7-8}\cmidrule(lr){9-11}",
        (
            r"\textbf{Transition Subset / Branch} & \textbf{$N$} & "
            r"\textbf{RMSD} & \textbf{MAE} & "
            r"\textbf{RMSD} & \textbf{MAE} & "
            r"\textbf{RMSD} & \textbf{MAE} & "
            r"\textbf{L4--L5} & \textbf{L6} & \textbf{L7} \\"
        ),
        r"\midrule",
        (
            f"\\textbf{{All Hold-Out Lines}} & 84 & {l1['rmsd_MHz']:.1f} & {l1['mae_MHz']:.1f} & "
            f"\\textcolor{{red!75!black}}{{\\textbf{{{l2['rmsd_MHz']:.1f}}}}} & {l2['mae_MHz']:.1f} & "
            f"\\textbf{{{l3['rmsd_MHz']:.1f}}} & \\textbf{{{l3['mae_MHz']:.1f}}} & Q & Q & Q \\\\"
        ),
        (
            f"Intrastate ($0^+\\!\\to\\!0^+$, $0^-\\!\\to\\!0^-$ combined) & 78 & "
            f"{bands['L1']['intrastate_rmsd_MHz']:.1f} & -- & "
            f"{bands['L2']['intrastate_rmsd_MHz']:.1f} & -- & "
            f"\\textbf{{{bands['L3']['intrastate_rmsd_MHz']:.1f}}} & -- & Q & Q & Q \\\\"
        ),
        (
            f"\\quad Intrastate $0^+\\!\\to\\!0^+$ & 39 & "
            f"{_sub(l1, 'intrastate (0+->0+)', 'rmsd_MHz')} & {_sub(l1, 'intrastate (0+->0+)', 'mae_MHz')} & "
            f"{_sub(l2, 'intrastate (0+->0+)', 'rmsd_MHz')} & {_sub(l2, 'intrastate (0+->0+)', 'mae_MHz')} & "
            f"{_sub(l3, 'intrastate (0+->0+)', 'rmsd_MHz')} & {_sub(l3, 'intrastate (0+->0+)', 'mae_MHz')} & Q & Q & Q \\\\"
        ),
        (
            f"\\quad Intrastate $0^-\\!\\to\\!0^-$ & 39 & "
            f"{_sub(l1, 'intrastate (0-->0-)', 'rmsd_MHz')} & {_sub(l1, 'intrastate (0-->0-)', 'mae_MHz')} & "
            f"{_sub(l2, 'intrastate (0-->0-)', 'rmsd_MHz')} & {_sub(l2, 'intrastate (0-->0-)', 'mae_MHz')} & "
            f"{_sub(l3, 'intrastate (0-->0-)', 'rmsd_MHz')} & {_sub(l3, 'intrastate (0-->0-)', 'mae_MHz')} & Q & Q & Q \\\\"
        ),
        (
            f"Interstate ($0^+\\!\\leftrightarrow\\!0^-$, $c$-type $R$) & 6 & "
            f"{_sub(l1, 'interstate (0+<->0-)', 'rmsd_MHz')} & {_sub(l1, 'interstate (0+<->0-)', 'mae_MHz')} & "
            f"{_sub(l2, 'interstate (0+<->0-)', 'rmsd_MHz')} & {_sub(l2, 'interstate (0+<->0-)', 'mae_MHz')} & "
            f"\\textbf{{{_sub(l3, 'interstate (0+<->0-)', 'rmsd_MHz')}}} & {_sub(l3, 'interstate (0+<->0-)', 'mae_MHz')} & Q & Q & Q \\\\"
        ),
        r"\midrule",
        (
            f"$a$-type $R$ branch & 62 & "
            f"{_br(l1, 'a-type R', 'rmsd_MHz')} & {_br(l1, 'a-type R', 'mae_MHz')} & "
            f"{_br(l2, 'a-type R', 'rmsd_MHz')} & {_br(l2, 'a-type R', 'mae_MHz')} & "
            f"{_br(l3, 'a-type R', 'rmsd_MHz')} & {_br(l3, 'a-type R', 'mae_MHz')} & Q & Q & Q \\\\"
        ),
        (
            f"$b$-type $R$ branch & 16 & "
            f"{_br(l1, 'b-type R', 'rmsd_MHz')} & {_br(l1, 'b-type R', 'mae_MHz')} & "
            f"{_br(l2, 'b-type R', 'rmsd_MHz')} & {_br(l2, 'b-type R', 'mae_MHz')} & "
            f"{_br(l3, 'b-type R', 'rmsd_MHz')} & {_br(l3, 'b-type R', 'mae_MHz')} & Q & Q & Q \\\\"
        ),
        r"\textit{Reserved Challenge 2 Target} & PEND & Q & Q & Q & Q & Q & Q & Q & Q & Q \\",
        r"\midrule",
        (
            r"\multicolumn{11}{@{}l}{\textbf{Constants (MHz)} --- Exp.\ ($0^+/0^-$ avg): "
            f"$A_0={((exp['A0_plus_MHz'] + exp['A0_minus_MHz'])/2):.2f}$, "
            f"$B_0={((exp['B0_plus_MHz'] + exp['B0_minus_MHz'])/2):.2f}$, "
            f"$C_0={((exp['C0_plus_MHz'] + exp['C0_minus_MHz'])/2):.2f}$, "
            f"$\\Delta E_{{01}}={exp['dE01_MHz']:.2f}$, "
            f"$F_{{bc}}={exp['F_bc_MHz']:.3f}$, "
            f"$F_{{ac}}={exp['F_ac_MHz']:.3f}$"
            r"} \\"
        ),
        (
            f"\\quad Predicted $A_0 / B_0 / C_0$ & -- & "
            f"\\multicolumn{{2}}{{c}}{{{l1['A_pred_MHz']:.1f} / {l1['B_pred_MHz']:.1f} / {l1['C_pred_MHz']:.1f}}} & "
            f"\\multicolumn{{2}}{{c}}{{\\textcolor{{red!75!black}}{{{l2['A_pred_MHz']:.1f} / {l2['B_pred_MHz']:.1f} / {l2['C_pred_MHz']:.1f}}}}} & "
            f"\\multicolumn{{2}}{{c}}{{\\textbf{{{l3['A_pred_MHz']:.1f} / {l3['B_pred_MHz']:.1f} / {l3['C_pred_MHz']:.1f}}}}} & Q & Q & Q \\\\"
        ),
        (
            f"\\quad Signed $\\Delta A / \\Delta B / \\Delta C$ (\\%) & -- & "
            f"\\multicolumn{{2}}{{c}}{{{l1['dA_pct']:+.2f} / {l1['dB_pct']:+.2f} / {l1['dC_pct']:+.2f}}} & "
            f"\\multicolumn{{2}}{{c}}{{\\textcolor{{red!75!black}}{{{l2['dA_pct']:+.2f} / {l2['dB_pct']:+.2f} / {l2['dC_pct']:+.2f}}}}} & "
            f"\\multicolumn{{2}}{{c}}{{\\textbf{{{l3['dA_pct']:+.2f} / {l3['dB_pct']:+.2f} / {l3['dC_pct']:+.2f}}}}} & Q & Q & Q \\\\"
        ),
        (
            f"\\quad Tunneling / Coriolis ($\\Delta E_{{01}}, F_{{bc}}, F_{{ac}}$) & -- & "
            r"\multicolumn{2}{c}{-- (rigid)} & "
            r"\multicolumn{2}{c}{-- (VPT2)} & "
            f"\\multicolumn{{2}}{{c}}{{{l3['dE01_pred_MHz']:.1f}, {l3['F_bc_pred_MHz']:.3f}, {l3['F_ac_pred_MHz']:.2f}}} & Q & Q & Q \\\\"
        ),
        r"\bottomrule",
        r"\end{tabular}",
        r"\par\vspace{5pt}",
        (
            r"{\footnotesize\raggedright\textit{Notes:} All transition RMSD and MAE values in MHz against "
            r"experimental hold-out line list (Li \textit{et al.}, \textit{J.\ Chem.\ Phys.}\ 2018, 148, 014304; $N=84$ lines). "
            r"L2 single-well GPU VPT2 exhibits severe anharmonic blow-up ($1266.4\,\mathrm{MHz}$ overall; $\Delta C_0/C_0 = -14.37\%$); "
            r"L3 1D-DVR tunneling + Coriolis coupling + Inner+Outer LAM projection rescues accuracy ($277.5\,\mathrm{MHz}$, $4.56\times$ reduction vs.\ L2). "
            r"Q = queued tier; PEND = reserved Challenge 2 target slot.\par}"
        ),
    ]
    tex = "\n".join(lines) + "\n"
    assert_zero_provenance_clutter(tex, label="l1_l7_Table3_challenge2_SCRIBE_tabular.tex")
    return tex


def build_table3(
    data_dir: str | Path,
    out_dir: str | Path,
    campaign_slug: str = "l1_l7_pure_abinitio",
) -> Path:
    """Build and atomically write `l1_l7_Table3_challenge2_SCRIBE_tabular.tex`."""
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    ds_path = out_root / "l1_l7_datasource.json"
    if ds_path.exists():
        ds = json.loads(ds_path.read_text(encoding="utf-8"))
    else:
        ds, _ = extract_l1_l7_datasource(data_dir, out_root, campaign_slug)

    tex = generate_l1_l7_table3_tabular(ds)
    out_path = out_root / "l1_l7_Table3_challenge2_SCRIBE_tabular.tex"
    tmp = out_path.with_suffix(".tex.tmp")
    tmp.write_text(tex, encoding="utf-8", newline="\n")
    os.replace(tmp, out_path)
    return out_path


__all__ = [
    "L1L7_T3_COLUMNS",
    "build_table3",
    "generate_l1_l7_table3_tabular",
    "l1_l7_t3_to_dataframe",
]
