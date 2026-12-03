"""Standalone 9.5-10 pt booktabs LaTeX table compiler (`pdflatex`, 0 pt horizontal overfull gate, R4)."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

TABLE_SPECS: dict[str, dict[str, str]] = {
    "T1A": {
        "title": r"Table T1A. Relative Energetics ($\mathrm{kcal\,mol^{-1}}$) of $\mathrm{HCOOH\cdots H_2S}$ Isomers Across FF, SQM, MLFF, DFT, and WFT Levels",
        "tabcolsep": "4.2pt",
        "fontsize": "9.5pt",
        "baselineskip": "11.5pt",
        "arraystretch": "1.30",
    },
    "T2A": {
        "title": r"Table T2A. Equilibrium and Ground-State Rotational Constants (MHz), Asymmetry/Planarity Metrics, and Signed $B_e$ Benchmark Errors",
        "tabcolsep": "4.8pt",
        "fontsize": "9.5pt",
        "baselineskip": "11.5pt",
        "arraystretch": "1.30",
    },
    "T3": {
        "title": r"Table T3. Natural Bond Orbital (NBO 7), QTAIM Bond Critical Point, and DLPNO-CCSD(T) Local Energy Decomposition (LED) Analysis",
        "tabcolsep": "4.4pt",
        "fontsize": "9.5pt",
        "baselineskip": "11.5pt",
        "arraystretch": "1.30",
    },
}

L1L7_TABLE_SPECS: dict[str, dict[str, str]] = {
    "Table1_master": {
        "stem": "l1_l7_Table1_master",
        "title": r"Table 1. Master L1--L7 Pure \textit{Ab Initio} Hold-Out Rotational Spectroscopy Benchmark (RMSD in MHz and Signed $\Delta B_0/B_0$ in \%)",
        "tabcolsep": "4.2pt",
        "fontsize": "9.5pt",
        "baselineskip": "11.5pt",
        "arraystretch": "1.28",
    },
    "Table3_challenge2": {
        "stem": "l1_l7_Table3_challenge2",
        "title": r"Table 3. Challenge 2 ($\mathrm{HCOOH\cdots C_4H_6O}$, $N=84$ Lines): Band-Resolved Hold-Out RMSD, L2 VPT2 Blow-Up, and L3 1D-DVR/LAM Rescue",
        "tabcolsep": "3.4pt",
        "fontsize": "9.5pt",
        "baselineskip": "11.5pt",
        "arraystretch": "1.28",
    },
}

_OVERFULL_PT_RE = re.compile(r"Overfull \\hbox \(([0-9]+(?:\.[0-9]+)?)pt too wide\)")


@dataclass
class CompileResult:
    table_id: str
    tabular_tex: Path
    standalone_tex: Path
    pdf_path: Path
    pdflatex_executable: str
    latex_errors: list[str]
    overfull_hboxes: list[str]
    max_overfull_pt: float
    page_count: int
    passed: bool


def find_pdflatex(explicit: str | Path | None = None) -> Path:
    """Locate a working `pdflatex` executable (explicit arg, env var, PATH, or user TinyTeX)."""
    candidates: list[Path] = []
    if explicit is not None:
        candidates.append(Path(explicit))
    env_bin = os.environ.get("COCHEM_PDFLATEX", "").strip()
    if env_bin:
        candidates.append(Path(env_bin))
    which_bin = shutil.which("pdflatex")
    if which_bin:
        candidates.append(Path(which_bin))
    home = Path.home()
    candidates.extend(
        [
            home / "AppData" / "Roaming" / "TinyTeX" / "bin" / "windows" / "pdflatex.exe",
            home / "AppData" / "Roaming" / "TinyTeX" / "bin" / "win32" / "pdflatex.exe",
            home / ".TinyTeX" / "bin" / "x86_64-linux" / "pdflatex",
            Path("/usr/bin/pdflatex"),
        ]
    )
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError(
        "pdflatex executable not found (checked COCHEM_PDFLATEX, PATH, and user TinyTeX locations)."
    )


def build_standalone_wrapper_tex(
    *,
    title: str,
    tabular_filename: str,
    fontsize: str = "9.5pt",
    baselineskip: str = "11.5pt",
    tabcolsep: str = "4.2pt",
    arraystretch: str = "1.30",
    landscape: bool = True,
) -> str:
    """Render a standalone 9.5-10 pt booktabs `.tex` wrapper inputting `tabular_filename`."""
    geom_opts = "letterpaper,landscape,margin=0.45in" if landscape else "letterpaper,margin=0.65in"
    return "\n".join(
        [
            r"\documentclass[10pt]{article}",
            rf"\usepackage[{geom_opts}]{{geometry}}",
            r"\usepackage[T1]{fontenc}",
            r"\usepackage{lmodern}",
            r"\usepackage{booktabs}",
            r"\usepackage{amsmath,amssymb}",
            r"\usepackage{xcolor}",
            r"\pagestyle{empty}",
            r"\begin{document}",
            r"\vspace*{\fill}",
            r"\begin{center}",
            r"\begin{minipage}{0.98\textwidth}",
            r"\centering",
            r"{\fontsize{11pt}{13.5pt}\selectfont\bfseries " + title + r"}\par",
            r"\vspace{9pt}",
            r"{\fontsize{" + fontsize + r"}{" + baselineskip + r"}\selectfont",
            r"\renewcommand{\arraystretch}{" + arraystretch + r"}",
            r"\setlength{\tabcolsep}{" + tabcolsep + r"}",
            r"\input{" + tabular_filename + r"}",
            r"}",
            r"\end{minipage}",
            r"\end{center}",
            r"\vspace*{\fill}",
            r"\end{document}",
            "",
        ]
    )


def parse_latex_log(log_text: str) -> tuple[list[str], list[str], float, int]:
    """Parse LaTeX `.log` for fatal `!` errors, `Overfull \\hbox` lines, max overfull pt, and pages."""
    errors = [line.strip() for line in log_text.splitlines() if line.startswith("!")]
    overfull = [line.strip() for line in log_text.splitlines() if "Overfull \\hbox" in line]
    overfull_pts = [float(m.group(1)) for line in overfull for m in [_OVERFULL_PT_RE.search(line)] if m]
    max_pt = max(overfull_pts) if overfull_pts else 0.0
    m = re.search(r"Output written on .*?\((\d+)\s+page", log_text, re.DOTALL)
    page_count = int(m.group(1)) if m else 0
    return errors, overfull, max_pt, page_count


def compile_tabular_to_pdf(
    *,
    table_id: str,
    tabular_path: Path,
    standalone_tex_path: Path,
    pdf_target: Path,
    title: str,
    fontsize: str = "9.5pt",
    baselineskip: str = "11.5pt",
    tabcolsep: str = "4.2pt",
    arraystretch: str = "1.30",
    landscape: bool = True,
    pdflatex_bin: str | Path | None = None,
) -> CompileResult:
    """Write standalone `.tex` wrapper and compile via `pdflatex` asserting 0 errors, 0 pt overfull, 1 page."""
    if not tabular_path.is_file():
        raise FileNotFoundError(f"Missing _tabular.tex fragment: {tabular_path}")

    pdflatex_exe = find_pdflatex(pdflatex_bin)
    wrapper_src = build_standalone_wrapper_tex(
        title=title,
        tabular_filename=tabular_path.name,
        fontsize=fontsize,
        baselineskip=baselineskip,
        tabcolsep=tabcolsep,
        arraystretch=arraystretch,
        landscape=landscape,
    )
    standalone_tex_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_tex = standalone_tex_path.with_suffix(".tex.tmp")
    tmp_tex.write_text(wrapper_src, encoding="utf-8", newline="\n")
    os.replace(tmp_tex, standalone_tex_path)

    jobname = pdf_target.stem
    creationflags = 0x08000000 if os.name == "nt" else 0
    with tempfile.TemporaryDirectory(prefix=f"scribe_{table_id}_") as tmp_str:
        tmp_dir = Path(tmp_str)
        shutil.copy2(tabular_path, tmp_dir / tabular_path.name)
        tmp_wrapper = tmp_dir / f"{jobname}.tex"
        tmp_wrapper.write_text(wrapper_src, encoding="utf-8", newline="\n")
        proc = subprocess.run(
            [
                str(pdflatex_exe),
                "-interaction=nonstopmode",
                "-halt-on-error",
                "-output-directory",
                str(tmp_dir),
                str(tmp_wrapper),
            ],
            cwd=str(tmp_dir),
            capture_output=True,
            text=True,
            check=False,
            creationflags=creationflags,
        )
        log_path = tmp_dir / f"{jobname}.log"
        log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else proc.stdout
        errors, overfull, max_pt, page_count = parse_latex_log(log_text)
        if proc.returncode != 0 and not errors:
            errors.append(f"pdflatex exited with return code {proc.returncode}")

        compiled_pdf = tmp_dir / f"{jobname}.pdf"
        passed = (
            proc.returncode == 0
            and len(errors) == 0
            and len(overfull) == 0
            and max_pt == 0.0
            and page_count == 1
            and compiled_pdf.is_file()
        )
        if compiled_pdf.is_file():
            pdf_target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(compiled_pdf, pdf_target)

    return CompileResult(
        table_id=table_id,
        tabular_tex=tabular_path,
        standalone_tex=standalone_tex_path,
        pdf_path=pdf_target,
        pdflatex_executable=str(pdflatex_exe),
        latex_errors=errors,
        overfull_hboxes=overfull,
        max_overfull_pt=max_pt,
        page_count=page_count,
        passed=passed,
    )


def compile_single_table(
    out_dir: str | Path,
    campaign_slug: str,
    table_id: str,
    *,
    pdflatex_bin: str | Path | None = None,
) -> CompileResult:
    """Compile a vdW table (`T1A`, `T2A`, or `T3`) to standalone `.tex` + 1-page `.pdf`."""
    out_root = Path(out_dir)
    spec = TABLE_SPECS[table_id]
    title = spec["title"]
    if campaign_slug != "hcooh-hsh":
        safe_slug = campaign_slug.replace("_", r"\_")
        title = title.replace(r"$\mathrm{HCOOH\cdots H_2S}$", safe_slug)
    return compile_tabular_to_pdf(
        table_id=table_id,
        tabular_path=out_root / f"{campaign_slug}_{table_id}_SCRIBE_tabular.tex",
        standalone_tex_path=out_root / f"{campaign_slug}_{table_id}_SCRIBE_pub.tex",
        pdf_target=out_root / f"{campaign_slug}_{table_id}_SCRIBE_pub.pdf",
        title=title,
        fontsize=spec["fontsize"],
        baselineskip=spec["baselineskip"],
        tabcolsep=spec["tabcolsep"],
        arraystretch=spec["arraystretch"],
        pdflatex_bin=pdflatex_bin,
    )


def compile_all_tables(
    out_dir: str | Path,
    campaign_slug: str,
    table_ids: Sequence[str] = ("T1A", "T2A", "T3"),
    *,
    pdflatex_bin: str | Path | None = None,
) -> list[CompileResult]:
    """Compile all specified vdW tables and raise if any fails 0-error / 0-pt-overfull / 1-page gate."""
    results = [compile_single_table(out_dir, campaign_slug, tid, pdflatex_bin=pdflatex_bin) for tid in table_ids]
    failed = [r for r in results if not r.passed]
    if failed:
        details = "; ".join(
            f"{r.table_id}: errors={r.latex_errors}, overfull={r.overfull_hboxes}, pages={r.page_count}"
            for r in failed
        )
        raise RuntimeError(f"LaTeX table compilation gate failed: {details}")
    return results


def compile_single_l1l7_table(
    out_dir: str | Path,
    table_id: str,
    *,
    pdflatex_bin: str | Path | None = None,
) -> CompileResult:
    """Compile an L1-L7 table (`Table1_master` or `Table3_challenge2`) to standalone `.tex` + 1-page `.pdf`."""
    out_root = Path(out_dir)
    spec = L1L7_TABLE_SPECS[table_id]
    stem = spec["stem"]
    return compile_tabular_to_pdf(
        table_id=table_id,
        tabular_path=out_root / f"{stem}_SCRIBE_tabular.tex",
        standalone_tex_path=out_root / f"{stem}_SCRIBE_pub.tex",
        pdf_target=out_root / f"{stem}_SCRIBE_pub.pdf",
        title=spec["title"],
        fontsize=spec["fontsize"],
        baselineskip=spec["baselineskip"],
        tabcolsep=spec["tabcolsep"],
        arraystretch=spec["arraystretch"],
        pdflatex_bin=pdflatex_bin,
    )


def compile_all_l1l7_tables(
    out_dir: str | Path,
    table_ids: Sequence[str] = ("Table1_master", "Table3_challenge2"),
    *,
    pdflatex_bin: str | Path | None = None,
) -> list[CompileResult]:
    """Compile all L1-L7 tables asserting 0 errors, 0 pt horizontal overfull, and 1 page each."""
    results = [compile_single_l1l7_table(out_dir, tid, pdflatex_bin=pdflatex_bin) for tid in table_ids]
    failed = [r for r in results if not r.passed]
    if failed:
        details = "; ".join(
            f"{r.table_id}: errors={r.latex_errors}, overfull={r.overfull_hboxes}, pages={r.page_count}"
            for r in failed
        )
        raise RuntimeError(f"L1-L7 LaTeX table compilation gate failed: {details}")
    return results


__all__ = [
    "L1L7_TABLE_SPECS",
    "TABLE_SPECS",
    "CompileResult",
    "build_standalone_wrapper_tex",
    "compile_all_l1l7_tables",
    "compile_all_tables",
    "compile_single_l1l7_table",
    "compile_single_table",
    "compile_tabular_to_pdf",
    "find_pdflatex",
    "parse_latex_log",
]
