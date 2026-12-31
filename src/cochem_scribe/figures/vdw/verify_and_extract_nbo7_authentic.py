#!/usr/bin/env python3
"""
Authentic Native NBO 7 Verifier & Extractor for HCOOH...H2S (ZERO mocks, ZERO fallbacks).

Parses ONLY real native NBO 7 output (*.out / nbo_analysis.out), verifying:
  1. Native NBO 7 header and exact SCF density analysis
  2. Exact electron count == 42 electrons (C + 2*O + 4*H + S = 42)
  3. Native Second Order Perturbation Theory Analysis E(2) entries with
     donor/acceptor orbital indices, E(2) (kcal/mol), E(j)-E(i) (a.u.), and F(i,j) (a.u.)
  4. Signed Natural Population Analysis (NPA) fragment charge q(H2S)

If native NBO 7 output is absent or fails verification, emits:
  {"status": "PENDING_NATIVE_NBO7", ...}
and NEVER fabricates or falls back to hardcoded/quarantined numbers.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
from pathlib import Path
from typing import Any

EXPECTED_ELECTRONS = 42.0
ELECTRON_TOL = 0.01

_NBO7_HEADER_RE = re.compile(r"(NBO\s+7\.\d+|NATURAL\s+BOND\s+ORBITAL\s+ANALYSIS)", re.IGNORECASE)
_SCF_DENSITY_RE = re.compile(r"(SCF\s+density|Analyzing\s+the\s+SCF\s+density|SCF\s+Natural)", re.IGNORECASE)
_TOTAL_ELEC_RE = re.compile(
    r"Total\s+(?:electrons|NPA\s+electrons)?\s*[:=]?\s*([0-9]+\.[0-9]+|[0-9]+)",
    re.IGNORECASE,
)
# Matches native NBO 7 E(2) lines, e.g.:
#  12. LP ( 2) S  6   /  45. BD*( 1) O  2 - H  3       7.45    0.82    0.071
_E2_LINE_RE = re.compile(
    r"^\s*(\d+)\.\s+(.+?)\s{2,}(\d+)\.\s+(.+?)\s+([0-9]+\.[0-9]+)\s+([0-9]+\.[0-9]+)\s+([0-9]+\.[0-9]+)\s*$"
)
# Matches native NPA summary rows, e.g.:
#   S   6   -0.19420   10.00000    6.17210    0.02210   16.19420
_NPA_ROW_RE = re.compile(
    r"^\s*([A-Z][a-z]?)\s+(\d+)\s+([+-]?\d+\.\d+)\s+\d+\.\d+\s+\d+\.\d+\s+\d+\.\d+\s+(\d+\.\d+)\s*$"
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _pending_payload(reason: str, source_path: Path | None = None) -> dict[str, Any]:
    return {
        "schema": "cochem-scribe-nbo7-authentic/1.0",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "complex": "HCOOH···H2S",
        "status": "PENDING_NATIVE_NBO7",
        "nbo7_verified": False,
        "scf_density_verified": False,
        "total_electrons": None,
        "expected_electrons": int(EXPECTED_ELECTRONS),
        "e2_interactions": [],
        "npa_atoms": [],
        "q_h2s_e": None,
        "q_h2s_me": None,
        "reason": reason,
        "source_file": str(source_path.name) if source_path else None,
    }


def parse_native_nbo7_output(
    nbo_out_path: Path | None,
    *,
    h2s_atom_indices: tuple[int, ...] = (6, 7, 8),
) -> dict[str, Any]:
    """Parse and strictly verify a native NBO 7 output file."""
    if nbo_out_path is None or not nbo_out_path.is_file():
        return _pending_payload(
            "Native NBO 7 output (*.out / nbo_analysis.out) not provided or not found.",
            nbo_out_path,
        )

    text = nbo_out_path.read_text(encoding="utf-8", errors="replace")
    if not _NBO7_HEADER_RE.search(text):
        return _pending_payload(
            "Missing native NBO 7 header (NBO 7.x / NATURAL BOND ORBITAL ANALYSIS).",
            nbo_out_path,
        )

    if not _SCF_DENSITY_RE.search(text):
        return _pending_payload(
            "SCF density verification marker missing in NBO 7 output.",
            nbo_out_path,
        )

    # Parse NPA atomic charges and total electron count
    npa_atoms: list[dict[str, Any]] = []
    in_npa = False
    for line in text.splitlines():
        if "Summary of Natural Population Analysis" in line:
            in_npa = True
            continue
        if in_npa and line.strip().startswith("===="):
            if npa_atoms:
                in_npa = False
            continue
        if in_npa:
            m = _NPA_ROW_RE.match(line)
            if m:
                npa_atoms.append(
                    {
                        "symbol": m.group(1),
                        "atom_index": int(m.group(2)),
                        "natural_charge_e": float(m.group(3)),
                        "total_electrons": float(m.group(4)),
                    }
                )

    total_elec: float | None = None
    if npa_atoms:
        total_elec = round(sum(a["total_electrons"] for a in npa_atoms), 5)
    else:
        m_tot = _TOTAL_ELEC_RE.search(text)
        if m_tot:
            total_elec = float(m_tot.group(1))

    if total_elec is None or abs(total_elec - EXPECTED_ELECTRONS) > ELECTRON_TOL:
        return _pending_payload(
            f"Electron count verification failed: expected {EXPECTED_ELECTRONS:.1f}, got {total_elec}.",
            nbo_out_path,
        )

    # Parse Second Order Perturbation Theory Analysis E(2)
    e2_list: list[dict[str, Any]] = []
    in_e2 = False
    for line in text.splitlines():
        if "SECOND ORDER PERTURBATION THEORY ANALYSIS" in line.upper():
            in_e2 = True
            continue
        if in_e2 and ("NATURAL BOND ORBITALS (SUMMARY)" in line.upper() or "NHO DIRECTIONALITY" in line.upper()):
            in_e2 = False
            continue
        if in_e2:
            m = _E2_LINE_RE.match(line)
            if m:
                e2_list.append(
                    {
                        "donor_index": int(m.group(1)),
                        "donor_orbital": " ".join(m.group(2).split()),
                        "acceptor_index": int(m.group(3)),
                        "acceptor_orbital": " ".join(m.group(4).split()),
                        "E2_kcal_mol": float(m.group(5)),
                        "energy_gap_au": float(m.group(6)),
                        "fock_coupling_au": float(m.group(7)),
                    }
                )

    if not e2_list:
        return _pending_payload(
            "No native NBO 7 Second Order Perturbation E(2) entries parsed.",
            nbo_out_path,
        )

    # Compute signed NPA fragment charge q(H2S)
    h2s_rows = [a for a in npa_atoms if a["atom_index"] in h2s_atom_indices]
    if len(h2s_rows) != len(h2s_atom_indices):
        return _pending_payload(
            f"NPA fragment atoms {h2s_atom_indices} incomplete in native NBO 7 output.",
            nbo_out_path,
        )
    q_h2s_e = round(sum(a["natural_charge_e"] for a in h2s_rows), 5)
    q_h2s_me = round(q_h2s_e * 1000.0, 2)

    return {
        "schema": "cochem-scribe-nbo7-authentic/1.0",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "complex": "HCOOH···H2S",
        "status": "VERIFIED_NATIVE_NBO7",
        "nbo7_verified": True,
        "scf_density_verified": True,
        "total_electrons": total_elec,
        "expected_electrons": int(EXPECTED_ELECTRONS),
        "e2_interactions": e2_list,
        "npa_atoms": npa_atoms,
        "q_h2s_e": q_h2s_e,
        "q_h2s_me": q_h2s_me,
        "source_file": nbo_out_path.name,
        "source_sha256": _sha256_file(nbo_out_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify & extract authentic native NBO 7 data.")
    parser.add_argument(
        "--nbo-out",
        type=Path,
        default=None,
        help="Path to native NBO 7 output (*.out / nbo_analysis.out). Omit to emit PENDING_NATIVE_NBO7.",
    )
    parser.add_argument("--out", type=Path, required=True, help="Output JSON path")
    args = parser.parse_args()
    result = parse_native_nbo7_output(args.nbo_out)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"[{result['status']}] Wrote {args.out}")


if __name__ == "__main__":
    main()
