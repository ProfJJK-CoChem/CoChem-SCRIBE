"""Zero-mock tests for CoChem-SCRIBE verified-output renderers, 19/19 register, and provider."""

from __future__ import annotations

import csv
import json
from importlib import metadata
from pathlib import Path

import pytest

from cochem_scribe.provider import scribe_provider
from cochem_scribe.register import (
    FarIRExclusionError,
    audit_farir_exclusion,
    default_manifest_path,
    verify_source_register,
)
from cochem_scribe.renderers import (
    render_geom_comparison,
    render_kinetic_rxn_profile,
    sha256_file,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _resolve_ecosystem_root(repo_root: Path) -> Path:
    if (repo_root.parent / "CoChem-GEOM").is_dir():
        return repo_root.parent
    git_marker = repo_root / ".git"
    if git_marker.is_file():
        first_line = git_marker.read_text(encoding="utf-8", errors="ignore").splitlines()[0].strip()
        if first_line.lower().startswith("gitdir:"):
            gitdir = Path(first_line.split(":", 1)[1].strip())
            if not gitdir.is_absolute():
                gitdir = (repo_root / gitdir).resolve()
            for ancestor in gitdir.parents:
                if (ancestor / "CoChem-GEOM").is_dir():
                    return ancestor
    return repo_root.parent


ECOSYSTEM_ROOT = _resolve_ecosystem_root(REPO_ROOT)
GEOM_COMPARISON_JSON = (
    ECOSYSTEM_ROOT
    / "CoChem-GEOM"
    / "benchmarks"
    / "h2o_t_geom_01"
    / "h2o_t_geom_01_comparison.json"
)
KINETIC_CASE_A_CSV = (
    ECOSYSTEM_ROOT
    / "CoChem-KINETIC"
    / "benchmarks"
    / "chem312_t_kin_01"
    / "case_a_team1_formate"
    / "stationary_table.csv"
)
KINETIC_CASE_B_CSV = (
    ECOSYSTEM_ROOT
    / "CoChem-KINETIC"
    / "benchmarks"
    / "chem312_t_kin_01"
    / "case_b_team4_ec_cyclization"
    / "stationary_table.csv"
)
CHECKED_IN_VERIFIED_DIR = REPO_ROOT / "benchmarks" / "verified_figures"


def _write_stationary_csv(path: Path, rows: list[dict[str, object]]) -> Path:
    fieldnames = [
        "state",
        "status",
        "n_imag",
        "imag_freq_cm1",
        "e_dft_ha",
        "zpe_ha",
        "delta_e_kcal",
        "delta_h_kcal",
        "delta_g_rrho_kcal",
        "delta_g_qrrho_kcal",
    ]
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


def _valid_five_point_rows() -> list[dict[str, object]]:
    return [
        {
            "state": "R",
            "status": "CONVERGED",
            "n_imag": 0,
            "imag_freq_cm1": "0.00",
            "e_dft_ha": "-456.1000000000",
            "zpe_ha": "0.1123400000",
            "delta_e_kcal": "0.0000",
            "delta_h_kcal": "0.0000",
            "delta_g_rrho_kcal": "0.0000",
            "delta_g_qrrho_kcal": "0.0000",
        },
        {
            "state": "TS1",
            "status": "CONVERGED",
            "n_imag": 1,
            "imag_freq_cm1": "-245.60",
            "e_dft_ha": "-456.0710000000",
            "zpe_ha": "0.1112000000",
            "delta_e_kcal": "18.1978",
            "delta_h_kcal": "17.4824",
            "delta_g_rrho_kcal": "20.1500",
            "delta_g_qrrho_kcal": "19.8200",
        },
        {
            "state": "Int_tet",
            "status": "CONVERGED",
            "n_imag": 0,
            "imag_freq_cm1": "0.00",
            "e_dft_ha": "-456.0850000000",
            "zpe_ha": "0.1131000000",
            "delta_e_kcal": "9.4126",
            "delta_h_kcal": "9.8895",
            "delta_g_rrho_kcal": "12.4000",
            "delta_g_qrrho_kcal": "12.0500",
        },
        {
            "state": "TS2",
            "status": "CONVERGED",
            "n_imag": 1,
            "imag_freq_cm1": "-198.40",
            "e_dft_ha": "-456.0760000000",
            "zpe_ha": "0.1115000000",
            "delta_e_kcal": "15.0602",
            "delta_h_kcal": "14.5331",
            "delta_g_rrho_kcal": "16.9000",
            "delta_g_qrrho_kcal": "16.5500",
        },
        {
            "state": "P",
            "status": "CONVERGED",
            "n_imag": 0,
            "imag_freq_cm1": "0.00",
            "e_dft_ha": "-456.1080000000",
            "zpe_ha": "0.1128000000",
            "delta_e_kcal": "-5.0201",
            "delta_h_kcal": "-4.7314",
            "delta_g_rrho_kcal": "-6.1200",
            "delta_g_qrrho_kcal": "-5.9500",
        },
    ]


def test_live_render_geom_comparison_h2o_and_provenance(tmp_path: Path) -> None:
    """Live render of CoChem-GEOM's V-A6 verified H2O comparison JSON."""
    assert GEOM_COMPARISON_JSON.is_file(), f"Missing verified GEOM input: {GEOM_COMPARISON_JSON}"

    out_png = tmp_path / "h2o_geom_comparison.png"
    out_pdf = tmp_path / "h2o_geom_comparison.pdf"
    manifest = tmp_path / "manifest_sha256.json"

    receipt = render_geom_comparison(
        GEOM_COMPARISON_JSON, out_png, out_pdf, manifest_path=manifest
    )

    assert out_png.is_file() and out_png.stat().st_size > 10_000
    assert out_pdf.is_file() and out_pdf.stat().st_size > 5_000
    assert out_png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert out_pdf.read_bytes()[:5] == b"%PDF-"
    assert manifest.is_file()

    assert receipt["r_e_se_status"] == "PENDING"
    assert receipt["pending_columns"] == ["r_e_se"]
    assert receipt["source_comparison_sha256"] == sha256_file(GEOM_COMPARISON_JSON)
    assert receipt["outputs"]["png"]["sha256"] == sha256_file(out_png)
    assert receipt["outputs"]["pdf"]["sha256"] == sha256_file(out_pdf)

    by_key = {col["key"]: col for col in receipt["columns"]}
    assert by_key["r_e_ccsd_cc_pvtz_orca"]["status"] == "VERIFIED"
    assert by_key["r_e_ccsd_cc_pvdz_pyscf"]["status"] == "VERIFIED"
    assert by_key["r_s_kraitchman"]["bond_uncertainty_angstrom"] > 0.0
    assert by_key["r_0_weighted_fit"]["bond_uncertainty_angstrom"] > 0.0
    assert by_key["r_e_se"]["status"] == "PENDING"
    assert by_key["r_e_se"]["bond_angstrom"] is None
    assert by_key["r_e_se"]["angle_deg"] is None


def _write_geom_variant(path: Path, pending_keys: tuple[str, ...]) -> Path:
    """Copy the live GEOM comparison JSON, marking ``pending_keys`` PENDING exactly as
    `cochem-geom benchmark-h2o` emits unrun columns (null numerics + reason)."""
    assert GEOM_COMPARISON_JSON.is_file(), f"Missing verified GEOM input: {GEOM_COMPARISON_JSON}"
    payload = json.loads(GEOM_COMPARISON_JSON.read_text(encoding="utf-8"))
    for key in pending_keys:
        payload["columns"][key] = {
            "status": "PENDING",
            "bond_angstrom": None,
            "angle_deg": None,
            "reason": f"{key} not run in this benchmark invocation.",
        }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def test_render_geom_pending_pyscf_column_default_and_strict(tmp_path: Path) -> None:
    """geom_h2o JSON with PENDING r_e_ccsd_cc_pvdz_pyscf renders by default and raises in strict mode."""
    from cochem_scribe.cli import main as scribe_cli_main

    geom_json = _write_geom_variant(tmp_path / "geom_h2o.json", ("r_e_ccsd_cc_pvdz_pyscf",))
    live = json.loads(GEOM_COMPARISON_JSON.read_text(encoding="utf-8"))["columns"]

    # Default (strict=False) library call: explicit PENDING slot, verified columns plotted
    out_png = tmp_path / "geom_pending.png"
    out_pdf = tmp_path / "geom_pending.pdf"
    manifest = tmp_path / "geom_pending_manifest.json"
    receipt = render_geom_comparison(geom_json, out_png, out_pdf, manifest_path=manifest)

    assert out_png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert out_pdf.read_bytes()[:5] == b"%PDF-"
    assert receipt["outputs"]["png"]["sha256"] == sha256_file(out_png)
    assert receipt["outputs"]["pdf"]["sha256"] == sha256_file(out_pdf)
    assert receipt["strict"] is False
    assert receipt["pending_columns"] == ["r_e_ccsd_cc_pvdz_pyscf", "r_e_se"]
    assert receipt["verified_columns"] == [
        "r_e_ccsd_cc_pvtz_orca",
        "r_s_kraitchman",
        "r_0_weighted_fit",
    ]
    assert receipt["upstream_provenance"]["pyscf_ccsd_output_sha256"] == "PENDING"

    by_key = {col["key"]: col for col in receipt["columns"]}
    pyscf = by_key["r_e_ccsd_cc_pvdz_pyscf"]
    assert pyscf["status"] == "PENDING"
    assert pyscf["bond_angstrom"] is None and pyscf["angle_deg"] is None
    assert pyscf["note"] == "r_e_ccsd_cc_pvdz_pyscf not run in this benchmark invocation."
    orca = by_key["r_e_ccsd_cc_pvtz_orca"]
    assert orca["status"] == "VERIFIED"
    assert orca["bond_angstrom"] == pytest.approx(float(live["r_e_ccsd_cc_pvtz_orca"]["bond_angstrom"]))

    on_disk = json.loads(manifest.read_text(encoding="utf-8"))
    assert on_disk["pending_columns"] == receipt["pending_columns"]
    assert {c["key"]: c["status"] for c in on_disk["columns"]}["r_e_ccsd_cc_pvdz_pyscf"] == "PENDING"

    # Exact syllabus CLI command (previously exit=1) now exits 0 with PENDING recorded
    cli_png = tmp_path / "cli_geom.png"
    cli_pdf = tmp_path / "cli_geom.pdf"
    cli_manifest = tmp_path / "cli_manifest.json"
    argv = [
        "render-geom",
        "--input",
        str(geom_json),
        "--out-png",
        str(cli_png),
        "--out-pdf",
        str(cli_pdf),
        "--manifest",
        str(cli_manifest),
    ]
    assert scribe_cli_main(argv) == 0
    assert cli_png.is_file() and cli_pdf.is_file()
    cli_receipt = json.loads(cli_manifest.read_text(encoding="utf-8"))
    assert "r_e_ccsd_cc_pvdz_pyscf" in cli_receipt["pending_columns"]

    # strict=True / --strict: fail closed before writing any figure
    with pytest.raises(ValueError, match="r_e_ccsd_cc_pvdz_pyscf.*PENDING"):
        render_geom_comparison(
            geom_json, tmp_path / "strict.png", tmp_path / "strict.pdf", strict=True
        )
    assert not (tmp_path / "strict.png").exists()
    with pytest.raises(ValueError, match="r_e_ccsd_cc_pvdz_pyscf.*PENDING"):
        scribe_cli_main(
            [
                "render-geom",
                "--input",
                str(geom_json),
                "--out-png",
                str(tmp_path / "cli_strict.png"),
                "--out-pdf",
                str(tmp_path / "cli_strict.pdf"),
                "--strict",
            ]
        )
    assert not (tmp_path / "cli_strict.png").exists()


def test_render_geom_fails_closed_on_zero_verified_or_invalid_verified(tmp_path: Path) -> None:
    """All-PENDING comparisons and VERIFIED columns with NaN/null numerics are rejected in default mode."""
    all_pending = _write_geom_variant(
        tmp_path / "all_pending.json",
        (
            "r_e_ccsd_cc_pvtz_orca",
            "r_e_ccsd_cc_pvdz_pyscf",
            "r_s_kraitchman",
            "r_0_weighted_fit",
            "r_e_se",
        ),
    )
    with pytest.raises(ValueError, match="Zero verified numeric columns"):
        render_geom_comparison(all_pending, tmp_path / "z.png", tmp_path / "z.pdf")
    assert not (tmp_path / "z.png").exists()

    nan_verified = json.loads(GEOM_COMPARISON_JSON.read_text(encoding="utf-8"))
    nan_verified["columns"]["r_e_ccsd_cc_pvdz_pyscf"]["status"] = "VERIFIED"
    nan_verified["columns"]["r_e_ccsd_cc_pvdz_pyscf"]["bond_angstrom"] = "NaN"
    nan_path = tmp_path / "nan_verified.json"
    nan_path.write_text(json.dumps(nan_verified), encoding="utf-8")
    with pytest.raises(ValueError, match="r_e_ccsd_cc_pvdz_pyscf.bond_angstrom"):
        render_geom_comparison(nan_path, tmp_path / "n.png", tmp_path / "n.pdf")

    se_verified_null = json.loads(GEOM_COMPARISON_JSON.read_text(encoding="utf-8"))
    se_verified_null["columns"]["r_e_se"] = {"status": "VERIFIED", "bond_angstrom": None, "angle_deg": None}
    se_path = tmp_path / "se_verified_null.json"
    se_path.write_text(json.dumps(se_verified_null), encoding="utf-8")
    with pytest.raises(ValueError, match="r_e_se"):
        render_geom_comparison(se_path, tmp_path / "s.png", tmp_path / "s.pdf")

    unknown_status = json.loads(GEOM_COMPARISON_JSON.read_text(encoding="utf-8"))
    unknown_status["columns"]["r_s_kraitchman"]["status"] = "FAILED"
    unk_path = tmp_path / "failed_status.json"
    unk_path.write_text(json.dumps(unknown_status), encoding="utf-8")
    with pytest.raises(ValueError, match="r_s_kraitchman.*FAILED"):
        render_geom_comparison(unk_path, tmp_path / "u.png", tmp_path / "u.pdf")


def test_checked_in_verified_geom_benchmark_manifest_matches_disk() -> None:
    """Verify the checked-in benchmarks/verified_figures/ artifacts match their SHA-256 manifest."""
    manifest_path = CHECKED_IN_VERIFIED_DIR / "manifest_sha256.json"
    png_path = CHECKED_IN_VERIFIED_DIR / "h2o_geom_comparison.png"
    pdf_path = CHECKED_IN_VERIFIED_DIR / "h2o_geom_comparison.pdf"
    assert manifest_path.is_file()
    assert png_path.is_file()
    assert pdf_path.is_file()

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["r_e_se_status"] == "PENDING"
    assert manifest["outputs"]["png"]["sha256"] == sha256_file(png_path)
    assert manifest["outputs"]["pdf"]["sha256"] == sha256_file(pdf_path)
    if GEOM_COMPARISON_JSON.is_file():
        assert manifest["source_comparison_sha256"] == sha256_file(GEOM_COMPARISON_JSON)


def test_kinetic_rxn_profile_strict_rejects_unverified_and_pending_rows(tmp_path: Path) -> None:
    """Verify render_kinetic_rxn_profile rejects PENDING, missing, and wrong-n_imag rows."""
    # Case 1: TS2 is PENDING with NaN energies
    rows_pending = _valid_five_point_rows()
    rows_pending[3]["status"] = "PENDING"
    rows_pending[3]["delta_g_qrrho_kcal"] = "NaN"
    csv_pending = _write_stationary_csv(tmp_path / "pending.csv", rows_pending)

    with pytest.raises(ValueError, match="TS2"):
        render_kinetic_rxn_profile(
            csv_pending, tmp_path / "p.png", tmp_path / "p.pdf", strict=True
        )
    assert not (tmp_path / "p.png").exists()

    # Non-strict mode marks TS2 PENDING explicitly while plotting verified points
    receipt_partial = render_kinetic_rxn_profile(
        csv_pending, tmp_path / "partial.png", tmp_path / "partial.pdf", strict=False
    )
    assert receipt_partial["pending_states"] == ["TS2"]
    assert receipt_partial["verified_states"] == ["R", "TS1", "Int_tet", "P"]
    assert (tmp_path / "partial.png").is_file()
    assert (tmp_path / "partial.pdf").is_file()

    # Case 2: Missing Int_tet row
    rows_missing = [r for r in _valid_five_point_rows() if r["state"] != "Int_tet"]
    csv_missing = _write_stationary_csv(tmp_path / "missing.csv", rows_missing)
    with pytest.raises(ValueError, match="Int_tet"):
        render_kinetic_rxn_profile(
            csv_missing, tmp_path / "m.png", tmp_path / "m.pdf", strict=True
        )

    # Case 3: TS1 has wrong Hessian index (n_imag = 0 instead of 1)
    rows_bad_imag = _valid_five_point_rows()
    rows_bad_imag[1]["n_imag"] = 0
    csv_bad_imag = _write_stationary_csv(tmp_path / "bad_imag.csv", rows_bad_imag)
    with pytest.raises(ValueError, match="n_imag=0"):
        render_kinetic_rxn_profile(
            csv_bad_imag, tmp_path / "b.png", tmp_path / "b.pdf", strict=True
        )


def test_kinetic_rxn_profile_renders_valid_five_point_schema_fixture(tmp_path: Path) -> None:
    """Verify render_kinetic_rxn_profile cleanly plots a valid 5-point verified schema fixture."""
    csv_ok = _write_stationary_csv(tmp_path / "stationary_table.csv", _valid_five_point_rows())
    out_png = tmp_path / "rxn_profile.png"
    out_pdf = tmp_path / "rxn_profile.pdf"
    manifest = tmp_path / "rxn_manifest.json"

    receipt = render_kinetic_rxn_profile(
        csv_ok, out_png, out_pdf, strict=True, manifest_path=manifest
    )

    assert out_png.is_file() and out_png.stat().st_size > 10_000
    assert out_pdf.is_file() and out_pdf.stat().st_size > 5_000
    assert out_png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert out_pdf.read_bytes()[:5] == b"%PDF-"
    assert receipt["verified_states"] == ["R", "TS1", "Int_tet", "TS2", "P"]
    assert receipt["pending_states"] == []
    assert receipt["source_csv_sha256"] == sha256_file(csv_ok)
    assert receipt["outputs"]["png"]["sha256"] == sha256_file(out_png)
    assert receipt["outputs"]["pdf"]["sha256"] == sha256_file(out_pdf)


def test_verify_source_register_19_of_19_and_farir_rejection(tmp_path: Path) -> None:
    """Verify 19/19 in-scope Drive figure register (4 FTMW + 15 Keratin) and Far-IR rejection."""
    manifest_file = default_manifest_path()
    assert manifest_file.is_file()

    report = verify_source_register(manifest_file, verify_on_disk=False)
    assert report["passed"] is True
    assert report["total_figures"] == 19
    assert report["collection_counts"] == {
        "FTMW methodology manuscript": 4,
        "Keratin v1.1.0": 15,
    }
    assert report["farir_exclusion_passed"] is True

    # Negative tests: every prohibited Far-IR encyclopedia marker must raise FarIRExclusionError
    base_data = json.loads(manifest_file.read_text(encoding="utf-8"))
    for bad_token in ("FarIR_v16", "MRW_Permission", "SPCT", "Elsevier"):
        poisoned = json.loads(json.dumps(base_data))
        poisoned["entries"][0]["figure"] = f"injected_{bad_token}_fig"
        poisoned_path = tmp_path / f"poisoned_{bad_token}.json"
        poisoned_path.write_text(json.dumps(poisoned), encoding="utf-8")
        with pytest.raises(FarIRExclusionError):
            verify_source_register(poisoned_path)

    audit_clean = audit_farir_exclusion({"collection": "Keratin v1.1.0", "figure": "Fig00"})
    assert audit_clean["passed"] is True
    assert audit_clean["violation_count"] == 0


def test_cochem_modules_entry_point_and_scribe_provider_dispatch(tmp_path: Path) -> None:
    """Verify cochem.modules entry point loads scribe_provider and conforms to module-provider/1."""
    eps = [ep for ep in metadata.entry_points(group="cochem.modules") if ep.name == "scribe"]
    assert len(eps) == 1, f"Expected exactly 1 cochem.modules 'scribe' entry point, found {eps!r}"
    assert eps[0].value == "cochem_scribe.provider:scribe_provider"

    loaded = eps[0].load()
    assert loaded is scribe_provider

    meta = loaded()
    assert meta["module_id"] == "scribe"
    assert meta["distribution"] == "CoChem-SCRIBE"
    assert meta["integration_contract"] == "cochem.module-handoff/1"
    assert meta["scientific_api_version"] == "cochem.module-provider/1"
    assert set(meta["operations"]) == {
        "render_geom_comparison",
        "render_kinetic_rxn_profile",
        "verify_source_register",
        "audit_farir_exclusion",
    }

    reg_res = loaded.dispatch_operation("verify_source_register", {})
    assert reg_res["total_figures"] == 19
    assert reg_res["passed"] is True

    audit_res = loaded.dispatch_operation(
        "audit_farir_exclusion", {"target": {"figure": "Fig01A"}, "raise_on_violation": True}
    )
    assert audit_res["passed"] is True

    geom_res = loaded.dispatch_operation(
        "render_geom_comparison",
        {
            "comparison_json_path": str(GEOM_COMPARISON_JSON),
            "out_png": str(tmp_path / "ep_geom.png"),
            "out_pdf": str(tmp_path / "ep_geom.pdf"),
        },
    )
    assert geom_res["r_e_se_status"] == "PENDING"
    assert Path(geom_res["outputs"]["png"]["path"]).is_file()


def test_live_render_chem312_verified_kinetic_profiles(tmp_path: Path) -> None:
    """Live zero-mock render of BOTH V-A6 verified CoChem-KINETIC CHEM 312 CSVs + manifest check."""
    assert KINETIC_CASE_A_CSV.is_file(), f"Missing verified Case A CSV: {KINETIC_CASE_A_CSV}"
    assert KINETIC_CASE_B_CSV.is_file(), f"Missing verified Case B CSV: {KINETIC_CASE_B_CSV}"

    cases = [
        (
            "chem312_team1_formate_rxn_profile",
            KINETIC_CASE_A_CSV,
            "CHEM 312 Case A (Team 1, C5H10O6S, Q=0): DF-ωB97X-D3/def2-TZVPP + C-PCM(MeCN)",
            18.1319,
            18.3319,
        ),
        (
            "chem312_team4_carbonate_rxn_profile",
            KINETIC_CASE_B_CSV,
            "CHEM 312 Case B (Team 4, C4H7O4-, Q=-1): DF-ωB97X-D3/def2-TZVPP + C-PCM(MeCN)",
            0.9262,
            0.7090,
        ),
    ]

    manifest = json.loads((CHECKED_IN_VERIFIED_DIR / "manifest_sha256.json").read_text(encoding="utf-8"))

    for stem, csv_path, title, expected_ts1_dg, expected_ts2_dg in cases:
        out_png = tmp_path / f"{stem}.png"
        out_pdf = tmp_path / f"{stem}.pdf"
        out_manifest = tmp_path / f"{stem}.json"

        receipt = render_kinetic_rxn_profile(
            csv_path,
            out_png,
            out_pdf,
            strict=True,
            title=title,
            manifest_path=out_manifest,
        )

        assert out_png.is_file() and out_png.stat().st_size > 10_000
        assert out_pdf.is_file() and out_pdf.stat().st_size > 5_000
        assert out_png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
        assert out_pdf.read_bytes()[:5] == b"%PDF-"
        assert receipt["verified_states"] == ["R", "TS1", "Int_tet", "TS2", "P"]
        assert receipt["pending_states"] == []
        assert receipt["source_csv_sha256"] == sha256_file(csv_path)

        by_state = {pt["state"]: pt for pt in receipt["stationary_points"]}
        assert by_state["R"]["n_imag"] == 0
        assert by_state["TS1"]["n_imag"] == 1
        assert by_state["Int_tet"]["n_imag"] == 0
        assert by_state["TS2"]["n_imag"] == 1
        assert by_state["P"]["n_imag"] == 0
        assert by_state["TS1"]["delta_g_kcal"] == pytest.approx(expected_ts1_dg, abs=1e-4)
        assert by_state["TS2"]["delta_g_kcal"] == pytest.approx(expected_ts2_dg, abs=1e-4)

        # Verify checked-in benchmark artifacts & unified manifest hashes match disk
        checked_png = CHECKED_IN_VERIFIED_DIR / f"{stem}.png"
        checked_pdf = CHECKED_IN_VERIFIED_DIR / f"{stem}.pdf"
        assert checked_png.is_file() and checked_pdf.is_file()
        assert manifest["files_sha256"][checked_png.name] == sha256_file(checked_png)
        assert manifest["files_sha256"][checked_pdf.name] == sha256_file(checked_pdf)
        assert manifest["verified_figures"][stem]["source_csv_sha256"] == sha256_file(csv_path)

