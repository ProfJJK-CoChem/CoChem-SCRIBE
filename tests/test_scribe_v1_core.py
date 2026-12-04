"""Zero-mock real-data tests for CoChem-SCRIBE v1.0 core: pubstyle, schema, ledger, verifier, plugins, CLI & archive."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from cochem_scribe import __version__
from cochem_scribe.cli import main as scribe_cli_main
from cochem_scribe.ledger import (
    LEDGER_COLUMNS,
    NARRATIVE_REQUIRED_COLUMNS,
    LedgerContractError,
    add_entry,
    assert_zero_provenance_clutter,
    build_verification_report,
    check_no_ax_table_in_source,
    get_entry,
    read_ledger,
    validate_ledger,
    verify_multiwfn_output,
    verify_nbo7_output,
    verify_orca_output,
    verify_pyscf_output,
)
from cochem_scribe.plugins import (
    PATHWAY_IDS,
    discover_figure_archetypes,
    discover_table_builders,
    list_plugins,
    resolve_pathway,
)
from cochem_scribe.schema import (
    ENERGY_RESULTS_COLUMNS,
    PUBLICATION_PACKAGE_SCHEMA,
    BundleState,
    BundleStatus,
    PublicationPackageManifest,
    check_energy_results,
    extract_byte_span_provenance,
    load_publication_manifest,
    read_energy_results,
    upsert_energy_results,
    verify_byte_span_provenance,
    write_publication_manifest,
)
from cochem_scribe.style import pubstyle as ps

REPO_ROOT = Path(__file__).resolve().parents[1]

VALID_ORCA_LOG = """\
                                 *****************
                                 * O   R   C   A *
                                 *****************
                         Program Version 6.1.1 - RELEASE

|  1> ! revDSD-PBEP86-D4 jun-cc-pV(T+d)Z DEFGRID3 TightOpt Freq
|  2> %mp2
|  3>   Density Relaxed
|  4> end

FINAL SINGLE POINT ENERGY      -588.624518392140

                       *** THE OPTIMIZATION HAS CONVERGED ***

MP2 RELAXED DENSITY selected for property evaluation.

-----------------------
VIBRATIONAL FREQUENCIES
-----------------------
   0:         0.00 cm**-1
   1:         0.00 cm**-1
   2:         0.00 cm**-1
   3:         0.00 cm**-1
   4:         0.00 cm**-1
   5:         0.00 cm**-1
   6:        42.18 cm**-1
   7:        88.45 cm**-1
   8:       165.30 cm**-1

-----------------------------
TOTAL RUN TIME: 0 days 0 hours 4 minutes 12 seconds
****ORCA TERMINATED NORMALLY****
"""


def _png_dimensions(png_bytes: bytes) -> tuple[int, int]:
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", png_bytes[16:24])
    return width, height


def test_version_and_legacy_root_scripts_archived() -> None:
    assert __version__ == "1.0.0"
    archived_names = [
        "cochem_scribe_archive.py",
        "cochem_scribe_compiler.py",
        "cochem_scribe_master.py",
        "cochem_scribe_web.py",
        "scribe_doc_manager.py",
        "scribe_figure_generator.py",
        "scribe_inference.py",
        "scribe_legacy_bundler.py",
        "scribe_orchestration.py",
        "scribe_payload_builder.py",
        "update_bp.py",
    ]
    for name in archived_names:
        assert not (REPO_ROOT / name).exists(), f"Legacy script still at repo root: {name}"
        assert (REPO_ROOT / "legacy_archive" / name).is_file(), f"Missing in legacy_archive/: {name}"

    amnesty = REPO_ROOT / ".anti_spoof_amnesty.json"
    assert amnesty.is_file()
    assert json.loads(amnesty.read_text(encoding="utf-8")) == []


def test_pubstyle_v1_profiles_export_and_zero_ax_table(tmp_path: Path) -> None:
    assert ps.SINGLE_COLUMN_IN == pytest.approx(3.35)
    assert ps.DOUBLE_COLUMN_IN == pytest.approx(7.0)
    assert ps.DPI == 300
    assert ps.STYLE_RC["mathtext.fontset"] == "stix"
    assert ps.STYLE_RC["axes.spines.top"] is False
    assert ps.STYLE_RC["axes.spines.right"] is False
    assert ps.STYLE_RC["pdf.fonttype"] == 42
    assert set(ps.JOURNAL_PROFILES.keys()) == {
        "ACS_JPC",
        "AIP_JCP",
        "RSC_PCCP",
        "JACS",
        "JCTC",
        "Nature",
        "JMS",
        "Poster_48x36",
        "Colloquium_16x9",
    }
    assert ps.get_journal_profile("nature").name == "Nature"
    assert ps.get_journal_profile("jctc").name == "JCTC"

    for prof_name in ps.JOURNAL_PROFILES:
        prof = ps.get_journal_profile(prof_name)
        ps.use(profile=prof_name)
        w, h = ps.figsize("double", aspect=0.5, profile=prof_name)
        assert w == pytest.approx(prof.double_column_in)
        assert h == pytest.approx(prof.double_column_in * 0.5)

    # Render a double-column ACS figure with exact 300 DPI PNG width == 2100 px + deterministic PDF + SVG
    fig, ax = ps.subplots("double", height=3.5, profile="ACS_JPC")
    ax.plot([0.0, 1.0, 2.0], [0.0, 2.33, 3.43], color=ps.OKABE_ITO["blue"], marker="o")
    ax.set_xlabel("Conformer rank")
    ax.set_ylabel(r"$\Delta E_e$ (kcal/mol)")

    out1 = ps.save_all(fig, tmp_path / "pub_test_1", tight=False, close=False)
    out2 = ps.save_all(fig, tmp_path / "pub_test_2", tight=False, close=True)

    assert set(out1.keys()) == {"pdf", "png", "svg"}
    assert out1["pdf"].read_bytes() == out2["pdf"].read_bytes(), "PDF export must be byte-deterministic"
    assert out1["pdf"].read_bytes()[:5] == b"%PDF-"
    assert "<svg" in out1["svg"].read_text(encoding="utf-8")
    w_px, h_px = _png_dimensions(out1["png"].read_bytes())
    assert w_px == 2100 and h_px == 1050

    # Verify R2/R3 prohibition of embedded Matplotlib ax.table
    fig_tbl, ax_tbl = ps.subplots("single")
    ax_tbl.plot([1, 2], [3, 4])
    ax_tbl.table(cellText=[["Iso-00", "0.00"]], colLabels=["Isomer", "dE"], loc="bottom")
    with pytest.raises(ValueError, match="ax.table"):
        ps.save(fig_tbl, tmp_path / "forbidden_table")
    plt.close(fig_tbl)

    ast_hits = check_no_ax_table_in_source("ax.table(cellText=[['a']])\n", filename="sample.py")
    assert len(ast_hits) == 1


def test_energy_results_19col_schema_and_bytespan_provenance(tmp_path: Path) -> None:
    assert len(ENERGY_RESULTS_COLUMNS) == 19

    # Real verified HCOOH-H2S revDSD row + PENDING DLPNO slot
    df = pd.DataFrame(
        [
            {
                "isomer": "isomer-00",
                "project": "hcooh-hsh",
                "level": ps.LEVELS["revdsd"],
                "E_e_Eh": -588.624518392140,
                "ZPE_Eh": 0.050421,
                "dE_e_kcal": 0.0,
                "dE_0_kcal": 0.0,
                "D_e_raw_kcal": 5.91,
                "D_e_CP_kcal": np.nan,
                "D_e_halfCP_kcal": np.nan,
                "A_e_MHz": 11333.51,
                "B_e_MHz": 2170.55,
                "C_e_MHz": 1844.68,
                "max_gradient_Eh_bohr": 0.000012,
                "softest_freq_cm1": 42.18,
                "n_imag": 0,
                "uncertainty_label": "+/-0.2-0.5 kcal/mol [E]",
                "provenance": "iso00_revdsd.out",
                "computed_on": "2026-11-29",
            }
        ]
    )
    csv_path = tmp_path / "energy_results.csv"
    upsert_energy_results(csv_path, df)
    first_bytes = csv_path.read_bytes()
    upsert_energy_results(csv_path, df)
    assert csv_path.read_bytes() == first_bytes, "upsert_energy_results must be byte-idempotent"

    loaded = read_energy_results(csv_path, strict=True)
    assert list(loaded.columns[:19]) == list(ENERGY_RESULTS_COLUMNS)
    assert np.isnan(loaded["D_e_CP_kcal"].iat[0])

    # Missing column must fail closed
    with pytest.raises(ps.SchemaError):
        check_energy_results(df.drop(columns=["n_imag"]), strict=False)

    # Byte-span provenance & BundleStatus manifest
    orca_log = tmp_path / "iso00_revdsd.out"
    orca_log.write_text(VALID_ORCA_LOG, encoding="utf-8", newline="\n")
    span = extract_byte_span_provenance(
        orca_log,
        r"FINAL SINGLE POINT ENERGY\s+(-?\d+\.\d+)",
        unit="Eh",
        target_artifact="T1A",
        target_cell="isomer-00:E_e_Eh",
    )
    assert span.extracted_value == "-588.624518392140"
    assert span.line_start == 11
    assert verify_byte_span_provenance(span, orca_log) is True

    # Tampering raw file must invalidate byte-span SHA-256 verification
    orca_log.write_text(VALID_ORCA_LOG.replace("-588.624518392140", "-588.999999999999"), encoding="utf-8", newline="\n")
    assert verify_byte_span_provenance(span, orca_log) is False

    manifest = PublicationPackageManifest(
        schema=PUBLICATION_PACKAGE_SCHEMA,
        campaign_slug="hcooh-hsh",
        pathway="vdw_topos",
        bundle_status=BundleStatus.AWAITING_HUMAN_VERIFICATION,
        provenance_spans=[span],
    )
    m_path = write_publication_manifest(manifest, tmp_path / "publication-manifest.json")
    reloaded = load_publication_manifest(m_path)
    assert reloaded.schema_id == "cochem-publication-package/1"
    assert reloaded.bundle_status == BundleStatus.AWAITING_HUMAN_VERIFICATION
    assert BundleState is BundleStatus
    assert {s.value for s in BundleStatus} == {
        "AWAITING_HUMAN_VERIFICATION",
        "VERIFIED_FOR_PI_SIGNOFF",
        "PUBLICATION_READY",
        "DRAFT_PENDING_DATA",
    }


def test_narrative_first_figure_ledger_and_pending_preservation(tmp_path: Path) -> None:
    ledger_csv = tmp_path / "figure_ledger.csv"
    fig_file = tmp_path / "F2_energy_ladder.pdf"
    fig_file.write_bytes(b"%PDF-1.4\n%%EOF\n")

    row = add_entry(
        fig_file,
        "F2",
        ledger_path=ledger_csv,
        title="HCOOH-H2S multi-level conformational energy ladder",
        study_role="main_text",
        scientific_claim="Global minimum isomer-00 lies 2.33 kcal/mol below isomer-01 at DLPNO-CCSD(T1)/CBS.",
        companion_table_id="T1A",
        kind="figure",
        level="DLPNO-CCSD(T1)/CBS",
        status="final",
        campaign_slug="hcooh-hsh",
    )
    assert row["study_role"] == "main_text"
    assert row["companion_table_id"] == "T1A"

    # PENDING entry preserves PENDING/NaN verbatim
    add_entry(
        tmp_path / "F8_pending.pdf",
        "F8",
        ledger_path=ledger_csv,
        title="Simulated CP-FTMW spectrum pending experiment",
        study_role="pre_publication_prediction",
        scientific_claim="Pre-spectra prediction for 2 K rotational survey; experimental lines PENDING.",
        companion_table_id="PENDING",
        kind="figure",
        status="PENDING",
        notes="NaN",
        campaign_slug="hcooh-hsh",
    )

    df = read_ledger(ledger_csv)
    assert list(df.columns) == LEDGER_COLUMNS
    for col in NARRATIVE_REQUIRED_COLUMNS:
        assert col in df.columns
    pend_row = get_entry("F8_pending.pdf", ledger_path=ledger_csv)
    assert pend_row is not None
    assert pend_row["status"] == "PENDING"
    assert pend_row["companion_table_id"] == "PENDING"
    assert pend_row["notes"] == "NaN"
    assert pend_row["sha256"] == "PENDING"

    audit = validate_ledger(ledger_csv)
    assert audit["passed"] is True
    assert audit["row_count"] == 2
    assert "F8_pending" in audit["pending_entries"]

    # Missing narrative fields must raise LedgerContractError
    with pytest.raises(LedgerContractError, match="scientific_claim"):
        add_entry(
            fig_file,
            "F9",
            ledger_path=ledger_csv,
            title="Missing claim",
            study_role="main_text",
            scientific_claim="",
            companion_table_id="T2A",
        )


def test_layer1_verifiers_orca_pyscf_multiwfn_nbo7_and_clutter_gate(tmp_path: Path) -> None:
    orca_ok = tmp_path / "ok.out"
    orca_ok.write_text(VALID_ORCA_LOG, encoding="utf-8", newline="\n")
    res_ok = verify_orca_output(
        orca_ok,
        expected_method="revDSD-PBEP86-D4",
        expected_basis="jun-cc-pV(T+d)Z",
        expected_grid="DEFGRID3",
        require_opt_converged=True,
        expected_imag_modes=0,
        require_relaxed_dipole=True,
    )
    assert res_ok.passed is True
    assert build_verification_report("hcooh-hsh", [res_ok])["overall_status"] == "PASS"

    # Negative ORCA checks
    bad_term = tmp_path / "bad_term.out"
    bad_term.write_text(VALID_ORCA_LOG.replace("****ORCA TERMINATED NORMALLY****", "ABORT"), encoding="utf-8")
    assert verify_orca_output(bad_term).passed is False

    bad_imag = tmp_path / "bad_imag.out"
    bad_imag.write_text(VALID_ORCA_LOG.replace("42.18 cm**-1", "-35.20 cm**-1"), encoding="utf-8")
    res_imag = verify_orca_output(bad_imag, expected_imag_modes=0)
    assert res_imag.passed is False
    assert "ORCA_IMAGINARY_MODES" in {g.gate_id for g in res_imag.gates if not g.passed}

    bad_dip = tmp_path / "bad_dip.out"
    bad_dip.write_text(
        VALID_ORCA_LOG.replace("Density Relaxed", "Density Unrelaxed").replace("MP2 RELAXED DENSITY", "UNRELAXED MP2 DENSITY"),
        encoding="utf-8",
    )
    res_dip = verify_orca_output(bad_dip, expected_method="revDSD-PBEP86-D4")
    assert res_dip.passed is False
    assert "ORCA_RELAXED_DIPOLE" in {g.gate_id for g in res_dip.gates if not g.passed}

    pyscf_log = tmp_path / "pyscf.log"
    pyscf_log.write_text("GPU4PySCF wB97X-V def2-TZVPP\nconverged SCF energy = -588.123456\n", encoding="utf-8")
    assert verify_pyscf_output(pyscf_log, expected_method="wB97X-V", expected_basis="def2-TZVPP").passed is True

    mw_log = tmp_path / "multiwfn.log"
    mw_log.write_text("Multiwfn Wavefunction Analyzer\nCP 12 Bond critical point rho=0.0190\n", encoding="utf-8")
    assert verify_multiwfn_output(mw_log).passed is True

    nbo_log = tmp_path / "nbo7.out"
    nbo_log.write_text("NBO 7.0 NATURAL BOND ORBITAL ANALYSIS\nSECOND ORDER PERTURBATION THEORY ANALYSIS\nNBO analysis completed\n", encoding="utf-8")
    assert verify_nbo7_output(nbo_log).passed is True

    with pytest.raises(ValueError, match="mapping.csv"):
        assert_zero_provenance_clutter("Table note referencing mapping.csv", label="T1A.tex")


def test_nine_pathway_plugin_registry_and_cli_discovery(capsys: pytest.CaptureFixture[str]) -> None:
    assert len(PATHWAY_IDS) == 9
    assert set(PATHWAY_IDS) == {
        "vdw_topos",
        "rotational_torq",
        "torsional_scan",
        "kinetics",
        "benchmark",
        "nmr_shift",
        "excited_lumos",
        "dynamics_pulse",
        "keratin_cure",
    }
    assert resolve_pathway("vdw").pathway_id == "vdw_topos"
    assert resolve_pathway("l1_l7").pathway_id == "rotational_torq"
    assert resolve_pathway("keratin_enamel").pathway_id == "keratin_cure"

    tbls = discover_table_builders()
    assert {"T1A", "T2A", "T3", "Table1_master", "Table3_challenge2"}.issubset(tbls.keys())

    # Dynamic discovery cleanly returns dict (empty until cochem_scribe.figures is installed)
    figs = discover_figure_archetypes()
    assert isinstance(figs, dict)

    inv = list_plugins()
    assert inv["total_canonical_pathways"] == 9
    assert inv["pathway_count"] == 9

    assert scribe_cli_main(["list-plugins"]) == 0
    cli_plugins = json.loads(capsys.readouterr().out)
    assert cli_plugins["total_canonical_pathways"] == 9

    assert scribe_cli_main(["provider-info"]) == 0
    prov = json.loads(capsys.readouterr().out)
    assert prov["version"] == "1.0.0"
    assert set(prov["v1_operations"]) == {
        "run_pipeline",
        "build_tables",
        "build_manuscript_starters",
        "list_plugins",
    }
