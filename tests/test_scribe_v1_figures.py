"""Real non-mock verification suite for CoChem-SCRIBE v1.0 modular figures & companions.

Enforces R1, R5–R10, R16, OWN-118, CONTRA-01, W2-AUDIT polish fixes,
GATE-MEASURED-WALLTIME-ONLY, GATE-NO-COORDINATE-GUESSING, PRE_PUBLICATION_PRE_SPECTRA,
and CS-01..CS-09 FTMW auto-detection (retiring legacy F_GEOM) using authentic staged
JSON datasources with ZERO mocks, ZERO synthetic coordinates, and ZERO amnesty.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from cochem_scribe.companions import (
    PHYSICAL_CONSTANTS,
    generate_presentation_guide,
    generate_provenance_ledger,
)
from cochem_scribe.figures import (
    FIGURE_ARCHETYPES,
    RETIRED_ARCHETYPES,
    BundleState,
    assert_f_geom_retired,
    detect_ftmw_case_studies,
    get_archetype,
    list_archetypes,
)
from cochem_scribe.figures._common import FORBIDDEN_INTERNAL_SPEC_PHRASES
from cochem_scribe.figures.ftmw import assemble_l1_l7_fig1, assemble_l1_l7_fig3
from cochem_scribe.figures.ftmw.case_studies import CS_ORDER, assemble_case_study
from cochem_scribe.figures.keratin import (
    assemble_keratin_f2,
    assemble_keratin_f4,
    assemble_keratin_fig02a,
    keratin_f1_authentic,
)
from cochem_scribe.figures.vdw import (
    assemble_f1,
    assemble_f2,
    assemble_f3a,
    assemble_f3b,
    assemble_f3c,
    assemble_f4,
    assemble_f5,
    assemble_f6,
    assemble_f7,
    assemble_f8,
    assemble_f9,
    assemble_fs1,
    assemble_fs2,
    assemble_fs3,
    panel_f4_a_3d,
    panel_f5_a_3d,
    verify_and_extract_f6_f7,
    verify_and_extract_nbo7_authentic,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
STAGING_ROOT = Path(
    os.environ.get(
        "COCHEM_SCRIBE_STAGING_DIR",
        r"G:\My Drive\CoChem_Pipeline\lanes\gemini_web\oracle_scribe_redesign_staging_20261126",
    )
)

EXPECTED_ARCHETYPE_IDS: tuple[str, ...] = (
    "F1",
    "F2",
    "F3A",
    "F3B",
    "F3C",
    "F4",
    "F5",
    "F6",
    "F7",
    "F8",
    "F9",
    "F_S1",
    "F_S2",
    "F_S3",
    "L1_FIG1",
    "L1_FIG3",
    "CS01",
    "CS02",
    "CS03",
    "CS04",
    "CS05",
    "CS06",
    "CS07",
    "CS08",
    "CS09",
    "KER_F1",
    "KER_FIG02A",
    "KER_F2",
    "KER_F4",
)


def _ensure_pubstyle_available() -> None:
    """Ensure canonical pubstyle is importable during standalone pre-merge test runs."""
    try:
        if importlib.util.find_spec("cochem_scribe.style.pubstyle") is not None:
            return
    except ModuleNotFoundError:
        pass
    if importlib.util.find_spec("pubstyle") is not None:
        return
    staged_pubstyle_dir = STAGING_ROOT / "scribe_v1_W4B2_F3A_F3B_DistAngle"
    if (staged_pubstyle_dir / "pubstyle.py").is_file():
        s = str(staged_pubstyle_dir)
        if s not in sys.path:
            sys.path.append(s)


def _assert_pub_png_and_pdf(png_path: Path, pdf_path: Path, *, min_width_px: int = 2100) -> tuple[int, int]:
    assert png_path.is_file(), f"Missing PNG output: {png_path}"
    assert pdf_path.is_file(), f"Missing PDF output: {pdf_path}"
    assert pdf_path.read_bytes().startswith(b"%PDF-"), f"Invalid PDF header in {pdf_path}"
    with Image.open(png_path) as im:
        w, h = im.size
    assert w >= min_width_px, f"PNG width {w} px < {min_width_px} px (300 DPI gate) for {png_path.name}"
    assert h >= 600, f"Unexpectedly short PNG height {h} px for {png_path.name}"

    # Verify zero leaked mockup markers in generated binary artifacts
    gate_path = Path(__file__).resolve().parent / "test_zero_mock_and_no_sim_gate.py"
    gate_spec = importlib.util.spec_from_file_location("_scribe_zero_mock_gate", gate_path)
    assert gate_spec is not None and gate_spec.loader is not None
    gate_mod = importlib.util.module_from_spec(gate_spec)
    gate_spec.loader.exec_module(gate_mod)
    scan_mockup_bytes = gate_mod.scan_mockup_bytes

    assert scan_mockup_bytes(png_path.read_bytes(), png_path.name) == []
    assert scan_mockup_bytes(pdf_path.read_bytes(), pdf_path.name) == []
    return w, h


# ---------------------------------------------------------------------------
# 1. Registry Completeness, R9 F_GEOM Retirement & CONTRA-01 Hygiene
# ---------------------------------------------------------------------------


def test_registry_completeness_and_f_geom_retirement() -> None:
    assert tuple(FIGURE_ARCHETYPES.keys()) == EXPECTED_ARCHETYPE_IDS
    assert len(FIGURE_ARCHETYPES) == 29
    assert "F_GEOM" not in FIGURE_ARCHETYPES
    assert "F_GEOM" in RETIRED_ARCHETYPES

    for aid in EXPECTED_ARCHETYPE_IDS:
        entry = get_archetype(aid)
        extract_fn, panel_fns, assemble_fn, pathway_id, companion_table_id = entry
        assert callable(extract_fn), f"{aid} extract_fn not callable"
        assert isinstance(panel_fns, tuple) and len(panel_fns) >= 1
        assert all(callable(p) for p in panel_fns), f"{aid} has non-callable panel_fn"
        assert callable(assemble_fn), f"{aid} assemble_fn not callable"
        assert pathway_id in {"vdw_topos", "rotational_torq", "keratin_cure"}
        assert isinstance(companion_table_id, str) and len(companion_table_id) >= 2

    assert len(list_archetypes("vdw_topos")) == 14
    assert len(list_archetypes("rotational_torq")) == 11
    assert len(list_archetypes("keratin_cure")) == 4

    with pytest.raises(ValueError, match="retired"):
        get_archetype("F_GEOM")
    with pytest.raises(ValueError, match="RETIRED"):
        assert_f_geom_retired(["F1", "F_GEOM"])


def test_zero_hardcoded_drive_paths_and_zero_cr_bytes_in_owned_src() -> None:
    hardcoded_re = re.compile(r"G:\\\\My Drive|G:/My Drive|D:\\\\_orca_jobs|D:/_orca_jobs|/working_dir/", re.I)
    owned_dirs = [
        REPO_ROOT / "src" / "cochem_scribe" / "figures",
        REPO_ROOT / "src" / "cochem_scribe" / "companions",
    ]
    py_files: list[Path] = []
    for d in owned_dirs:
        py_files.extend(sorted(d.rglob("*.py")))
    py_files.append(Path(__file__).resolve())

    assert len(py_files) >= 65
    for py_path in py_files:
        raw = py_path.read_bytes()
        assert b"\r" not in raw, f"CR byte found in {py_path}"
        if py_path != Path(__file__).resolve():
            text = raw.decode("utf-8")
            match = hardcoded_re.search(text)
            assert match is None, f"CONTRA-01 hardcoded path {match.group(0)!r} in {py_path}"


# ---------------------------------------------------------------------------
# 2. CS-01..CS-09 FTMW Auto-Detector Trigger Matrix (R9)
# ---------------------------------------------------------------------------


def test_cs01_through_cs09_auto_detector_triggers_and_zero_f_geom() -> None:
    cases: list[tuple[str, dict[str, object]]] = [
        ("CS01", {"n_14N": 1}),
        ("CS02", {"has_double_well_tunneling": True, "coriolis_coupling_mhz": 42.5}),
        ("CS03", {"n_isotopologues": 3, "has_deuterium_isotopologue": True}),
        ("CS04", {"has_threefold_rotor": True, "v3_cm1": 195.18}),
        ("CS05", {"n_14N": 2}),
        ("CS06", {"n_33S": 1}),
        ("CS07", {"antiparallel_hbonds": 2, "d_DA_angstrom": 2.70, "d_HA_angstrom": 1.72, "angle_DHA_deg": 175.0}),
        ("CS08", {"has_stark_measurements": True, "is_double_hybrid_or_mp2_dipole": True}),
        ("CS09", {"omega_min_cm1": 32.0, "n_modes_below_65_cm1": 3}),
    ]

    for expected_cs, profile in cases:
        res = detect_ftmw_case_studies(profile)
        assert res["f_geom_emitted"] is False
        assert "F_GEOM" not in res["triggered_ids"]
        assert expected_cs in res["triggered_ids"], f"{expected_cs} failed to trigger for {profile}"
        assert res["evaluations"][expected_cs]["triggered"] is True
        assert len(res["evaluations"][expected_cs]["reasons"]) >= 1

    # Negative check: high-barrier rigid closed-shell hydrocarbon triggers none
    neg = detect_ftmw_case_studies(
        {
            "n_14N": 0,
            "n_33S": 0,
            "v3_cm1": 1650.0,
            "has_threefold_rotor": True,
            "omega_min_cm1": 210.0,
            "antiparallel_hbonds": 0,
        }
    )
    assert neg["triggered_ids"] == []
    assert neg["f_geom_emitted"] is False
    assert set(neg["evaluations"].keys()) == set(CS_ORDER)

    # CS09 Tier-3 H2 rotor override (< 400 cm^-1)
    h2_res = detect_ftmw_case_studies({"has_h2_rotor": True, "omega_min_cm1": 280.0})
    assert "CS09" in h2_res["triggered_ids"]


# ---------------------------------------------------------------------------
# 3. F7 GATE-MEASURED-WALLTIME-ONLY Enforcement
# ---------------------------------------------------------------------------


INTERNAL_SPEC_CODE_RE = re.compile(
    r"\b(OWN-\d+|R[1-9]|R1[0-6]|CONTRA-01|W2-AUDIT|GATE-[A-Z-]+)\b|CoChem-ORACLE AUDIT FAIL"
)


def test_f7_real_orca_walltime_parser_pending_and_rejects_fabricated(tmp_path: Path) -> None:
    # 1. Confirm hardcoded literal walltime dictionary has been completely removed
    assert not hasattr(verify_and_extract_f6_f7, "MEASURED_QM_PER_ISOMER_WALL_S")

    # 2. Real ORCA TOTAL RUN TIME log parser (with and without msec)
    orca_log_1 = tmp_path / "iso00_r2scan3c.out"
    orca_log_1.write_text(
        "Program Version 6.1.1 - RELEASE\n"
        "TOTAL RUN TIME: 0 days 0 hours 1 minutes 17 seconds 200 msec\n"
        "****ORCA TERMINATED NORMALLY****\n",
        encoding="utf-8",
        newline="\n",
    )
    orca_log_2 = tmp_path / "iso01_r2scan3c.out"
    orca_log_2.write_text(
        "Program Version 6.1.1 - RELEASE\n"
        "TOTAL RUN TIME: 0 days 0 hours 4 minutes 12 seconds\n"
        "****ORCA TERMINATED NORMALLY****\n",
        encoding="utf-8",
        newline="\n",
    )
    incomplete_log = tmp_path / "incomplete.out"
    incomplete_log.write_text("SCF NOT CONVERGED\n", encoding="utf-8", newline="\n")

    assert verify_and_extract_f6_f7.parse_orca_total_run_time_seconds(orca_log_1) == pytest.approx(77.2)
    assert verify_and_extract_f6_f7.parse_orca_total_run_time_seconds(orca_log_2) == pytest.approx(252.0)
    assert verify_and_extract_f6_f7.parse_orca_total_run_time_seconds(incomplete_log) is None
    assert verify_and_extract_f6_f7.parse_orca_total_run_time_seconds(tmp_path / "missing.out") is None

    # 3. Manifest parsing from real ORCA logs vs missing logs -> explicit PENDING
    manifest = {
        "levels": {
            "r2SCAN-3c": {
                "orca_logs": [str(orca_log_1), str(orca_log_2)],
                "hardware_tag": "ORCA CPU",
            },
            "DLPNO-CBS": {
                "orca_logs": [str(tmp_path / "missing_dlpno.out")],
                "hardware_tag": "ORCA CPU (6-leg CP)",
            },
        }
    }
    parsed = verify_and_extract_f6_f7.parse_walltime_from_manifest(manifest, n_isomers=2)
    assert parsed["r2SCAN-3c"]["status"] == "MEASURED"
    assert parsed["r2SCAN-3c"]["is_measured"] is True
    assert parsed["r2SCAN-3c"]["wall_time_s"] == pytest.approx((77.2 + 252.0) / 2.0)
    assert parsed["r2SCAN-3c"]["campaign_min"] == pytest.approx((77.2 + 252.0) / 60.0)
    assert parsed["DLPNO-CBS"]["status"] == "PENDING"
    assert parsed["DLPNO-CBS"]["wall_time_s"] is None
    assert parsed["DLPNO-CBS"]["is_measured"] is False

    # 4. Gate accepts genuinely parsed measured rows and fails closed on fabricated per-leg formulas & CPU-eq
    measured_valid = [parsed["r2SCAN-3c"]]
    verify_and_extract_f6_f7.assert_measured_walltime_only(measured_valid)

    f67_ds = json.loads((STAGING_ROOT / "scribe_v1_W1D_F6_F7" / "f6_f7_datasource.json").read_text(encoding="utf-8"))
    fabricated_per_leg = [e for e in f67_ds["f7_b_measured_walltime"] if "273.5 s/leg x 6" in str(e.get("provenance", ""))]
    rejected_staged = list(f67_ds["f7_b_rejected_synthetic_audit"])
    assert len(fabricated_per_leg) == 1
    assert len(rejected_staged) == 1

    kept, rejected = verify_and_extract_f6_f7.enforce_measured_walltime_only(
        measured_valid + fabricated_per_leg + rejected_staged + [parsed["DLPNO-CBS"]]
    )
    assert len(kept) == 1
    assert len(rejected) == 3

    with pytest.raises(ValueError, match="Measured-walltime-only"):
        verify_and_extract_f6_f7.assert_measured_walltime_only(measured_valid + fabricated_per_leg)
    with pytest.raises(ValueError, match="Measured-walltime-only"):
        verify_and_extract_f6_f7.assert_measured_walltime_only(measured_valid + rejected_staged)
    with pytest.raises(ValueError, match="Measured-walltime-only"):
        verify_and_extract_f6_f7.assert_measured_walltime_only(measured_valid + [parsed["DLPNO-CBS"]])


    # 5. Mode C fails closed without 64-hex digest or explicit measured campaign_min/total_wall_s
    mode_c_bad = {
        "levels": {
            "revDSD": {
                "status": "MEASURED",
                "is_measured": True,
                "wall_time_s": 753.8,
                "hardware_tag": "ORCA CPU",
                "provenance": "unhashed claim",
            },
            "r2SCAN-3c": {
                "status": "MEASURED",
                "is_measured": True,
                "wall_time_s": 77.2,
                "source_sha256": "a" * 64,
                "hardware_tag": "ORCA CPU",
                "provenance": "missing campaign_min total",
            },
        }
    }
    parsed_bad = verify_and_extract_f6_f7.parse_walltime_from_manifest(mode_c_bad, n_isomers=8)
    assert parsed_bad["revDSD"]["status"] == "PENDING"
    assert parsed_bad["r2SCAN-3c"]["status"] == "PENDING"

    # 6. Panel F7(a) fail-closed gate demotes stale Drive JSON unverified/per-leg points to PENDING
    import matplotlib.pyplot as plt

    from cochem_scribe.figures._common import load_pubstyle
    from cochem_scribe.figures.vdw import panel_f7_a_pareto

    fig_chk, ax_chk = plt.subplots(figsize=(6, 4))
    res_stale_a = panel_f7_a_pareto.draw_panel(ax_chk, f67_ds, load_pubstyle())
    rendered_a_texts = " ".join(t.get_text() for t in ax_chk.texts)
    plt.close(fig_chk)
    assert "DLPNO-CBS" not in res_stale_a["pareto_keys"]
    assert "DLPNO-CBS" in res_stale_a["pending_keys"]
    assert "1641s" not in rendered_a_texts
    assert "s/leg x" not in rendered_a_texts
    assert "ref. floor" not in rendered_a_texts


# ---------------------------------------------------------------------------
# 4. W2-AUDIT Polish Fixes on F4 & F5 (Subtitle Hygiene + Notch-Free 3D VdW Shell)
# ---------------------------------------------------------------------------


def test_w2_audit_f4_f5_notch_removal_and_clean_subtitles(tmp_path: Path) -> None:
    _ensure_pubstyle_available()
    ds_path = STAGING_ROOT / "scribe_v1_W1C_F4_F5" / "f4_f5_datasource.json"
    preview_dir = STAGING_ROOT / "03_Current_vdW_Figures_Tables_and_Student_Audit_Designs" / "figure_previews_png"
    assert ds_path.is_file(), f"Staged datasource missing: {ds_path}"
    f4_raw = preview_dir / "hcooh-hsh_F4_nbo_overlap.png"
    f5_raw = preview_dir / "hcooh-hsh_F5_interaction_topology.png"
    assert f4_raw.is_file() and f5_raw.is_file()

    # 1. Verify notch-free soft-feathered VdW shell reconstruction (pure SciPy, zero white cutout)
    img_f4 = panel_f4_a_3d.prepare_clean_f4_3d_image(f4_raw)
    img_f5 = panel_f5_a_3d.prepare_clean_f5_3d_image(f5_raw)
    # Check interior of formerly-notched bottom box (offset by pad_t=95/125, pad_l=22)
    f4_bot_patch = img_f4[95 + 500 : 95 + 600, 22 + 260 : 22 + 490]
    f5_bot_patch = img_f5[125 + 460 : 125 + 550, 22 + 270 : 22 + 470]
    assert float(f4_bot_patch.mean()) < 252.0, "F4 bottom VdW shell patch collapsed to pure white notch"
    assert float(f5_bot_patch.mean()) < 252.0, "F5 bottom VdW shell patch collapsed to pure white notch"
    # Verify smooth horizontal continuity (no harsh rectangular border cliff)
    assert float(np.abs(np.diff(f4_bot_patch.astype(float), axis=1)).max()) < 25.0
    assert float(np.abs(np.diff(f5_bot_patch.astype(float), axis=1)).max()) < 25.0

    # 2. Enforce authentic unmodified raw_3d_png for PUBLICATION_READY (refuse legacy retouch)
    with pytest.raises(ValueError, match="PUBLICATION_READY"):
        assemble_f4.assemble(
            preview_dir,
            tmp_path / "fail_pub",
            datasource=ds_path,
            bundle_state=BundleState.PUBLICATION_READY,
        )
    with pytest.raises(ValueError, match="PUBLICATION_READY"):
        assemble_f5.assemble(
            preview_dir,
            tmp_path / "fail_pub_f5",
            datasource=ds_path,
            bundle_state=BundleState.PUBLICATION_READY,
            allow_preview_retouch=True,
        )

    # Assemble real F4 (unmodified raw_3d_png -> image_retouched=False) & F5 (explicit preview retouch -> image_retouched=True)
    pdf_f4, png_f4 = assemble_f4.assemble(
        preview_dir,
        tmp_path,
        datasource=ds_path,
        raw_3d_png=f4_raw,
        bundle_state=BundleState.PUBLICATION_READY,
    )
    pdf_f5, png_f5 = assemble_f5.assemble(
        preview_dir,
        tmp_path,
        datasource=ds_path,
        bundle_state=BundleState.AWAITING_HUMAN_VERIFICATION,
        allow_preview_retouch=True,
    )
    _assert_pub_png_and_pdf(png_f4, pdf_f4, min_width_px=2100)
    _assert_pub_png_and_pdf(png_f5, pdf_f5, min_width_px=2100)

    m4 = json.loads((tmp_path / "f4_manifest.json").read_text(encoding="utf-8"))
    m5 = json.loads((tmp_path / "f5_manifest.json").read_text(encoding="utf-8"))
    assert m4["bundle_state"] == "PUBLICATION_READY"
    assert m4["image_retouched"] is False
    assert m5["bundle_state"] == "AWAITING_HUMAN_VERIFICATION"
    assert m5["image_retouched"] is True
    assert m4["width_ratios"] == [2.0, 1.0, 1.0]
    assert m5["width_ratios"] == [2.0, 1.0, 1.0]
    for title in m4["panel_titles"] + m5["panel_titles"]:
        for bad_phrase in FORBIDDEN_INTERNAL_SPEC_PHRASES:
            assert bad_phrase.lower() not in title.lower(), f"Leaked spec phrase {bad_phrase!r} in title {title!r}"

    # 3. Verify authentic native NBO 7 verifier returns honest PENDING_NATIVE_NBO7 when absent
    nbo_pending = verify_and_extract_nbo7_authentic.parse_native_nbo7_output(None)
    assert nbo_pending["status"] == "PENDING_NATIVE_NBO7"
    assert nbo_pending["nbo7_verified"] is False


# ---------------------------------------------------------------------------
# 5. Real 300-DPI PNG (>=2100 px) + Vector PDF Rendering Against Staged Datasources
# ---------------------------------------------------------------------------


def test_real_render_vdw_f1_f2_f3abc_f6_f7_f8_f9_fs1_fs2_fs3(tmp_path: Path) -> None:
    _ensure_pubstyle_available()

    # F1 & F2
    f12_ds = STAGING_ROOT / "scribe_v1_W1B_F1_F2" / "f1_f2_datasource.json"
    pdf_f1, png_f1 = assemble_f1.assemble_f1(None, tmp_path / "f1", datasource_path=f12_ds)
    _assert_pub_png_and_pdf(png_f1, pdf_f1)
    pdf_f2, png_f2 = assemble_f2.assemble_f2(None, tmp_path / "f2", datasource_path=f12_ds)
    _assert_pub_png_and_pdf(png_f2, pdf_f2)

    # F3A & F3B (adaptive 5-deg COM PES)
    f3_com_ds = STAGING_ROOT / "scribe_v1_W4B2_F3A_F3B_DistAngle" / "f3_com_datasource.json"
    pdf_f3a, png_f3a = assemble_f3a.assemble_f3a(f3_com_ds, tmp_path / "f3a")
    _assert_pub_png_and_pdf(png_f3a, pdf_f3a)
    pdf_f3b, png_f3b = assemble_f3b.assemble_f3b(f3_com_ds, tmp_path / "f3b")
    _assert_pub_png_and_pdf(png_f3b, pdf_f3b)

    # F3C (Angle-vs-Angle PES)
    f3c_ds = STAGING_ROOT / "scribe_v1_W4B2_F3C_AngleAngle" / "f3c_angles_datasource.json"
    pdf_f3c, png_f3c = assemble_f3c.assemble_f3c(f3c_ds, tmp_path / "f3c")
    _assert_pub_png_and_pdf(png_f3c, pdf_f3c)

    # F6 & F7 (Regenerate clean F6/F7 datasource via extract_f6_f7_datasource from real CSVs — zero stale JSON)
    import shutil

    import matplotlib.pyplot as plt

    from cochem_scribe.figures._common import load_pubstyle
    from cochem_scribe.figures.vdw import panel_f7_a_pareto, panel_f7_b_walltime

    f67_ds = STAGING_ROOT / "scribe_v1_W1D_F6_F7" / "f6_f7_datasource.json"
    res_f6 = assemble_f6.assemble_f6(None, tmp_path / "f6", datasource_path=f67_ds)
    _assert_pub_png_and_pdf(res_f6["png"], res_f6["pdf"])

    f7_real_in = tmp_path / "f7_real_inputs"
    f7_real_in.mkdir(parents=True, exist_ok=True)
    sample_tables_dir = STAGING_ROOT / "03_Current_vdW_Figures_Tables_and_Student_Audit_Designs" / "tables_and_ledger" / "sample_tables"
    for fname in (
        "hcooh-hsh_T1A_rel_energetics.csv",
        "hcooh-hsh_T2A_rotational_constants.csv",
        "hcooh-hsh_T_STAT_mlff_benchmark.csv",
    ):
        shutil.copy2(sample_tables_dir / fname, f7_real_in / fname)
    real_mlff_csv = Path(os.environ.get("COCHEM_REAL_MLFF_CSV", r"D:\_orca_jobs\hcooh-hsh\method_comparison\mlff_benchmark_full.csv"))
    assert real_mlff_csv.is_file(), f"Authentic mlff_benchmark_full.csv missing at {real_mlff_csv}"
    shutil.copy2(real_mlff_csv, f7_real_in / "mlff_benchmark_full.csv")

    f7_out_dir = tmp_path / "f7"
    regen_ds = verify_and_extract_f6_f7.extract_f6_f7_datasource(f7_real_in, f7_out_dir)
    regen_ds_path = f7_out_dir / "f6_f7_datasource.json"
    assert regen_ds_path.is_file()
    res_f7 = assemble_f7.assemble_f7(None, f7_out_dir, datasource_path=regen_ds_path)
    _assert_pub_png_and_pdf(res_f7["png"], res_f7["pdf"])
    m7 = json.loads(res_f7["manifest"].read_text(encoding="utf-8"))
    assert m7["measured_walltime_only"] is True
    assert m7["measured_bars"] >= 1
    assert m7["pending_bars"] >= 1

    # Verify zero fabricated/per-leg markers in BOTH F7 panels rendered from regenerated datasource
    fig_f7_chk, (ax_f7a, ax_f7b) = plt.subplots(1, 2, figsize=(10, 4))
    ps = load_pubstyle()
    meta_a = panel_f7_a_pareto.draw_panel(ax_f7a, regen_ds, ps)
    panel_f7_b_walltime.draw_panel(ax_f7b, regen_ds, ps)
    panel_texts = " ".join(t.get_text() for ax_i in (ax_f7a, ax_f7b) for t in ax_i.texts)
    plt.close(fig_f7_chk)
    assert "DLPNO-CBS" not in meta_a["pareto_keys"]
    assert "DLPNO-CBS" in meta_a["pending_keys"]
    assert "s/leg x" not in panel_texts
    assert "1641s" not in panel_texts
    assert "ref. floor" not in panel_texts

    # F8 (PRE_PUBLICATION_PRE_SPECTRA tag)
    f8_ds = STAGING_ROOT / "scribe_v1_W3B_F3_F8" / "f3_f8_datasource.json"
    pdf_f8, png_f8 = assemble_f8.assemble_f8(f8_ds, tmp_path / "f8")
    _assert_pub_png_and_pdf(png_f8, pdf_f8)
    m8 = json.loads((tmp_path / "f8" / "f8_manifest.json").read_text(encoding="utf-8"))
    assert m8["publication_stage_tag"] == "PRE_PUBLICATION_PRE_SPECTRA"
    assert "PRE" in str(m8["stage_tag_rendered"]).upper()

    # F9, F_S1, F_S2, F_S3
    ext_ds = STAGING_ROOT / "scribe_v1_W3C_F9_FS1_FS2_FS3" / "vdw_extended_datasource.json"
    for mod, sub in (
        (assemble_f9, "f9"),
        (assemble_fs1, "fs1"),
        (assemble_fs2, "fs2"),
        (assemble_fs3, "fs3"),
    ):
        pdf_p, png_p = mod.assemble(None, tmp_path / sub, datasource=ext_ds)
        _assert_pub_png_and_pdf(png_p, pdf_p)


def test_real_render_ftmw_l1l7_and_case_studies(tmp_path: Path) -> None:
    l1_ds = STAGING_ROOT / "scribe_v1_W3E_L1L7_and_MasterRunner" / "l1_l7_datasource.json"
    png1, pdf1 = assemble_l1_l7_fig1.assemble_fig1(None, tmp_path / "l1_fig1", datasource=l1_ds)
    _assert_pub_png_and_pdf(png1, pdf1)
    png3, pdf3 = assemble_l1_l7_fig3.assemble_fig3(None, tmp_path / "l1_fig3", datasource=l1_ds)
    _assert_pub_png_and_pdf(png3, pdf3)

    # Real CS05 (CO2...N2O dual-14N) and CS07 ((HCOOH)2 DPT)
    cs05_in = STAGING_ROOT / "CS05_Dual14N_HFS_CO2_N2O" / "cs05_co2_n2o_summary.json"
    pdf_cs05, png_cs05 = assemble_case_study("CS05", None, tmp_path / "cs05", input_path=cs05_in)
    _assert_pub_png_and_pdf(png_cs05, pdf_cs05)
    m_cs05 = json.loads((tmp_path / "cs05" / "cs05_manifest.json").read_text(encoding="utf-8"))
    assert m_cs05["f_geom_retired"] is True

    cs07_in = (
        STAGING_ROOT
        / "cs07_dpt_tunneling_benchmark_20261129"
        / "T02_dpt_solver_and_scribe"
        / "cs07_scribe_autoroute_manifest.json"
    )
    pdf_cs07, png_cs07 = assemble_case_study("CS07", None, tmp_path / "cs07", input_path=cs07_in)
    _assert_pub_png_and_pdf(png_cs07, pdf_cs07)

    # Verify zero internal spec codes rendered on FTMW figure panels & legends
    import matplotlib.pyplot as plt

    from cochem_scribe.figures.ftmw import panel_l1l7_fig1_a_rmsd, panel_l1l7_fig1_c_pareto
    from cochem_scribe.figures.ftmw.case_studies import render_cs_panel_governance

    l1_obj = json.loads(l1_ds.read_text(encoding="utf-8"))
    cs05_ds_obj = json.loads((tmp_path / "cs05" / "cs05_datasource.json").read_text(encoding="utf-8"))
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(12, 4))
    panel_l1l7_fig1_a_rmsd.draw_panel(ax1, l1_obj)
    panel_l1l7_fig1_c_pareto.draw_panel(ax2, l1_obj)
    render_cs_panel_governance(ax3, cs05_ds_obj)
    for ax in (ax1, ax2, ax3):
        texts = [ax.get_title(), ax.get_xlabel(), ax.get_ylabel()]
        texts.extend(t.get_text() for t in ax.texts)
        leg = ax.get_legend()
        if leg is not None:
            texts.extend(t.get_text() for t in leg.get_texts())
        for txt in texts:
            hit = INTERNAL_SPEC_CODE_RE.search(txt)
            assert hit is None, f"Leaked internal spec code {hit.group(0)!r} in rendered figure text {txt!r}"
    plt.close(fig)


def test_real_render_keratin_authentic_suite(tmp_path: Path) -> None:
    ker_ds = STAGING_ROOT / "scribe_v1_W4A_Keratin_Authentic" / "keratin_authentic_datasource.json"
    ker_f1_img = STAGING_ROOT / "scribe_v1_W3D_Keratin_Enamel" / "Keratin_F1_Interface_SCRIBE_pub.png"

    # GATE-NO-COORDINATE-GUESSING: refuse xyz without explicit --qm-indices
    with pytest.raises(ValueError, match="GATE-NO-COORDINATE-GUESSING"):
        keratin_f1_authentic.render_f1(
            xyz_path=tmp_path / "missing.xyz",
            qm_indices_spec=None,
            out_png=tmp_path / "f1_fail.png",
            out_pdf=tmp_path / "f1_fail.pdf",
        )

    # Authentic pre-rendered ONIOM F1 snapshot
    png_k1, pdf_k1 = keratin_f1_authentic.render_f1(
        raw_oniom_png=ker_f1_img,
        out_png=tmp_path / "ker_f1" / "Keratin_F1_Authentic.png",
        out_pdf=tmp_path / "ker_f1" / "Keratin_F1_Authentic.pdf",
    )
    _assert_pub_png_and_pdf(png_k1, pdf_k1)

    # Authentic Fig02A, F2, F4 from verified JSON datasource
    png_02a, pdf_02a = assemble_keratin_fig02a.build_fig02a(None, tmp_path / "ker_02a", datasource=ker_ds)
    _assert_pub_png_and_pdf(png_02a, pdf_02a)
    png_k2, pdf_k2 = assemble_keratin_f2.build_f2(None, tmp_path / "ker_f2", datasource=ker_ds)
    _assert_pub_png_and_pdf(png_k2, pdf_k2)
    png_k4, pdf_k4 = assemble_keratin_f4.build_f4(None, tmp_path / "ker_f4", datasource=ker_ds)
    _assert_pub_png_and_pdf(png_k4, pdf_k4)


# ---------------------------------------------------------------------------
# 6. Educational Companions: Provenance Ledger & Student Presentation Guide
# ---------------------------------------------------------------------------


def test_educational_companions_grounded_in_verified_datasources(tmp_path: Path) -> None:
    cs01_ds = {
        "schema": "cochem-scribe-ftmw-cs-datasource/1.0",
        "archetype_id": "CS01",
        "case_study_code": "CS-01",
        "physics_challenge": "14N EFG-to-chi rotation into PAS & centroid-subtracted HFS splitting",
        "oracle_gate_id": "GATE-HFS-CENTROID-MASKING",
        "metrics": {
            "completed_entries": [{"label": "Formamide-CO2 L3", "value": 12.4, "unit": "MHz"}],
            "pending_entries": ["Formamide-CO2 L6"],
        },
    }
    targets: list[tuple[str, Path | dict[str, object]]] = [
        ("F1", STAGING_ROOT / "scribe_v1_W1B_F1_F2" / "f1_f2_datasource.json"),
        ("F3A", STAGING_ROOT / "scribe_v1_W4B2_F3A_F3B_DistAngle" / "f3_com_datasource.json"),
        ("F7", STAGING_ROOT / "scribe_v1_W1D_F6_F7" / "f6_f7_datasource.json"),
        ("L1_FIG1", STAGING_ROOT / "scribe_v1_W3E_L1L7_and_MasterRunner" / "l1_l7_datasource.json"),
        ("CS01", cs01_ds),
        ("KER_F1", STAGING_ROOT / "scribe_v1_W4A_Keratin_Authentic" / "keratin_authentic_datasource.json"),
        ("KER_F4", STAGING_ROOT / "scribe_v1_W4A_Keratin_Authentic" / "keratin_authentic_datasource.json"),
    ]

    assert "HARTREE_TO_KCAL_MOL" in PHYSICAL_CONSTANTS
    for aid, ds_src in targets:
        ledger_md, ledger_file = generate_provenance_ledger(
            aid,
            ds_src,
            tmp_path,
            bundle_state=BundleState.AWAITING_HUMAN_VERIFICATION,
        )
        assert ledger_file is not None and ledger_file.is_file()
        assert b"\r" not in ledger_file.read_bytes()
        assert "sha256:" in ledger_md
        assert "627.509474" in ledger_md
        assert "AWAITING_HUMAN_VERIFICATION" in ledger_md
        assert "## 2. Number-by-Number Data Provenance Table" in ledger_md
        hit_l = INTERNAL_SPEC_CODE_RE.search(ledger_md)
        assert hit_l is None, f"Leaked internal spec code {hit_l.group(0)!r} in {aid} provenance ledger"

        guide_md, guide_file = generate_presentation_guide(
            aid,
            ds_src,
            tmp_path,
            bundle_state=BundleState.PUBLICATION_READY,
        )
        assert guide_file is not None and guide_file.is_file()
        assert b"\r" not in guide_file.read_bytes()
        assert "Visual Tour" in guide_md
        assert "Analogy Table" in guide_md
        assert "60-Second Spoken Colloquium Script" in guide_md
        assert "Anticipated Faculty & Audience Questions" in guide_md
        assert "PUBLICATION_READY" in guide_md
        hit_g = INTERNAL_SPEC_CODE_RE.search(guide_md)
        assert hit_g is None, f"Leaked internal spec code {hit_g.group(0)!r} in {aid} presentation guide"

    # Fail-closed defaults in presentation_guide.py (P2-h): missing reference_energy_level -> PENDING,
    # missing gate_no_circular_synthesis -> False
    f7_missing_ref_md, _ = generate_presentation_guide("F7", {"n_isomers": 8, "gates": {}}, None)
    assert "anchored to `PENDING`" in f7_missing_ref_md
    assert "anchored to `DLPNO-CCSD(T1)/CBS`" not in f7_missing_ref_md

    ker_missing_flag_md, _ = generate_presentation_guide("KER_F4", {"source_files_verified": {}}, None)
    assert "independent_experimental_mixtures_verified=False" in ker_missing_flag_md
