"""Unified 6-format publication table exporter (`.csv`, `.xlsx`, `.tex`, `_tabular.tex`, `.docx`, `.pdf`, R4).

Strict R4 & R13 separation guarantees:
- `.xlsx` contains strictly two worksheets: `table` and `caption` (ZERO ORACLE provenance tab/clutter)
- `.tex` is a standalone 9.5-10 pt booktabs document compiled to 1-page `.pdf` with 0 pt overfull
- `_tabular.tex` is a clean manuscript-ready `\\input{}` booktabs fragment
- `.docx` is a clean standards-compliant OOXML Word document (pure stdlib ZIP+XML, zero extra deps)
- `.csv` contains clean publication columns only (zero provenance columns)
- `PENDING` / `NaN` values are preserved honestly across all six formats
"""

from __future__ import annotations

import math
import os
import re
import zipfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font

from cochem_scribe.ledger.cochem_scribe_verifier import assert_zero_provenance_clutter
from cochem_scribe.tables.build_table_l1_l7_t1 import (
    generate_l1_l7_table1_tabular,
    l1_l7_t1_to_dataframe,
)
from cochem_scribe.tables.build_table_l1_l7_t3 import (
    generate_l1_l7_table3_tabular,
    l1_l7_t3_to_dataframe,
)
from cochem_scribe.tables.build_table_t1a import (
    T1A_HEADERS,
    generate_t1a_tabular,
    t1a_records_to_dataframe,
)
from cochem_scribe.tables.build_table_t2a import (
    T2A_HEADERS,
    generate_t2a_tabular,
    t2a_records_to_dataframe,
)
from cochem_scribe.tables.build_table_t3 import (
    T3_HEADERS,
    generate_t3_tabular,
    t3_records_to_dataframe,
)
from cochem_scribe.tables.compiler import (
    L1L7_TABLE_SPECS,
    TABLE_SPECS,
    CompileResult,
    build_standalone_wrapper_tex,
    compile_tabular_to_pdf,
)
from cochem_scribe.tables.extract import extract_l1_l7_datasource, extract_tables_datasource


@dataclass
class TableExportResult:
    table_id: str
    csv_path: Path
    xlsx_path: Path
    standalone_tex_path: Path
    tabular_tex_path: Path
    docx_path: Path
    pdf_path: Path | None
    compile_result: CompileResult | None

    def output_paths(self) -> dict[str, Path]:
        out: dict[str, Path] = {
            "csv": self.csv_path,
            "xlsx": self.xlsx_path,
            "tex": self.standalone_tex_path,
            "tabular_tex": self.tabular_tex_path,
            "docx": self.docx_path,
        }
        if self.pdf_path is not None and self.pdf_path.is_file():
            out["pdf"] = self.pdf_path
        return out


def infer_unit_and_format(col_name: str) -> tuple[str, str | None, int | None]:
    """Return `(unit_str, excel_num_format, tex_decimals)` inferred from column name suffix."""
    low = col_name.lower()
    if low.endswith("_kcal") or "kcal" in low:
        return "kcal/mol", "0.00", 2
    if low.endswith("_eh") or "residual_eh" in low:
        return "Eh", "0.000000", 6
    if low.endswith("_mhz") or "mhz" in low:
        return "MHz", "0.00", 2
    if low.endswith("_a") or low in ("r_a", "com_distance_a", "r_com_a"):
        return "\u00c5", "0.00", 2
    if low.endswith("_deg") or "deg" in low:
        return "\u00b0", "0.0", 1
    if low.endswith("_cm1") or "cm-1" in low or "cm1" in low:
        return "cm\u207b\u00b9", "0.0", 1
    if "rho_bcp" in low or "laplacian_bcp" in low or "_h_bcp" in low:
        return "a.u.", "0.0000", 4
    if "ellipticity" in low:
        return "", "0.000", 3
    if low.endswith("_ua2") or "delta0" in low or "pcc" in low:
        return "u\u00b7\u00c5\u00b2", "0.00", 2
    if low.endswith("_me") or "delta_q_npa" in low:
        return "me", "0.00", 2
    if "percent" in low or "pct" in low:
        return "%", "0.00", 2
    if "kappa" in low:
        return "", "0.0000", 4
    return "", None, None


def escape_latex(text: Any) -> str:
    """Escape text for ASCII-safe `pdflatex` compilation."""
    if text is None or (isinstance(text, float) and math.isnan(text)):
        return "---"
    s = str(text)
    replacements = [
        ("\u0394", r"$\Delta$"),
        ("\u03c9", r"$\omega$"),
        ("\u03ba", r"$\kappa$"),
        ("\u03bc", r"$\mu$"),
        ("\u03b8", r"$\theta$"),
        ("\u03bd", r"$\nu$"),
        ("\u03c1", r"$\rho$"),
        ("\u03c3", r"$\sigma$"),
        ("\u03b5", r"$\varepsilon$"),
        ("\u2207", r"$\nabla$"),
        ("\u00b1", r"$\pm$"),
        ("\u22ef", r"$\cdots$"),
        ("\u2192", r"$\to$"),
        ("\u00b7", r"$\cdot$"),
        ("\u2013", "--"),
        ("\u2014", "---"),
        ("\u2212", "-"),
        ("\u00c5", r"\AA{}"),
        ("\u00b0", r"$^\circ$"),
    ]
    for old, new in replacements:
        s = s.replace(old, new)
    parts = re.split(r"(\$[^$]*\$|\\AA\{\})", s)
    out_parts: list[str] = []
    for pt in parts:
        if pt.startswith("$") or pt == r"\AA{}":
            out_parts.append(pt)
            continue
        p_esc = (
            pt.replace("\\", "\x00BS\x00")
            .replace("&", r"\&")
            .replace("%", r"\%")
            .replace("#", r"\#")
            .replace("_", r"\_")
            .replace("{", r"\{")
            .replace("}", r"\}")
            .replace("~", r"\textasciitilde{}")
            .replace("^", r"\textasciicircum{}")
            .replace("\x00BS\x00", r"\textbackslash{}")
        )
        out_parts.append(p_esc)
    return "".join(out_parts)


def _format_cell_display(val: Any, dec: int | None) -> str:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return "---"
    s = str(val).strip()
    if s == "":
        return "---"
    if s.upper() in {"PENDING", "PEND", "Q", "--", "---"}:
        return s
    if dec is not None:
        try:
            return f"{float(val):.{dec}f}"
        except (TypeError, ValueError):
            return s
    return s


def _build_generic_booktabs_tabular(
    df: pd.DataFrame,
    disp_headers: list[str],
    tex_decimals: list[int | None],
    *,
    table_id: str,
    notes: str = "",
) -> str:
    align_spec = "@{}" + "".join("r" if dec is not None else "l" for dec in tex_decimals) + "@{}"
    header_row = " & ".join(rf"\textbf{{{escape_latex(h)}}}" for h in disp_headers) + r" \\"
    body_lines: list[str] = []
    for row in df.itertuples(index=False):
        cells = [
            escape_latex(_format_cell_display(val, dec))
            for val, dec in zip(row, tex_decimals)
        ]
        body_lines.append(" & ".join(cells) + r" \\")
    lines = [
        f"% CoChem-SCRIBE v1.0 Publication Table {table_id} -- booktabs \\input{{}} fragment",
        "% Clean 9.5-10 pt publication formatting; zero provenance clutter.",
        rf"\begin{{tabular}}{{{align_spec}}}",
        r"\toprule",
        header_row,
        r"\midrule",
        *body_lines,
        r"\bottomrule",
        r"\end{tabular}",
    ]
    if notes.strip():
        lines.extend(
            [
                r"\par\vspace{5pt}",
                rf"{{\footnotesize\raggedright\textit{{Notes:}} {escape_latex(notes)}\par}}",
            ]
        )
    return "\n".join(lines) + "\n"


def write_clean_xlsx(
    df: pd.DataFrame,
    xlsx_path: Path,
    *,
    table_id: str,
    title: str,
    caption: str,
    level_str: str,
    uncertainty_str: str,
    disp_headers: list[str],
    num_formats: list[str | None],
) -> Path:
    """Write a publication `.xlsx` with strictly `table` and `caption` tabs (zero ORACLE provenance)."""
    wb = openpyxl.Workbook()
    ws_tab = wb.active
    assert ws_tab is not None
    ws_tab.title = "table"
    ws_tab.append(disp_headers)
    for cell in ws_tab[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    ws_tab.freeze_panes = "A2"

    for r_idx, row in enumerate(df.itertuples(index=False), start=2):
        for c_idx, (val, fmt) in enumerate(zip(row, num_formats), start=1):
            if val is None or (isinstance(val, float) and math.isnan(val)):
                cell_val: Any = None
            elif isinstance(val, str) and val.strip() == "":
                cell_val = None
            elif isinstance(val, str) and val.strip().upper() in {"PENDING", "PEND", "Q", "--", "---"}:
                cell_val = val.strip()
            elif fmt is not None:
                try:
                    cell_val = float(val)
                except (TypeError, ValueError):
                    cell_val = str(val)
            else:
                cell_val = str(val)
            cell = ws_tab.cell(row=r_idx, column=c_idx, value=cell_val)
            if fmt is not None and isinstance(cell_val, float):
                cell.number_format = fmt

    ws_cap = wb.create_sheet("caption")
    ws_cap.append(["table_id", "title", "level", "uncertainty", "caption"])
    for cell in ws_cap[1]:
        cell.font = Font(bold=True)
    ws_cap.append([table_id, title, level_str, uncertainty_str, caption])

    assert wb.sheetnames == ["table", "caption"], f"Unexpected XLSX sheets: {wb.sheetnames}"
    xlsx_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(xlsx_path)
    return xlsx_path


def write_clean_docx(
    df: pd.DataFrame,
    docx_path: Path,
    *,
    table_id: str,
    caption: str,
    notes: str,
    disp_headers: list[str],
    tex_decimals: list[int | None],
) -> Path:
    """Write a standards-compliant OOXML `.docx` table document using pure stdlib ZIP + XML."""
    w_ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

    def _p(text: str, *, bold_prefix: str = "", italic_prefix: str = "") -> str:
        runs: list[str] = []
        if bold_prefix:
            runs.append(f'<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">{xml_escape(bold_prefix)}</w:t></w:r>')
        if italic_prefix:
            runs.append(f'<w:r><w:rPr><w:i/></w:rPr><w:t xml:space="preserve">{xml_escape(italic_prefix)}</w:t></w:r>')
        if text:
            runs.append(f'<w:r><w:t xml:space="preserve">{xml_escape(text)}</w:t></w:r>')
        return f"<w:p>{''.join(runs)}</w:p>"

    def _tc(text: str, *, bold: bool = False) -> str:
        rpr = "<w:rPr><w:b/></w:rPr>" if bold else ""
        return (
            f"<w:tc><w:p><w:r>{rpr}"
            f'<w:t xml:space="preserve">{xml_escape(text)}</w:t>'
            f"</w:r></w:p></w:tc>"
        )

    rows_xml: list[str] = [
        "<w:tr>" + "".join(_tc(h, bold=True) for h in disp_headers) + "</w:tr>"
    ]
    for row in df.itertuples(index=False):
        cells = [_format_cell_display(val, dec) for val, dec in zip(row, tex_decimals)]
        rows_xml.append("<w:tr>" + "".join(_tc(c) for c in cells) + "</w:tr>")

    tbl_borders = (
        "<w:tblPr>"
        '<w:tblW w:w="0" w:type="auto"/>'
        "<w:tblBorders>"
        '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        "</w:tblBorders>"
        "</w:tblPr>"
    )
    tbl_xml = f"<w:tbl>{tbl_borders}{''.join(rows_xml)}</w:tbl>"

    body_items = [
        _p(caption, bold_prefix=f"Table {table_id}. "),
        tbl_xml,
    ]
    if notes.strip():
        body_items.append(_p(notes, italic_prefix="Notes: "))

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<w:document xmlns:w="{w_ns}">'
        f"<w:body>{''.join(body_items)}"
        '<w:sectPr><w:pgSz w:w="15840" w:h="12240" w:orient="landscape"/>'
        '<w:pgMar w:top="720" w:right="720" w:bottom="720" w:left="720"/></w:sectPr>'
        "</w:body></w:document>\n"
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>\n"
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>\n"
    )

    assert_zero_provenance_clutter(document_xml, label=docx_path.name)
    docx_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = docx_path.with_suffix(".docx.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml.encode("utf-8"))
        zf.writestr("_rels/.rels", rels_xml.encode("utf-8"))
        zf.writestr("word/document.xml", document_xml.encode("utf-8"))
    os.replace(tmp, docx_path)
    return docx_path


def export_table_six_formats(
    df: pd.DataFrame,
    out_stem: str | Path,
    *,
    table_id: str,
    title: str,
    caption: str,
    level_str: str = "",
    uncertainty_str: str = "",
    notes: str = "",
    header_map: Mapping[str, str] | None = None,
    tabular_tex_override: str | None = None,
    latex_title: str | None = None,
    fontsize: str = "9.5pt",
    baselineskip: str = "11.5pt",
    tabcolsep: str = "4.2pt",
    arraystretch: str = "1.30",
    compile_pdf: bool = True,
    pdflatex_bin: str | Path | None = None,
) -> TableExportResult:
    """Export one publication table to all 6 synchronized formats (zero ORACLE provenance clutter)."""
    # Strip any provenance column defensively before writing publication outputs
    clean_cols = [c for c in df.columns if c.lower() != "provenance"]
    clean_df = df[clean_cols].copy()

    stem = Path(out_stem)
    stem.parent.mkdir(parents=True, exist_ok=True)

    csv_path = stem.with_suffix(".csv")
    xlsx_path = stem.with_suffix(".xlsx")
    standalone_tex_path = stem.with_suffix(".tex")
    tabular_tex_path = stem.with_name(f"{stem.name}_tabular.tex")
    docx_path = stem.with_suffix(".docx")
    pdf_path = stem.with_suffix(".pdf")

    disp_headers: list[str] = []
    num_formats: list[str | None] = []
    tex_decimals: list[int | None] = []
    for col in clean_df.columns:
        unit, xl_fmt, dec = infer_unit_and_format(col)
        num_formats.append(xl_fmt)
        tex_decimals.append(dec)
        if header_map and col in header_map:
            disp_headers.append(header_map[col])
        else:
            lbl = col
            if unit and f"({unit})" not in lbl:
                lbl = f"{lbl} ({unit})"
            disp_headers.append(lbl)

    # 1. Clean CSV (pure LF)
    csv_text = clean_df.to_csv(index=False, lineterminator="\n")
    assert_zero_provenance_clutter(csv_text, label=csv_path.name)
    tmp_csv = csv_path.with_suffix(".csv.tmp")
    tmp_csv.write_text(csv_text, encoding="utf-8", newline="\n")
    os.replace(tmp_csv, csv_path)

    # 2. Clean XLSX (strictly 'table' + 'caption' tabs)
    assert_zero_provenance_clutter(caption + " " + title, label=xlsx_path.name)
    write_clean_xlsx(
        clean_df,
        xlsx_path,
        table_id=table_id,
        title=title,
        caption=caption,
        level_str=level_str,
        uncertainty_str=uncertainty_str,
        disp_headers=disp_headers,
        num_formats=num_formats,
    )

    # 3. Manuscript-ready `_tabular.tex`
    tabular_src = (
        tabular_tex_override
        if tabular_tex_override is not None
        else _build_generic_booktabs_tabular(clean_df, disp_headers, tex_decimals, table_id=table_id, notes=notes)
    )
    assert_zero_provenance_clutter(tabular_src, label=tabular_tex_path.name)
    tmp_tab = tabular_tex_path.with_suffix(".tex.tmp")
    tmp_tab.write_text(tabular_src, encoding="utf-8", newline="\n")
    os.replace(tmp_tab, tabular_tex_path)

    # 4. Standalone 9.5-10 pt booktabs `.tex` + 6. Compiled `.pdf`
    resolved_latex_title = latex_title or escape_latex(f"Table {table_id}. {title}")
    compile_res: CompileResult | None = None
    if compile_pdf:
        compile_res = compile_tabular_to_pdf(
            table_id=table_id,
            tabular_path=tabular_tex_path,
            standalone_tex_path=standalone_tex_path,
            pdf_target=pdf_path,
            title=resolved_latex_title,
            fontsize=fontsize,
            baselineskip=baselineskip,
            tabcolsep=tabcolsep,
            arraystretch=arraystretch,
            pdflatex_bin=pdflatex_bin,
        )
        if not compile_res.passed:
            raise RuntimeError(
                f"LaTeX compilation failed for {table_id}: "
                f"errors={compile_res.latex_errors}, overfull={compile_res.overfull_hboxes}, "
                f"pages={compile_res.page_count}"
            )
    else:
        wrapper_src = build_standalone_wrapper_tex(
            title=resolved_latex_title,
            tabular_filename=tabular_tex_path.name,
            fontsize=fontsize,
            baselineskip=baselineskip,
            tabcolsep=tabcolsep,
            arraystretch=arraystretch,
        )
        tmp_tex = standalone_tex_path.with_suffix(".tex.tmp")
        tmp_tex.write_text(wrapper_src, encoding="utf-8", newline="\n")
        os.replace(tmp_tex, standalone_tex_path)

    # 5. Clean DOCX
    write_clean_docx(
        clean_df,
        docx_path,
        table_id=table_id,
        caption=caption,
        notes=notes or f"Level: {level_str}. Uncertainty: {uncertainty_str}.".strip(),
        disp_headers=disp_headers,
        tex_decimals=tex_decimals,
    )

    return TableExportResult(
        table_id=table_id,
        csv_path=csv_path,
        xlsx_path=xlsx_path,
        standalone_tex_path=standalone_tex_path,
        tabular_tex_path=tabular_tex_path,
        docx_path=docx_path,
        pdf_path=pdf_path if compile_pdf else None,
        compile_result=compile_res,
    )


def export_vdw_tables(
    data_dir: str | Path,
    out_dir: str | Path,
    campaign_slug: str,
    *,
    table_ids: Sequence[str] = ("T1A", "T2A", "T3"),
    compile_pdf: bool = True,
    pdflatex_bin: str | Path | None = None,
) -> list[TableExportResult]:
    """Verify canonical vdW CSVs and export T1A/T2A/T3 across all 6 synchronized publication formats."""
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    ds = extract_tables_datasource(data_dir, out_root, campaign_slug)

    configs: dict[str, dict[str, Any]] = {
        "T1A": {
            "df_fn": t1a_records_to_dataframe,
            "tex_fn": generate_t1a_tabular,
            "headers": T1A_HEADERS,
            "title": f"Relative Energetics of {campaign_slug} Isomers Across FF, SQM, MLFF, DFT, and WFT Levels",
            "caption": (
                f"Relative electronic (dE_e) and ZPE-corrected (dE_0) conformational energies (kcal/mol) "
                f"of {campaign_slug} isomers across force-field, semiempirical, MLFF, DFT, and DLPNO-CCSD(T1) levels."
            ),
            "level_str": "MMFF94s; GFN-FF; GFN2-xTB; ANI-2x; AIMNet2; MACE-OFF; r2SCAN-3c; wB97X-V; revDSD-PBEP86-D4; DLPNO-CCSD(T1)",
            "uncertainty_str": "+/-0.2-0.5 kcal/mol [E]",
        },
        "T2A": {
            "df_fn": t2a_records_to_dataframe,
            "tex_fn": generate_t2a_tabular,
            "headers": T2A_HEADERS,
            "title": f"Equilibrium and Ground-State Rotational Constants and Signed B_e Errors ({campaign_slug})",
            "caption": (
                f"Equilibrium (A_e, B_e, C_e) and VPT2 ground-state (A_0, B_0, C_0) rotational constants (MHz), "
                f"Ray asymmetry kappa, inertial defect Delta_0, planar moment P_cc, and signed B_e percentage errors for {campaign_slug}."
            ),
            "level_str": "revDSD-PBEP86-D4/jun-cc-pV(T+d)Z",
            "uncertainty_str": "+/-0.5-2 % [E]",
        },
        "T3": {
            "df_fn": t3_records_to_dataframe,
            "tex_fn": generate_t3_tabular,
            "headers": T3_HEADERS,
            "title": f"NBO 7, QTAIM Bond Critical Point, and DLPNO-CCSD(T) LED Analysis ({campaign_slug})",
            "caption": (
                f"Natural Bond Orbital (NBO 7) donor-acceptor E(2) stabilization energies, NPA charge transfer, "
                f"QTAIM BCP descriptors, and DLPNO-CCSD(T) Local Energy Decomposition components for {campaign_slug}."
            ),
            "level_str": "revDSD-PBEP86-D4/jun-cc-pV(T+d)Z; NBO 7; Multiwfn QTAIM; DLPNO-CCSD(T) LED",
            "uncertainty_str": "Qualitative interpretation framework",
        },
    }

    results: list[TableExportResult] = []
    for tid in table_ids:
        cfg = configs[tid]
        spec = TABLE_SPECS[tid]
        records = ds["tables"][tid]
        df = cfg["df_fn"](records)
        tab_tex = cfg["tex_fn"](records, campaign_slug)
        latex_title = spec["title"]
        if campaign_slug != "hcooh-hsh":
            safe_slug = campaign_slug.replace("_", r"\_")
            latex_title = latex_title.replace(r"$\mathrm{HCOOH\cdots H_2S}$", safe_slug)

        # Write canonical SCRIBE stem plus standard 6-format suite
        out_stem = out_root / f"{campaign_slug}_{tid}_SCRIBE_pub"
        res = export_table_six_formats(
            df,
            out_stem,
            table_id=tid,
            title=cfg["title"],
            caption=cfg["caption"],
            level_str=cfg["level_str"],
            uncertainty_str=cfg["uncertainty_str"],
            header_map=cfg["headers"],
            tabular_tex_override=tab_tex,
            latex_title=latex_title,
            fontsize=spec["fontsize"],
            baselineskip=spec["baselineskip"],
            tabcolsep=spec["tabcolsep"],
            arraystretch=spec["arraystretch"],
            compile_pdf=compile_pdf,
            pdflatex_bin=pdflatex_bin,
        )
        # Also materialize `{campaign_slug}_{tid}_SCRIBE_tabular.tex` alias for 100% compatibility
        canonical_tab = out_root / f"{campaign_slug}_{tid}_SCRIBE_tabular.tex"
        if canonical_tab.resolve() != res.tabular_tex_path.resolve():
            tmp_c = canonical_tab.with_suffix(".tex.tmp")
            tmp_c.write_text(tab_tex, encoding="utf-8", newline="\n")
            os.replace(tmp_c, canonical_tab)
        results.append(res)
    return results


def export_l1_l7_tables(
    data_dir: str | Path,
    out_dir: str | Path,
    campaign_slug: str = "l1_l7_pure_abinitio",
    *,
    table_ids: Sequence[str] = ("Table1_master", "Table3_challenge2"),
    compile_pdf: bool = True,
    pdflatex_bin: str | Path | None = None,
) -> list[TableExportResult]:
    """Verify L1-L7 benchmark datasource and export Table 1 & Table 3 across all 6 publication formats."""
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    ds, _ = extract_l1_l7_datasource(data_dir, out_root, campaign_slug)

    configs: dict[str, dict[str, Any]] = {
        "Table1_master": {
            "df_fn": l1_l7_t1_to_dataframe,
            "tex_fn": generate_l1_l7_table1_tabular,
            "title": "Master L1-L7 Pure Ab Initio Hold-Out Rotational Spectroscopy Benchmark",
            "caption": (
                "Pure ab initio hold-out transition RMSD (MHz) and signed rotational-constant error "
                "(dB_0/B_0 %) across tiers L1-L7, preserving PENDING/Q slots and flagging composite-tier regressions."
            ),
            "level_str": "L1-L7 hierarchy (wB97X-V, GPU VPT2, Specialist Physics, revDSD, DLPNO-CCSD(T1))",
            "uncertainty_str": "Product Class A/B/C hold-out RMSD",
        },
        "Table3_challenge2": {
            "df_fn": l1_l7_t3_to_dataframe,
            "tex_fn": generate_l1_l7_table3_tabular,
            "title": "Challenge 2 (HCOOH-C4H6O, N=84 Lines): Band-Resolved Hold-Out RMSD and L3 1D-DVR/LAM Rescue",
            "caption": (
                "Band- and branch-resolved hold-out transition RMSD and MAE (MHz) for HCOOH-C4H6O "
                "comparing L1 rigid equilibrium, L2 single-well VPT2, and L3 1D-DVR/LAM specialist physics."
            ),
            "level_str": "L1 wB97X-V; L2 +GPU VPT2; L3 +1D-DVR/Coriolis/LAM",
            "uncertainty_str": "Hold-out against 84 experimental lines",
        },
    }

    results: list[TableExportResult] = []
    for tid in table_ids:
        cfg = configs[tid]
        spec = L1L7_TABLE_SPECS[tid]
        stem = spec["stem"]
        df = cfg["df_fn"](ds)
        tab_tex = cfg["tex_fn"](ds)
        out_stem = out_root / f"{stem}_SCRIBE_pub"
        res = export_table_six_formats(
            df,
            out_stem,
            table_id=tid,
            title=cfg["title"],
            caption=cfg["caption"],
            level_str=cfg["level_str"],
            uncertainty_str=cfg["uncertainty_str"],
            tabular_tex_override=tab_tex,
            latex_title=spec["title"],
            fontsize=spec["fontsize"],
            baselineskip=spec["baselineskip"],
            tabcolsep=spec["tabcolsep"],
            arraystretch=spec["arraystretch"],
            compile_pdf=compile_pdf,
            pdflatex_bin=pdflatex_bin,
        )
        canonical_tab = out_root / f"{stem}_SCRIBE_tabular.tex"
        if canonical_tab.resolve() != res.tabular_tex_path.resolve():
            tmp_c = canonical_tab.with_suffix(".tex.tmp")
            tmp_c.write_text(tab_tex, encoding="utf-8", newline="\n")
            os.replace(tmp_c, canonical_tab)
        results.append(res)
    return results


__all__ = [
    "TableExportResult",
    "escape_latex",
    "export_l1_l7_tables",
    "export_table_six_formats",
    "export_vdw_tables",
    "infer_unit_and_format",
    "write_clean_docx",
    "write_clean_xlsx",
]
