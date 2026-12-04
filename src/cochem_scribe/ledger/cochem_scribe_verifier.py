"""Reusable Layer-1 raw-calculation & canonical-CSV verification library for CoChem-SCRIBE v1.0.

Supports binary PASS/FAIL gate checks for:
- ORCA 6.1.1 raw output files (termination, optimization convergence, method,
  basis set, grid, relaxed double-hybrid dipole, imaginary vibrational modes)
- GPU4PySCF / PySCF raw output files
- Multiwfn QTAIM / IGMH raw output files
- NBO 7 raw output files
- Canonical SCRIBE CSV schemas (T1A, T2A, T3) with SHA-256 provenance
- Publication zero-provenance-clutter lint (ensuring ORACLE provenance stays separate from SCRIBE tables)
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
import re
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "cochem-scribe-verifier/1.0"

DOUBLE_HYBRID_TOKENS = (
    "revdsd",
    "dsd-pbep86",
    "dsd-blyp",
    "b2plyp",
    "b2gp-plyp",
    "pwpb95",
    "wb2plyp",
    "wb2gp-plyp",
    "rsd-pbep86",
)

FORBIDDEN_PROVENANCE_CLUTTER_TOKENS: tuple[str, ...] = (
    "mapping.csv",
    "mlff_benchmark_full.csv",
    "revdsd_results.csv",
    "bcp_table.csv",
    "led_table.csv",
    "nbo_interactions.json",
    "wb97xv_gpu_revdsd_preopt.csv",
    "h2s_ftmw_target_predictions.csv",
    "n2o_ftmw_target_predictions.csv",
    "D:\\_orca_jobs",
    "G:\\My Drive",
)


@dataclass
class GateResult:
    gate_id: str
    passed: bool
    detail: str
    target: str = ""
    severity: str = "ERROR"

    @property
    def status(self) -> str:
        return "PASS" if self.passed else "FAIL"

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["status"] = self.status
        return d


@dataclass
class FileVerificationResult:
    file_path: str
    file_type: str
    sha256: str
    passed: bool
    gates: list[GateResult] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_path": self.file_path,
            "file_type": self.file_type,
            "sha256": self.sha256,
            "status": "PASS" if self.passed else "FAIL",
            "passed": self.passed,
            "gates": [g.to_dict() for g in self.gates],
            "metadata": self.metadata,
        }


def sha256_file(path: str | Path) -> str:
    p = Path(path)
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_write_json(path: str | Path, payload: dict[str, Any]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    text = json.dumps(payload, indent=2, sort_keys=False) + "\n"
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, p)


def _is_double_hybrid(text_or_method: str) -> bool:
    low = text_or_method.lower()
    return any(tok in low for tok in DOUBLE_HYBRID_TOKENS)


def check_zero_provenance_clutter(text: str, *, label: str = "<memory>") -> list[str]:
    """Return any forbidden ORACLE provenance tokens leaked into a SCRIBE publication surface."""
    hits: list[str] = []
    for tok in FORBIDDEN_PROVENANCE_CLUTTER_TOKENS:
        if tok in text:
            hits.append(f"{label}: forbidden provenance clutter token {tok!r}")
    return hits


def assert_zero_provenance_clutter(text: str, *, label: str = "<memory>") -> None:
    """Raise ValueError if any ORACLE provenance clutter leaks into a SCRIBE publication surface."""
    hits = check_zero_provenance_clutter(text, label=label)
    if hits:
        raise ValueError("Publication zero-provenance-clutter gate failed:\n" + "\n".join(hits))


def verify_orca_output(
    path: str | Path,
    *,
    expected_method: str | None = None,
    expected_basis: str | None = None,
    expected_grid: str | None = None,
    require_opt_converged: bool = True,
    expected_imag_modes: int = 0,
    require_relaxed_dipole: bool | None = None,
    imag_threshold_cm1: float = -1.0,
) -> FileVerificationResult:
    """Verify an ORCA 6.1.1 output file against binary physical/numerical gates."""
    path = Path(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    digest = sha256_file(path)
    gates: list[GateResult] = []
    meta: dict[str, Any] = {}

    has_term = "****ORCA TERMINATED NORMALLY****" in text
    gates.append(
        GateResult(
            gate_id="ORCA_NORMAL_TERMINATION",
            passed=has_term,
            detail=(
                "Found ****ORCA TERMINATED NORMALLY****"
                if has_term
                else "Missing ****ORCA TERMINATED NORMALLY**** marker"
            ),
            target=str(path),
        )
    )

    bang_lines = [
        line.strip()
        for line in text.splitlines()
        if re.match(r"^\|\s*\d+>\s*!", line) or line.lstrip().startswith("!")
    ]
    keyword_blob = " ".join(bang_lines)
    meta["keyword_lines"] = bang_lines

    is_opt_job = bool(
        re.search(r"\b(?:OPT|TIGHTOPT|VERYTIGHTOPT|LOOSEOPT)\b", keyword_blob, re.IGNORECASE)
    )
    if require_opt_converged or is_opt_job:
        opt_conv = "THE OPTIMIZATION HAS CONVERGED" in text
        gates.append(
            GateResult(
                gate_id="ORCA_OPT_CONVERGED",
                passed=opt_conv,
                detail=(
                    "Found THE OPTIMIZATION HAS CONVERGED"
                    if opt_conv
                    else "Missing THE OPTIMIZATION HAS CONVERGED marker"
                ),
                target=str(path),
            )
        )

    if expected_method:
        pat = re.escape(expected_method)
        method_ok = bool(re.search(pat, text, re.IGNORECASE))
        gates.append(
            GateResult(
                gate_id="ORCA_METHOD_MATCH",
                passed=method_ok,
                detail=(
                    f"Matched method '{expected_method}'"
                    if method_ok
                    else f"Expected method '{expected_method}' not found in output"
                ),
                target=str(path),
            )
        )

    if expected_basis:
        pat = r"(?<![A-Za-z0-9_-])" + re.escape(expected_basis) + r"(?![A-Za-z0-9_-])"
        basis_ok = bool(re.search(pat, keyword_blob or text, re.IGNORECASE))
        gates.append(
            GateResult(
                gate_id="ORCA_BASIS_MATCH",
                passed=basis_ok,
                detail=(
                    f"Matched basis set '{expected_basis}'"
                    if basis_ok
                    else f"Expected basis set '{expected_basis}' not found"
                ),
                target=str(path),
            )
        )

    if expected_grid:
        pat = r"(?<![A-Za-z0-9_-])" + re.escape(expected_grid) + r"(?![A-Za-z0-9_-])"
        grid_ok = bool(re.search(pat, text, re.IGNORECASE))
        gates.append(
            GateResult(
                gate_id="ORCA_GRID_MATCH",
                passed=grid_ok,
                detail=(
                    f"Matched grid '{expected_grid}'"
                    if grid_ok
                    else f"Expected grid '{expected_grid}' not found"
                ),
                target=str(path),
            )
        )

    is_dh = _is_double_hybrid(expected_method or "") or _is_double_hybrid(keyword_blob)
    check_relaxed = require_relaxed_dipole if require_relaxed_dipole is not None else is_dh
    if check_relaxed:
        has_unrelaxed_flag = bool(
            re.search(
                r"\bDENSITY\s+UNRELAXED\b|\bUNRELAXED\s+MP2\s+DENSITY\b",
                text,
                re.IGNORECASE,
            )
        )
        has_relaxed_flag = bool(
            re.search(
                r"\bDENSITY\s+RELAXED\b|\bRELAXED\s+MP2\s+DENSITY\b|\bMP2\s+RELAXED\s+DENSITY\b",
                text,
                re.IGNORECASE,
            )
        )
        relaxed_ok = has_relaxed_flag and not has_unrelaxed_flag
        gates.append(
            GateResult(
                gate_id="ORCA_RELAXED_DIPOLE",
                passed=relaxed_ok,
                detail=(
                    "Verified relaxed MP2/double-hybrid density for dipole properties"
                    if relaxed_ok
                    else "Double-hybrid output lacks relaxed density or specifies UNRELAXED density"
                ),
                target=str(path),
            )
        )

    freq_section_match = re.search(
        r"VIBRATIONAL FREQUENCIES(.*?)(?:\n\s*\n\s*-{5,}|\Z)",
        text,
        re.DOTALL | re.IGNORECASE,
    )
    if freq_section_match:
        freq_block = freq_section_match.group(1)
        freq_vals: list[float] = []
        for m in re.finditer(
            r"^\s*\d+:\s*(-?\d+(?:\.\d+)?)\s*cm\*\*-1",
            freq_block,
            re.MULTILINE,
        ):
            freq_vals.append(float(m.group(1)))
        imag_modes = [v for v in freq_vals if v < imag_threshold_cm1]
        meta["num_frequencies"] = len(freq_vals)
        meta["imaginary_frequencies_cm1"] = imag_modes
        imag_ok = len(imag_modes) == expected_imag_modes
        gates.append(
            GateResult(
                gate_id="ORCA_IMAGINARY_MODES",
                passed=imag_ok,
                detail=(
                    f"Found {len(imag_modes)} imaginary mode(s) (expected {expected_imag_modes})"
                    if imag_ok
                    else f"Found {len(imag_modes)} imaginary mode(s) {imag_modes} (expected {expected_imag_modes})"
                ),
                target=str(path),
            )
        )

    passed = all(g.passed for g in gates)
    return FileVerificationResult(
        file_path=str(path),
        file_type="orca_6_output",
        sha256=digest,
        passed=passed,
        gates=gates,
        metadata=meta,
    )


def verify_pyscf_output(
    path: str | Path,
    *,
    expected_method: str | None = None,
    expected_basis: str | None = None,
    require_scf_converged: bool = True,
) -> FileVerificationResult:
    """Verify a GPU4PySCF / PySCF log file."""
    path = Path(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    digest = sha256_file(path)
    gates: list[GateResult] = []

    scf_ok = bool(re.search(r"converged SCF energy\s*=\s*-?\d+\.\d+", text, re.IGNORECASE))
    if require_scf_converged:
        gates.append(
            GateResult(
                gate_id="PYSCF_SCF_CONVERGED",
                passed=scf_ok,
                detail="Found converged SCF energy" if scf_ok else "Missing converged SCF energy",
                target=str(path),
            )
        )

    if expected_method:
        ok = bool(re.search(re.escape(expected_method), text, re.IGNORECASE))
        gates.append(
            GateResult(
                gate_id="PYSCF_METHOD_MATCH",
                passed=ok,
                detail=f"Method '{expected_method}' {'found' if ok else 'missing'}",
                target=str(path),
            )
        )

    if expected_basis:
        pat = r"(?<![A-Za-z0-9_-])" + re.escape(expected_basis) + r"(?![A-Za-z0-9_-])"
        ok = bool(re.search(pat, text, re.IGNORECASE))
        gates.append(
            GateResult(
                gate_id="PYSCF_BASIS_MATCH",
                passed=ok,
                detail=f"Basis '{expected_basis}' {'found' if ok else 'missing'}",
                target=str(path),
            )
        )

    passed = all(g.passed for g in gates) if gates else scf_ok
    return FileVerificationResult(
        file_path=str(path),
        file_type="pyscf_output",
        sha256=digest,
        passed=passed,
        gates=gates,
    )


def verify_multiwfn_output(path: str | Path) -> FileVerificationResult:
    """Verify a Multiwfn QTAIM / IGMH log file."""
    path = Path(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    digest = sha256_file(path)
    has_banner = "Multiwfn" in text
    has_analysis = bool(
        re.search(
            r"CP\s+\d+|Bond critical point|IGMH|Density of all electrons",
            text,
            re.IGNORECASE,
        )
    )
    has_error = bool(re.search(r"\bERROR:|forrtl: severe", text, re.IGNORECASE))
    gates = [
        GateResult(
            gate_id="MULTIWFN_BANNER",
            passed=has_banner,
            detail="Found Multiwfn header" if has_banner else "Missing Multiwfn header",
            target=str(path),
        ),
        GateResult(
            gate_id="MULTIWFN_ANALYSIS_PRESENT",
            passed=has_analysis and not has_error,
            detail=(
                "Found QTAIM/IGMH analysis without fatal errors"
                if (has_analysis and not has_error)
                else "Missing QTAIM/IGMH analysis or fatal error detected"
            ),
            target=str(path),
        ),
    ]
    return FileVerificationResult(
        file_path=str(path),
        file_type="multiwfn_output",
        sha256=digest,
        passed=all(g.passed for g in gates),
        gates=gates,
    )


def verify_nbo7_output(path: str | Path) -> FileVerificationResult:
    """Verify an NBO 7 output file."""
    path = Path(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    digest = sha256_file(path)
    has_nbo = bool(re.search(r"NBO\s*7|NATURAL BOND ORBITAL ANALYSIS", text, re.IGNORECASE))
    has_e2 = "SECOND ORDER PERTURBATION THEORY ANALYSIS" in text.upper()
    has_finish = bool(
        re.search(
            r"NBO analysis completed|\*\*\*\*ORCA TERMINATED NORMALLY\*\*\*\*|Normal termination",
            text,
            re.IGNORECASE,
        )
    )
    gates = [
        GateResult(
            gate_id="NBO7_HEADER",
            passed=has_nbo,
            detail="Found NBO 7 header" if has_nbo else "Missing NBO 7 header",
            target=str(path),
        ),
        GateResult(
            gate_id="NBO7_E2_SECTION",
            passed=has_e2,
            detail="Found E(2) perturbation section" if has_e2 else "Missing E(2) perturbation section",
            target=str(path),
        ),
        GateResult(
            gate_id="NBO7_COMPLETION",
            passed=has_finish,
            detail="Found NBO completion marker" if has_finish else "Missing NBO completion marker",
            target=str(path),
        ),
    ]
    return FileVerificationResult(
        file_path=str(path),
        file_type="nbo7_output",
        sha256=digest,
        passed=all(g.passed for g in gates),
        gates=gates,
    )


CANONICAL_CSV_SCHEMAS: dict[str, dict[str, Any]] = {
    "T1A": {
        "required_columns": [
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
            "uncertainty_label",
        ],
        "numeric_columns": [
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
        ],
        "nullable_numeric_columns": [],
    },
    "T2A": {
        "required_columns": [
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
            "uncertainty_label",
        ],
        "numeric_columns": [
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
        ],
        "nullable_numeric_columns": [],
    },
    "T3": {
        "required_columns": [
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
            "LED_Sum_Rule_Residual_Eh",
            "mandatory_caveat",
        ],
        "numeric_columns": [
            "E2_primary_kcal",
            "E2_secondary_kcal",
            "Delta_q_NPA_me",
            "QTAIM_rho_BCP_au",
            "QTAIM_laplacian_BCP_au",
            "QTAIM_H_BCP_au",
            "QTAIM_ellipticity",
        ],
        "nullable_numeric_columns": [
            "LED_E_elstat_kcal",
            "LED_E_exch_kcal",
            "LED_E_disp_total_kcal",
            "LED_E_CT_total_kcal",
            "LED_dE_triples_kcal",
            "LED_Sum_Rule_Residual_Eh",
        ],
    },
}


def verify_canonical_csv(path: str | Path, table_id: str) -> FileVerificationResult:
    """Validate a canonical SCRIBE CSV against its schema and numeric constraints."""
    path = Path(path)
    if table_id not in CANONICAL_CSV_SCHEMAS:
        raise ValueError(f"Unknown canonical table_id: {table_id}")
    schema = CANONICAL_CSV_SCHEMAS[table_id]
    digest = sha256_file(path)
    gates: list[GateResult] = []

    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    missing_cols = [c for c in schema["required_columns"] if c not in fieldnames]
    gates.append(
        GateResult(
            gate_id=f"CSV_{table_id}_SCHEMA_COLUMNS",
            passed=len(missing_cols) == 0,
            detail=(
                f"All {len(schema['required_columns'])} required columns present"
                if not missing_cols
                else f"Missing required columns: {missing_cols}"
            ),
            target=str(path),
        )
    )

    gates.append(
        GateResult(
            gate_id=f"CSV_{table_id}_NON_EMPTY",
            passed=len(rows) > 0,
            detail=f"Row count = {len(rows)}",
            target=str(path),
        )
    )

    labels = [(r.get("isomer_label") or "").strip() for r in rows]
    unique_ok = len(labels) == len(set(labels)) and all(bool(x) for x in labels)
    gates.append(
        GateResult(
            gate_id=f"CSV_{table_id}_UNIQUE_ISOMERS",
            passed=unique_ok,
            detail=f"{len(labels)} unique isomer labels" if unique_ok else "Duplicate or empty isomer labels",
            target=str(path),
        )
    )

    bad_numeric: list[str] = []
    if not missing_cols:
        for idx, row in enumerate(rows, start=1):
            for col in schema["numeric_columns"]:
                raw = (row.get(col) or "").strip()
                try:
                    val = float(raw)
                    if not math.isfinite(val):
                        bad_numeric.append(f"row {idx}:{col}={raw!r} (non-finite)")
                except ValueError:
                    bad_numeric.append(f"row {idx}:{col}={raw!r}")
            for col in schema["nullable_numeric_columns"]:
                raw = (row.get(col) or "").strip()
                if raw == "" or raw.upper() in {"PENDING", "NAN"}:
                    continue
                try:
                    val = float(raw)
                    if not math.isfinite(val):
                        bad_numeric.append(f"row {idx}:{col}={raw!r} (non-finite)")
                except ValueError:
                    bad_numeric.append(f"row {idx}:{col}={raw!r}")

    gates.append(
        GateResult(
            gate_id=f"CSV_{table_id}_NUMERIC_INTEGRITY",
            passed=len(bad_numeric) == 0,
            detail=(
                "All numeric cells finite and parseable"
                if not bad_numeric
                else f"Numeric parse errors: {bad_numeric[:5]}"
            ),
            target=str(path),
        )
    )

    return FileVerificationResult(
        file_path=str(path),
        file_type=f"canonical_csv_{table_id}",
        sha256=digest,
        passed=all(g.passed for g in gates),
        gates=gates,
        metadata={"row_count": len(rows), "columns": fieldnames},
    )


def build_verification_report(
    campaign_slug: str,
    results: Sequence[FileVerificationResult],
) -> dict[str, Any]:
    """Assemble a structured `verification_report.json` dictionary."""
    all_gates: list[dict[str, Any]] = []
    for res in results:
        all_gates.extend(g.to_dict() for g in res.gates)
    overall_passed = bool(results) and all(r.passed for r in results)
    return {
        "schema_version": SCHEMA_VERSION,
        "campaign_slug": campaign_slug,
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overall_status": "PASS" if overall_passed else "FAIL",
        "overall_passed": overall_passed,
        "summary": {
            "files_checked": len(results),
            "files_passed": sum(1 for r in results if r.passed),
            "files_failed": sum(1 for r in results if not r.passed),
            "gates_total": len(all_gates),
            "gates_passed": sum(1 for g in all_gates if g["passed"]),
            "gates_failed": sum(1 for g in all_gates if not g["passed"]),
        },
        "files": [r.to_dict() for r in results],
    }


def discover_csv_path(data_dir: Path, campaign_slug: str, table_id: str) -> Path:
    suffix_map = {
        "T1A": "T1A_rel_energetics.csv",
        "T2A": "T2A_rotational_constants.csv",
        "T3": "T3_nbo_qtaim_led.csv",
    }
    direct = data_dir / f"{campaign_slug}_{suffix_map[table_id]}"
    if direct.exists():
        return direct
    matches = sorted(data_dir.glob(f"*{suffix_map[table_id]}"))
    if matches:
        return matches[0]
    return direct


_discover_csv_path = discover_csv_path


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CoChem-SCRIBE v1.0 raw-output & CSV verifier")
    parser.add_argument("--data-dir", type=Path, required=True, help="Directory with canonical CSVs")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for verification_report.json")
    parser.add_argument("--campaign-slug", type=str, required=True, help="Campaign slug (e.g. hcooh-hsh)")
    parser.add_argument("--raw-dir", type=Path, default=None, help="Optional directory with raw .out/.log files")
    args = parser.parse_args(argv)

    results: list[FileVerificationResult] = []
    for tid in ("T1A", "T2A", "T3"):
        csv_path = discover_csv_path(args.data_dir, args.campaign_slug, tid)
        if not csv_path.exists():
            results.append(
                FileVerificationResult(
                    file_path=str(csv_path),
                    file_type=f"canonical_csv_{tid}",
                    sha256="",
                    passed=False,
                    gates=[
                        GateResult(
                            gate_id=f"CSV_{tid}_EXISTS",
                            passed=False,
                            detail=f"Missing required CSV file: {csv_path}",
                            target=str(csv_path),
                        )
                    ],
                )
            )
        else:
            results.append(verify_canonical_csv(csv_path, tid))

    if args.raw_dir and args.raw_dir.exists():
        for p in sorted(args.raw_dir.glob("*.out")):
            results.append(verify_orca_output(p, require_opt_converged=False))

    report = build_verification_report(args.campaign_slug, results)
    report_path = args.out_dir / "verification_report.json"
    atomic_write_json(report_path, report)
    print(
        f"[verifier] {report['overall_status']} "
        f"({report['summary']['gates_passed']}/{report['summary']['gates_total']} gates) -> {report_path}"
    )
    return 0 if report["overall_passed"] else 1


__all__ = [
    "CANONICAL_CSV_SCHEMAS",
    "DOUBLE_HYBRID_TOKENS",
    "FORBIDDEN_PROVENANCE_CLUTTER_TOKENS",
    "SCHEMA_VERSION",
    "FileVerificationResult",
    "GateResult",
    "assert_zero_provenance_clutter",
    "atomic_write_json",
    "build_verification_report",
    "check_zero_provenance_clutter",
    "discover_csv_path",
    "main",
    "sha256_file",
    "verify_canonical_csv",
    "verify_multiwfn_output",
    "verify_nbo7_output",
    "verify_orca_output",
    "verify_pyscf_output",
]
