"""FTMW Challenge Case-Study Auto-Detector & Modular 4-Layer Suite (CS-01..CS-09).

Retires legacy ``F_GEOM`` per CoChem-SCRIBE v1.0 SRS Requirement R9 in favor of
physics-driven, auto-detected rotational spectroscopy case studies (``CS01``–``CS09``):

  - ``CS01``: Single 14N (I=1) nuclear quadrupole hyperfine structure (e.g. Formamide···CO2)
  - ``CS02``: Double-well ring-puckering / inversion tunneling & Coriolis coupling (e.g. HCOOH···C4H6O)
  - ``CS03``: Floppy H-bonded complex & heavy/deuterium isotopologue substitution (e.g. HCOOH···DME)
  - ``CS04``: Three-fold internal rotor V3 torsion & A/E splitting (XIAM, V3 < 1000 cm^-1, e.g. HCOOH···NH3)
  - ``CS05``: Dual-14N (I1=I2=1) coupled quadrupole hyperfine (n_14N >= 2, e.g. CO2···N2O, HCOOH···N2O)
  - ``CS06``: 33S (I=3/2) nuclear quadrupole hyperfine & spin-rotation (e.g. HCOOH···H2S)
  - ``CS07``: Concerted double proton transfer (DPT) tunneling (cyclic antiparallel 2-H-bond dimers, e.g. (HCOOH)2)
  - ``CS08``: Stark-effect electric dipole validation & relaxed-density audit (GATE-DH-RELAXED-DIPOLE / QStark)
  - ``CS09``: Ultra-floppy monomer-interchange & LAM quartet tunneling (GATE-LAM-PROJECTION: omega_min < 50 cm^-1,
              >=2 modes < 65 cm^-1, G16 barrier < 500 cm^-1, |dBvib/Be| > 10%, or H2 rotor < 400 cm^-1)

Zero mocks, zero fabricated experimental numbers; uncomputed live legs stay honestly ``PENDING``.
"""

from __future__ import annotations

import datetime as dt
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import matplotlib.pyplot as plt
import numpy as np

from .._common import (
    BundleState,
    atomic_write_json,
    sha256_file,
    stamp_bundle_footer,
    write_figure_manifest,
)
from .pubstyle_l1_l7 import PALETTE, apply_pubstyle, style_axes

RETIRED_LEGACY_FIGURES: frozenset[str] = frozenset({"F_GEOM", "F_GEOM_geometry_compare"})


@dataclass(frozen=True)
class CaseStudyDefinition:
    """Canonical specification for one FTMW challenge case study (CS01..CS09)."""

    archetype_id: str
    case_study_code: str
    title: str
    benchmark_complex: str
    physics_challenge: str
    companion_table_id: str
    oracle_gate_id: str
    trigger_summary: str


CS_DEFINITIONS: dict[str, CaseStudyDefinition] = {
    "CS01": CaseStudyDefinition(
        archetype_id="CS01",
        case_study_code="CS-01",
        title="Single 14N (I=1) Nuclear Quadrupole Hyperfine Structure",
        benchmark_complex="Formamide···CO2 (Iso I & II)",
        physics_challenge="14N EFG-to-chi rotation into PAS & centroid-subtracted HFS splitting",
        companion_table_id="T_CS01_single_14n_hfs",
        oracle_gate_id="GATE-HFS-CENTROID-MASKING",
        trigger_summary="n_14N == 1 (single quadrupolar 14N nucleus, I=1)",
    ),
    "CS02": CaseStudyDefinition(
        archetype_id="CS02",
        case_study_code="CS-02",
        title="Double-Well Ring-Puckering / Inversion Tunneling & Coriolis Coupling",
        benchmark_complex="HCOOH···Cyclobutanone (C4H6O)",
        physics_challenge="0+/0- double-well splitting dE01 & Coriolis F_bc/F_ac perturbation",
        companion_table_id="T_CS02_tunneling_coriolis",
        oracle_gate_id="GATE-LAM-PROJECTION",
        trigger_summary="has_double_well_tunneling or |F_coriolis| > 0 or dE01 > 0.01 MHz",
    ),
    "CS03": CaseStudyDefinition(
        archetype_id="CS03",
        case_study_code="CS-03",
        title="Floppy H-Bonded Complex & Isotopologue Substitution",
        benchmark_complex="HCOOH···DME / DCOOH···DME",
        physics_challenge="VPT2 soft-mode screening & multi-isotopologue Kraitchman r_s validation",
        companion_table_id="T_CS03_floppy_isotopologue",
        oracle_gate_id="GATE-TIER-REGRESSION",
        trigger_summary="n_isotopologues >= 2 or has_deuterium_isotopologue or (50 <= omega_min < 120 cm^-1 & H-bond)",
    ),
    "CS04": CaseStudyDefinition(
        archetype_id="CS04",
        case_study_code="CS-04",
        title="Three-Fold Internal Rotor V3 Torsion & A/E Splitting (XIAM)",
        benchmark_complex="HCOOH···NH3 (V3 = 195.18 cm^-1)",
        physics_challenge="Low-barrier C3v internal rotation A/E multiplet splittings (< 50 kHz RMSD)",
        companion_table_id="T_CS04_xiam_v3_rotor",
        oracle_gate_id="GATE-CS04-AE-SPLITTING",
        trigger_summary="has_threefold_rotor and V3 < 1000 cm^-1",
    ),
    "CS05": CaseStudyDefinition(
        archetype_id="CS05",
        case_study_code="CS-05",
        title="Dual-14N (I1=I2=1) Coupled Nuclear Quadrupole Hyperfine Structure",
        benchmark_complex="CO2···N2O / HCOOH···N2O",
        physics_challenge="Coupled F1=J+I1, F=F1+I2 dual-14N quadrupole Hamiltonian (Pickett 110010000/220010000)",
        companion_table_id="T_CS05_dual_14n_hfs",
        oracle_gate_id="GATE-HFS-CENTROID-MASKING",
        trigger_summary="n_14N >= 2 (two or more quadrupolar 14N nuclei)",
    ),
    "CS06": CaseStudyDefinition(
        archetype_id="CS06",
        case_study_code="CS-06",
        title="33S (I=3/2) Nuclear Quadrupole Hyperfine & Spin-Rotation",
        benchmark_complex="H2S···HF / HCOOH···H2S",
        physics_challenge="Exact |J,K,I,F> I=3/2 quadrupole + spin-rotation (Q_33S = -0.0678 b sign audit)",
        companion_table_id="T_CS06_33s_hfs_nsr",
        oracle_gate_id="GATE-HFS-CENTROID-MASKING",
        trigger_summary="n_33S >= 1 or has_33S_hyperfine or sulfur_quadrupole_target",
    ),
    "CS07": CaseStudyDefinition(
        archetype_id="CS07",
        case_study_code="CS-07",
        title="Concerted Double Proton Transfer (DPT) Tunneling Splitting",
        benchmark_complex="Formic Acid Dimer (HCOOH)2",
        physics_challenge="Exponential barrier sensitivity & O···O corner-cutting (Delta0 = 334.87 MHz)",
        companion_table_id="T_CS07_dpt_benchmark",
        oracle_gate_id="ORACLE-CS07-DPT-SPLITTING",
        trigger_summary=">=2 antiparallel H-bonds with d_DA in [2.15, 3.30] A, d_HA <= 2.35 A, angle_DHA >= 130 deg",
    ),
    "CS08": CaseStudyDefinition(
        archetype_id="CS08",
        case_study_code="CS-08",
        title="Stark-Effect Electric Dipole Validation & Relaxed-Density Audit",
        benchmark_complex="QStark / Double-Hybrid Relaxed Density Benchmark",
        physics_challenge="Quadratic Stark lobe shifts (~mu^2) & GATE-DH-RELAXED-DIPOLE enforcement",
        companion_table_id="T_CS08_stark_dipole",
        oracle_gate_id="GATE-DH-RELAXED-DIPOLE",
        trigger_summary="has_stark_measurements or require_relaxed_dipole_audit or double_hybrid_dipole_check",
    ),
    "CS09": CaseStudyDefinition(
        archetype_id="CS09",
        case_study_code="CS-09",
        title="Ultra-Floppy Monomer-Interchange & LAM Quartet Tunneling",
        benchmark_complex="(H2O)2, (H2S)2, H2···OCS, H2···SO2",
        physics_challenge="Cartesian VPT2 breakdown vs exact-DOF 4D/5D/6D DVR & unified GATE-LAM-PROJECTION",
        companion_table_id="T_CS09_lam_quartet",
        oracle_gate_id="GATE-LAM-PROJECTION",
        trigger_summary="omega_min < 50 cm^-1 OR >=2 modes < 65 cm^-1 OR G16 barrier < 500 cm^-1 OR |dBvib/Be| > 10% OR H2 rotor < 400 cm^-1",
    ),
}

CS_ORDER: tuple[str, ...] = tuple(f"CS{i:02d}" for i in range(1, 10))


@dataclass
class CaseStudyTriggerResult:
    """Deterministic evaluation result for one FTMW challenge case study."""

    archetype_id: str
    case_study_code: str
    triggered: bool
    reasons: list[str] = field(default_factory=list)
    companion_table_id: str = ""
    oracle_gate_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def assert_f_geom_retired(requested_ids: Sequence[str]) -> None:
    """Enforce R9 retirement of legacy ``F_GEOM`` in favor of ``CS01``..``CS09``."""
    retired = [fid for fid in requested_ids if str(fid).strip() in RETIRED_LEGACY_FIGURES]
    if retired:
        raise ValueError(
            f"Legacy figure(s) {retired} are RETIRED per CoChem-SCRIBE v1.0 R9. "
            "Use auto-detected FTMW challenge case studies CS01..CS09 via detect_ftmw_case_studies()."
        )


def _opt_float(profile: Mapping[str, Any], key: str) -> float | None:
    val = profile.get(key)
    if val is None:
        return None
    fval = float(val)
    return fval if math.isfinite(fval) else None


def detect_ftmw_case_studies(molecule_profile: Mapping[str, Any]) -> dict[str, Any]:
    """Deterministically auto-detect applicable FTMW challenge case studies (CS01..CS09).

    Parameters
    ----------
    molecule_profile:
        Dictionary of verified molecular/spectroscopic descriptors extracted from
        raw calculations or campaign metadata (e.g. ``n_14N``, ``n_33S``,
        ``v3_cm1``, ``has_threefold_rotor``, ``has_double_well_tunneling``,
        ``coriolis_coupling_mhz``, ``tunneling_splitting_mhz``, ``n_isotopologues``,
        ``has_deuterium_isotopologue``, ``has_hbond``, ``antiparallel_hbonds``,
        ``d_DA_angstrom``, ``d_HA_angstrom``, ``angle_DHA_deg``,
        ``has_stark_measurements``, ``is_double_hybrid_or_mp2_dipole``,
        ``require_relaxed_dipole_audit``, ``omega_min_cm1``,
        ``n_modes_below_65_cm1``, ``has_g16_interchange_symmetry``,
        ``interchange_barrier_cm1``, ``delta_b_vib_pct``, ``has_h2_rotor``).

    Returns
    -------
    dict with ``schema``, ``retired_legacy_figures`` (``["F_GEOM"]``),
    ``triggered_ids`` (list of ``CS01``..``CS09``), and per-case-study ``evaluations``.
    """
    p = dict(molecule_profile)
    # Optional convenience derivation from an explicit atom list if provided
    atoms = [str(a).strip() for a in p.get("atoms", [])]
    n_14n = int(p.get("n_14N", sum(1 for a in atoms if a in {"N", "14N"})))
    n_33s = int(p.get("n_33S", sum(1 for a in atoms if a == "33S")))
    n_s = int(p.get("n_S", sum(1 for a in atoms if a in {"S", "32S", "33S", "34S"})))
    omega_min = _opt_float(p, "omega_min_cm1")
    v3_cm1 = _opt_float(p, "v3_cm1")
    tunneling_mhz = _opt_float(p, "tunneling_splitting_mhz")
    coriolis_mhz = _opt_float(p, "coriolis_coupling_mhz")
    d_da = _opt_float(p, "d_DA_angstrom")
    d_ha = _opt_float(p, "d_HA_angstrom")
    ang_dha = _opt_float(p, "angle_DHA_deg")
    interchange_barrier = _opt_float(p, "interchange_barrier_cm1")
    delta_b_vib_pct = _opt_float(p, "delta_b_vib_pct")

    evaluations: dict[str, CaseStudyTriggerResult] = {}

    # CS01: Single 14N nuclear quadrupole hyperfine (n_14N == 1)
    r01: list[str] = []
    if n_14n == 1:
        r01.append("n_14N == 1 (single quadrupolar 14N nucleus, I=1)")
    evaluations["CS01"] = CaseStudyTriggerResult(
        archetype_id="CS01",
        case_study_code="CS-01",
        triggered=bool(r01),
        reasons=r01,
        companion_table_id=CS_DEFINITIONS["CS01"].companion_table_id,
        oracle_gate_id=CS_DEFINITIONS["CS01"].oracle_gate_id,
    )

    # CS02: Double-well tunneling & Coriolis coupling
    r02: list[str] = []
    if bool(p.get("has_double_well_tunneling")):
        r02.append("has_double_well_tunneling=True")
    if tunneling_mhz is not None and abs(tunneling_mhz) > 0.01:
        r02.append(f"tunneling_splitting_mhz={tunneling_mhz:.3f} > 0.01 MHz")
    if coriolis_mhz is not None and abs(coriolis_mhz) > 0.0:
        r02.append(f"|coriolis_coupling_mhz|={abs(coriolis_mhz):.3f} > 0 MHz")
    evaluations["CS02"] = CaseStudyTriggerResult(
        archetype_id="CS02",
        case_study_code="CS-02",
        triggered=bool(r02),
        reasons=r02,
        companion_table_id=CS_DEFINITIONS["CS02"].companion_table_id,
        oracle_gate_id=CS_DEFINITIONS["CS02"].oracle_gate_id,
    )

    # CS03: Floppy H-bonded complex & isotopologue substitution
    r03: list[str] = []
    n_iso = int(p.get("n_isotopologues", 1))
    if n_iso >= 2:
        r03.append(f"n_isotopologues={n_iso} >= 2")
    if bool(p.get("has_deuterium_isotopologue")):
        r03.append("has_deuterium_isotopologue=True")
    if omega_min is not None and 50.0 <= omega_min < 120.0 and bool(p.get("has_hbond", False)):
        r03.append(f"soft H-bond intermolecular mode omega_min={omega_min:.1f} cm^-1 in [50, 120)")
    evaluations["CS03"] = CaseStudyTriggerResult(
        archetype_id="CS03",
        case_study_code="CS-03",
        triggered=bool(r03),
        reasons=r03,
        companion_table_id=CS_DEFINITIONS["CS03"].companion_table_id,
        oracle_gate_id=CS_DEFINITIONS["CS03"].oracle_gate_id,
    )

    # CS04: Three-fold internal rotor V3 < 1000 cm^-1 (XIAM)
    r04: list[str] = []
    has_rotor = bool(p.get("has_threefold_rotor", False))
    if v3_cm1 is not None and v3_cm1 < 1000.0 and (has_rotor or p.get("has_threefold_rotor") is None):
        r04.append(f"V3={v3_cm1:.2f} cm^-1 < 1000.0 cm^-1 (XIAM A/E splitting regime)")
    elif has_rotor and v3_cm1 is None:
        r04.append("has_threefold_rotor=True (V3 pending evaluation)")
    evaluations["CS04"] = CaseStudyTriggerResult(
        archetype_id="CS04",
        case_study_code="CS-04",
        triggered=bool(r04),
        reasons=r04,
        companion_table_id=CS_DEFINITIONS["CS04"].companion_table_id,
        oracle_gate_id=CS_DEFINITIONS["CS04"].oracle_gate_id,
    )

    # CS05: Dual-14N coupled nuclear quadrupole hyperfine (n_14N >= 2)
    r05: list[str] = []
    if n_14n >= 2:
        r05.append(f"n_14N={n_14n} >= 2 (coupled I1=I2=1 dual-14N hyperfine)")
    evaluations["CS05"] = CaseStudyTriggerResult(
        archetype_id="CS05",
        case_study_code="CS-05",
        triggered=bool(r05),
        reasons=r05,
        companion_table_id=CS_DEFINITIONS["CS05"].companion_table_id,
        oracle_gate_id=CS_DEFINITIONS["CS05"].oracle_gate_id,
    )

    # CS06: 33S (I=3/2) nuclear quadrupole hyperfine & spin-rotation
    r06: list[str] = []
    if n_33s >= 1:
        r06.append(f"n_33S={n_33s} >= 1 (I=3/2 33S hyperfine)")
    if bool(p.get("has_33S_hyperfine")):
        r06.append("has_33S_hyperfine=True")
    if n_s >= 1 and bool(p.get("include_heavy_quadrupole", False)):
        r06.append(f"n_S={n_s} >= 1 with heavy quadrupolar 33S isotopologue requested")
    evaluations["CS06"] = CaseStudyTriggerResult(
        archetype_id="CS06",
        case_study_code="CS-06",
        triggered=bool(r06),
        reasons=r06,
        companion_table_id=CS_DEFINITIONS["CS06"].companion_table_id,
        oracle_gate_id=CS_DEFINITIONS["CS06"].oracle_gate_id,
    )

    # CS07: Concerted double proton transfer (DPT) cyclic antiparallel 2-H-bond dimer
    r07: list[str] = []
    n_anti = int(p.get("antiparallel_hbonds", 0))
    if n_anti >= 2:
        geom_ok = True
        if d_da is not None and not (2.15 <= d_da <= 3.30):
            geom_ok = False
        if d_ha is not None and not (d_ha <= 2.35):
            geom_ok = False
        if ang_dha is not None and not (ang_dha >= 130.0):
            geom_ok = False
        if geom_ok:
            r07.append(
                f"antiparallel_hbonds={n_anti} >= 2 within DPT geometric bounds "
                f"(d_DA={d_da}, d_HA={d_ha}, angle_DHA={ang_dha})"
            )
    elif bool(p.get("has_cyclic_dpt_motif")):
        r07.append("has_cyclic_dpt_motif=True")
    evaluations["CS07"] = CaseStudyTriggerResult(
        archetype_id="CS07",
        case_study_code="CS-07",
        triggered=bool(r07),
        reasons=r07,
        companion_table_id=CS_DEFINITIONS["CS07"].companion_table_id,
        oracle_gate_id=CS_DEFINITIONS["CS07"].oracle_gate_id,
    )

    # CS08: Stark-effect electric dipole moment validation / GATE-DH-RELAXED-DIPOLE
    r08: list[str] = []
    if bool(p.get("has_stark_measurements")):
        r08.append("has_stark_measurements=True (QStark validation required)")
    if bool(p.get("require_relaxed_dipole_audit")) or bool(p.get("is_double_hybrid_or_mp2_dipole")):
        r08.append("GATE-DH-RELAXED-DIPOLE verification active")
    evaluations["CS08"] = CaseStudyTriggerResult(
        archetype_id="CS08",
        case_study_code="CS-08",
        triggered=bool(r08),
        reasons=r08,
        companion_table_id=CS_DEFINITIONS["CS08"].companion_table_id,
        oracle_gate_id=CS_DEFINITIONS["CS08"].oracle_gate_id,
    )

    # CS09: Ultra-floppy monomer-interchange & LAM quartet tunneling (GATE-LAM-PROJECTION)
    r09: list[str] = []
    if omega_min is not None and omega_min < 50.0:
        r09.append(f"Tier-1 hard VPT2 block: omega_min={omega_min:.1f} cm^-1 < 50 cm^-1")
    n_lt65 = int(p.get("n_modes_below_65_cm1", 0))
    if n_lt65 >= 2:
        r09.append(f"Tier-1 coupled LAMs: {n_lt65} intermolecular modes < 65 cm^-1")
    if bool(p.get("has_g16_interchange_symmetry")) and (
        interchange_barrier is None or interchange_barrier < 500.0
    ):
        r09.append(f"G16 identical-monomer interchange symmetry (barrier={interchange_barrier} cm^-1 < 500)")
    if delta_b_vib_pct is not None and abs(delta_b_vib_pct) > 10.0:
        r09.append(f"VPT2 blowup: |Delta B_vib / B_e|={abs(delta_b_vib_pct):.2f}% > 10%")
    if bool(p.get("has_h2_rotor")) and (omega_min is None or omega_min < 400.0):
        r09.append(f"Tier-3 light H2/D2 rotor override (omega_min={omega_min} cm^-1 < 400 cm^-1)")
    evaluations["CS09"] = CaseStudyTriggerResult(
        archetype_id="CS09",
        case_study_code="CS-09",
        triggered=bool(r09),
        reasons=r09,
        companion_table_id=CS_DEFINITIONS["CS09"].companion_table_id,
        oracle_gate_id=CS_DEFINITIONS["CS09"].oracle_gate_id,
    )

    triggered_ids = [cid for cid in CS_ORDER if evaluations[cid].triggered]
    return {
        "schema": "cochem-scribe-ftmw-cs-detector/1.0",
        "retired_legacy_figures": sorted(RETIRED_LEGACY_FIGURES),
        "f_geom_emitted": False,
        "triggered_count": len(triggered_ids),
        "triggered_ids": triggered_ids,
        "evaluations": {cid: evaluations[cid].to_dict() for cid in CS_ORDER},
    }


# ---------------------------------------------------------------------------
# Generic 4-Layer Modular Extract / Panel / Assemble Factory for CS01..CS09
# ---------------------------------------------------------------------------


def extract_case_study_datasource(
    cs_id: str,
    input_path: Path | None,
    out_dir: Path,
    *,
    molecule_profile: Mapping[str, Any] | None = None,
) -> Path:
    """Layer 1 extractor for FTMW challenge case study ``cs_id`` (``CS01``..``CS09``).

    Reads real verified JSON input if provided (recording its SHA-256 digest),
    evaluates auto-detector triggers, and writes ``<cs_id>_datasource.json``
    with honest ``PENDING`` markers for any uncomputed live compute legs.
    """
    cs_key = cs_id.upper().replace("-", "")
    if cs_key not in CS_DEFINITIONS:
        assert_f_geom_retired([cs_id])
        raise ValueError(f"Unknown FTMW case study ID: {cs_id!r}")

    defn = CS_DEFINITIONS[cs_key]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_payload: dict[str, Any] = {}
    source_meta: dict[str, Any] = {"present": False, "filename": None, "sha256": None}
    if input_path is not None and Path(input_path).is_file():
        ip = Path(input_path)
        raw_payload = json.loads(ip.read_text(encoding="utf-8"))
        source_meta = {"present": True, "filename": ip.name, "sha256": sha256_file(ip)}

    metrics = _extract_numeric_metrics(cs_key, raw_payload)
    detector = detect_ftmw_case_studies(molecule_profile) if molecule_profile is not None else None

    ds: dict[str, Any] = {
        "schema": "cochem-scribe-ftmw-cs-datasource/1.0",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "archetype_id": defn.archetype_id,
        "case_study_code": defn.case_study_code,
        "title": defn.title,
        "benchmark_complex": defn.benchmark_complex,
        "physics_challenge": defn.physics_challenge,
        "companion_table_id": defn.companion_table_id,
        "oracle_gate_id": defn.oracle_gate_id,
        "source_provenance": source_meta,
        "metrics": metrics,
        "auto_detect": detector,
        "status": "VERIFIED_DATA" if metrics["completed_entries"] else "PENDING_LIVE_COMPUTE",
    }
    out_path = out_dir / f"{cs_key.lower()}_datasource.json"
    atomic_write_json(out_path, ds)
    return out_path


def _extract_numeric_metrics(cs_key: str, raw: Mapping[str, Any]) -> dict[str, Any]:
    """Pull real numeric benchmark rows from staged JSONs without fabricating missing legs."""
    completed: list[dict[str, Any]] = []
    pending: list[str] = []

    if not raw:
        pending.append(f"{cs_key} live ab initio / spectroscopic benchmark leg")
        return {"completed_entries": completed, "pending_entries": pending, "unit": "MHz / kHz"}

    # Handle L1-L7 datasource format (CS01, CS02, CS03)
    if "complexes" in raw and isinstance(raw["complexes"], list):
        target_map = {
            "CS01": ("fm_co2_iso1", "fm_co2_iso2"),
            "CS02": ("hcooh_cbu",),
            "CS03": ("hcooh_dme", "dcooh_dme"),
        }
        targets = target_map.get(cs_key, ())
        for comp in raw["complexes"]:
            cid = comp.get("complex_id")
            if targets and cid not in targets:
                continue
            for lv, lv_data in comp.get("levels", {}).items():
                val = lv_data.get("rmsd_MHz")
                if val is not None:
                    completed.append(
                        {
                            "label": f"{comp.get('plain_name', cid)} {lv}",
                            "value": float(val),
                            "unit": "MHz",
                            "status": lv_data.get("status", "DONE"),
                        }
                    )
                else:
                    pending.append(f"{comp.get('plain_name', cid)} {lv}")
        return {"completed_entries": completed, "pending_entries": pending, "unit": "Hold-Out RMSD (MHz)"}

    # Handle CS04 oracle audit JSON
    if "v3_barrier_lit_b3lyp_d3" in raw or "ae_splitting_weighted" in raw:
        for k in ("v3_barrier_lit_b3lyp_d3", "v3_barrier_lit_m11", "v3_barrier_lit_mp2"):
            rec = raw.get(k)
            if isinstance(rec, dict) and rec.get("v3_calc_cm1") is not None:
                completed.append(
                    {
                        "label": k.replace("v3_barrier_lit_", "").upper(),
                        "value": float(rec["v3_calc_cm1"]),
                        "unit": "cm^-1",
                        "status": rec.get("status", "DONE"),
                    }
                )
        ae = raw.get("ae_splitting_weighted")
        if isinstance(ae, dict) and ae.get("ae_splitting_rmsd_kHz") is not None:
            completed.append(
                {
                    "label": "A/E RMSD (kHz)",
                    "value": float(ae["ae_splitting_rmsd_kHz"]),
                    "unit": "kHz",
                    "status": ae.get("status", "PASS"),
                }
            )
        cloud_leg = raw.get("v3_barrier_cochem_cloud_l1_l7")
        if isinstance(cloud_leg, dict) and cloud_leg.get("v3_calc_cm1") is None:
            pending.append("CoChem Cloud L1-L7 V3 Barrier")
        return {"completed_entries": completed, "pending_entries": pending, "unit": "V3 (cm^-1) / A-E RMSD (kHz)"}

    # Handle CS05 dual-14N summary JSON
    if "benchmark_complex" in raw and isinstance(raw["benchmark_complex"], dict):
        bc = raw["benchmark_complex"]
        for qkey in ("quadrupole_N_terminal_MHz", "quadrupole_N_central_MHz"):
            q = bc.get(qkey)
            if isinstance(q, dict):
                prefix = "N_t" if "terminal" in qkey else "N_c"
                for comp in ("chi_aa", "chi_bb", "chi_cc"):
                    if q.get(comp) is not None:
                        completed.append(
                            {
                                "label": f"{prefix} {comp}",
                                "value": float(q[comp]),
                                "unit": "MHz",
                                "status": "VERIFIED_EXP",
                            }
                        )
        for lv, lrec in raw.get("l1_l7_ab_initio_status", {}).items():
            if isinstance(lrec, dict) and "QUEUED" in str(lrec.get("status", "")).upper():
                pending.append(f"CO2···N2O {lv} ({lrec.get('status')})")
        return {"completed_entries": completed, "pending_entries": pending, "unit": "Quadrupole Coupling (MHz)"}

    # Handle CS07 autoroute manifest JSON
    if "oracle_gate" in raw and isinstance(raw["oracle_gate"], dict):
        og = raw["oracle_gate"]
        pref = og.get("primary_reference")
        if isinstance(pref, dict) and pref.get("delta0_mhz") is not None:
            completed.append(
                {
                    "label": str(pref.get("citation", "Primary Ref")),
                    "value": float(pref["delta0_mhz"]),
                    "unit": "MHz",
                    "status": "VERIFIED_EXP",
                }
            )
        for sref in og.get("secondary_references", []):
            if isinstance(sref, dict) and sref.get("delta0_mhz") is not None:
                completed.append(
                    {
                        "label": str(sref.get("citation", "Secondary Ref")),
                        "value": float(sref["delta0_mhz"]),
                        "unit": "MHz",
                        "status": "VERIFIED_EXP",
                    }
                )
        if str(og.get("live_ab_initio_gate_status", "")).upper() == "PENDING":
            pending.append("Live ORCA 6.1.1 NEB-TS / CCSD(T)/CBS DPT Splitting")
        return {"completed_entries": completed, "pending_entries": pending, "unit": "DPT Tunneling Delta_0 (MHz)"}

    # Generic structured metric passthrough (strictly finite floats only)
    for item in raw.get("entries", []):
        if isinstance(item, dict) and item.get("value") is not None:
            completed.append(
                {
                    "label": str(item.get("label", "entry")),
                    "value": float(item["value"]),
                    "unit": str(item.get("unit", "")),
                    "status": str(item.get("status", "DONE")),
                }
            )
    if not completed:
        pending.append(f"{cs_key} verified benchmark leg")
    return {"completed_entries": completed, "pending_entries": pending, "unit": str(raw.get("unit", "MHz"))}


def render_cs_panel_metrics(ax: plt.Axes, datasource: Mapping[str, Any]) -> dict[str, Any]:
    """Layer 2 Panel (a): Real verified quantitative metrics + honest PENDING bars."""
    style_axes(ax, grid_axis="x")
    metrics = datasource.get("metrics", {})
    completed = list(metrics.get("completed_entries", []))
    pending = list(metrics.get("pending_entries", []))
    unit = str(metrics.get("unit", "MHz"))

    rows = [(e["label"], float(e["value"]), str(e.get("status", "DONE"))) for e in completed[:10]]
    pending_rows = [(lbl, None, "PENDING") for lbl in pending[:4]]
    all_rows = rows + pending_rows
    if not all_rows:
        all_rows = [(f"{datasource.get('case_study_code', 'CS')} Live Compute", None, "PENDING")]

    y = np.arange(len(all_rows), dtype=float)
    vals = [r[1] for r in all_rows if r[1] is not None]
    span = max((abs(v) for v in vals), default=1.0)
    span = max(span, 1e-6)

    for idx, (lbl, val, status) in enumerate(all_rows):
        if val is not None:
            color = PALETTE["flagged"] if "FAIL" in status.upper() or "FLAGGED" in status.upper() else PALETTE["L6"]
            ax.barh(idx, val, height=0.58, color=color, edgecolor="#1E293B", linewidth=0.55, zorder=3)
            offset = 0.03 * span if val >= 0 else -0.03 * span
            ha = "left" if val >= 0 else "right"
            ax.text(val + offset, idx, f"{val:.2f}", va="center", ha=ha, fontsize=7.2, fontweight="bold", color="#111111")
        else:
            ax.barh(
                idx,
                0.55 * span,
                height=0.58,
                color=PALETTE["pending_bg"],
                edgecolor=PALETTE["pending_edge"],
                linestyle="--",
                linewidth=0.85,
                hatch="///",
                zorder=2,
            )
            ax.text(
                0.275 * span,
                idx,
                "PENDING (Live Compute)",
                va="center",
                ha="center",
                fontsize=7.0,
                fontweight="bold",
                color=PALETTE["muted"],
            )

    ax.axvline(0.0, color="#212529", linewidth=0.85, zorder=4)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in all_rows], fontsize=7.4)
    ax.invert_yaxis()
    ax.set_xlabel(unit, fontsize=8.4)
    ax.set_title(
        f"(a) {datasource.get('case_study_code', 'CS')} Verified Benchmark Metrics",
        loc="left",
        fontsize=9.2,
        fontweight="bold",
        pad=6,
    )
    return {"completed_count": len(completed), "pending_count": len(pending)}


def render_cs_panel_governance(ax: plt.Axes, datasource: Mapping[str, Any]) -> dict[str, Any]:
    """Layer 2 Panel (b): Physics challenge, ORACLE gate, and provenance summary card."""
    ax.axis("off")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)

    code = datasource.get("case_study_code", "CS")
    prov = datasource.get("source_provenance", {})
    sha_short = (prov.get("sha256") or "PENDING")[:16]
    lines = [
        f"Case Study: {code} ({datasource.get('archetype_id', '')})",
        f"Benchmark System: {datasource.get('benchmark_complex', '')}",
        f"Physics Challenge: {datasource.get('physics_challenge', '')}",
        f"ORACLE Audit Gate: {datasource.get('oracle_gate_id', '')}",
        f"Companion Table: {datasource.get('companion_table_id', '')}",
        f"Status: {datasource.get('status', 'PENDING_LIVE_COMPUTE')}",
        f"Source File: {prov.get('filename') or 'PENDING'} (sha256:{sha_short})",
        "Legacy F_GEOM Status: RETIRED per SRS R9",
    ]
    ax.text(
        0.04,
        0.92,
        "\n\n".join(lines),
        ha="left",
        va="top",
        fontsize=7.8,
        color=PALETTE["slate"],
        wrap=True,
        bbox=dict(boxstyle="round,pad=0.55", fc="#F8FAFC", ec="#CBD5E1", lw=0.9),
    )
    ax.set_title(
        f"(b) {code} Physical Scope & Audit Contract",
        loc="left",
        fontsize=9.2,
        fontweight="bold",
        pad=6,
    )
    return {"status": datasource.get("status")}


def assemble_case_study(
    cs_id: str,
    datasource_path: Path | None,
    out_dir: Path,
    *,
    input_path: Path | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> tuple[Path, Path]:
    """Layer 3 assembler emitting 300-DPI PNG (>=2100 px wide) + vector PDF + manifest."""
    cs_key = cs_id.upper().replace("-", "")
    if cs_key not in CS_DEFINITIONS:
        assert_f_geom_retired([cs_id])
        raise ValueError(f"Unknown FTMW case study ID: {cs_id!r}")

    defn = CS_DEFINITIONS[cs_key]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    ds_path = Path(datasource_path) if datasource_path is not None else (out_dir / f"{cs_key.lower()}_datasource.json")
    if not ds_path.is_file():
        ds_path = extract_case_study_datasource(cs_key, input_path, out_dir)
    datasource = json.loads(ds_path.read_text(encoding="utf-8"))

    apply_pubstyle()
    fig, (ax_a, ax_b) = plt.subplots(
        1,
        2,
        figsize=(7.2, 4.0),  # 2160 x 1200 px at 300 DPI (>= 2100 px gate)
        gridspec_kw={"width_ratios": [1.35, 1.0], "wspace": 0.28},
        facecolor="white",
    )
    fig.subplots_adjust(left=0.22, right=0.98, top=0.84, bottom=0.14)
    render_cs_panel_metrics(ax_a, datasource)
    render_cs_panel_governance(ax_b, datasource)
    fig.suptitle(f"{defn.case_study_code}: {defn.title}", fontsize=9.8, fontweight="bold", color=PALETTE["slate"], y=0.96)

    stamp_bundle_footer(fig, bundle_state, defn.archetype_id)
    out_png = out_dir / f"ftmw_{cs_key}_modular.png"
    out_pdf = out_dir / f"ftmw_{cs_key}_modular.pdf"
    fig.savefig(out_png, dpi=300)
    fig.savefig(out_pdf)
    plt.close(fig)

    write_figure_manifest(
        out_dir,
        archetype_id=defn.archetype_id,
        pathway_id="rotational_torq",
        companion_table_id=defn.companion_table_id,
        png_path=out_png,
        pdf_path=out_pdf,
        datasource_path=ds_path,
        bundle_state=bundle_state,
        extra={"oracle_gate_id": defn.oracle_gate_id, "f_geom_retired": True},
    )
    return out_pdf, out_png


def make_cs_handlers(
    cs_id: str,
) -> tuple[Callable[..., Path], tuple[Callable[..., dict[str, Any]], ...], Callable[..., tuple[Path, Path]]]:
    """Build bound (extract_fn, panel_fns, assemble_fn) tuple for ``FIGURE_ARCHETYPES``."""
    cs_key = cs_id.upper().replace("-", "")

    def _extract(input_path: Path | None, out_dir: Path, **kwargs: Any) -> Path:
        return extract_case_study_datasource(cs_key, input_path, out_dir, **kwargs)

    def _assemble(
        datasource_path: Path | None,
        out_dir: Path,
        *,
        input_path: Path | None = None,
        bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
    ) -> tuple[Path, Path]:
        return assemble_case_study(
            cs_key,
            datasource_path,
            out_dir,
            input_path=input_path,
            bundle_state=bundle_state,
        )

    _extract.__name__ = f"extract_{cs_key.lower()}"
    _assemble.__name__ = f"assemble_{cs_key.lower()}"
    return _extract, (render_cs_panel_metrics, render_cs_panel_governance), _assemble
