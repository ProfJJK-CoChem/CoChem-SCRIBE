"""Zero-mock real-data tests for CoChem-SCRIBE v1.0 manuscript starters & CoChem-BASE citation delegation (R11)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from cochem_scribe.cli import main as scribe_cli_main
from cochem_scribe.ledger import add_entry
from cochem_scribe.manuscript import (
    EXPERIMENTAL_PLACEHOLDER,
    INTERPRETATION_PLACEHOLDER,
    build_manuscript_starters,
    extract_bibtex_keys,
    generate_citations_bundle,
)
from cochem_scribe.tables import extract_tables_datasource

_HCOOH_HSH_T1A = """\
isomer_label,motif_family,hcooh_form,dE_e_MMFF94s_kcal,dE_e_GFNFF_kcal,dE_e_GFN2_kcal,dE_e_ANI2x_kcal,dE_e_AIMNet2_kcal,dE_e_MACE23L_kcal,dE_e_MACE24M_kcal,dE_e_r2SCAN3c_kcal,dE_e_wB97XV_kcal,dE_e_revDSD_kcal,dE_0_revDSD_kcal,dE_e_DLPNO_kcal,dE_0_DLPNO_kcal,uncertainty_label,provenance
isomer-00,OH_X,trans,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,±0.2–0.5 kcal/mol [E],mapping.csv
isomer-01,XH_O,trans,1.59,4.00,1.90,1.64,3.20,2.53,2.60,3.01,2.72,2.50,2.16,2.33,1.98,±0.2–0.5 kcal/mol [E],mapping.csv
isomer-13,cis,cis,6.06,10.23,9.63,7.34,8.47,6.84,7.17,6.93,7.26,6.89,6.20,6.88,6.18,±0.2–0.5 kcal/mol [E],mapping.csv
"""

_HCOOH_HSH_T2A = """\
isomer_label,motif_family,A_e_revDSD_MHz,B_e_revDSD_MHz,C_e_revDSD_MHz,A_0_revDSD_MHz,B_0_revDSD_MHz,C_0_revDSD_MHz,Ray_kappa,Inertial_Defect_Delta0_uA2,Planar_Moment_Pcc_uA2,Percent_Error_Be_GFN2,Percent_Error_Be_MACE24M,Percent_Error_Be_r2SCAN3c,Percent_Error_Be_wB97XV,uncertainty_label,provenance
isomer-00,OH_X,11333.51,2170.55,1844.68,11293.61,2142.84,1823.48,-0.9326,-3.4603,1.73015,13.77,0.89,0.03,0.04,±0.5–2 % [E],mapping.csv
isomer-01,XH_O,20923.43,1444.25,1363.30,19556.61,1450.83,1364.14,-0.9905,-3.3764,1.68820,-10.81,-1.28,1.09,-3.10,±0.5–2 % [E],mapping.csv
isomer-13,cis,9819.11,2067.37,1790.60,9674.76,2036.46,1765.51,-0.9315,-13.6832,6.84160,18.79,1.22,1.79,1.05,±0.5–2 % [E],mapping.csv
"""

_HCOOH_HSH_T3 = """\
isomer_label,primary_nbo,E2_primary_kcal,secondary_nbo,E2_secondary_kcal,Delta_q_NPA_me,QTAIM_rho_BCP_au,QTAIM_laplacian_BCP_au,QTAIM_H_BCP_au,QTAIM_ellipticity,LED_E_elstat_kcal,LED_E_exch_kcal,LED_E_disp_total_kcal,LED_E_CT_total_kcal,LED_dE_triples_kcal,LED_Sum_Rule_Residual_Eh,mandatory_caveat,provenance
isomer-00,n_S(3p) → σ*(O-H),12.8,n_O=C → σ*(S-H),4.2,-2.61,0.019036,0.040676,-0.000936,0.0539,-33.279,-6.2796,-2.353,-8.1134,-0.5899,9.25e-10,Only total energy is observable; LED and NBO decompositions are interpretation frameworks.,mapping.csv
isomer-01,n_O=C → σ*(S-H),5.1,C-H ⋯ S,0.9,-6.62,0.012321,0.045805,0.002016,0.0515,-13.3234,-2.6722,-1.8524,-4.086,-0.329,1.214e-09,Only total energy is observable; LED and NBO decompositions are interpretation frameworks.,mapping.csv
isomer-13,n_S(3p) → σ*(O-H),10.2,n_O=C → σ*(S-H),3.5,1.46,0.005764,0.020460,0.001104,2.6730,,,,,,,Only total energy is observable; LED and NBO decompositions are interpretation frameworks.,mapping.csv
"""


def _write_hcooh_hsh_data_dir(data_dir: Path) -> Path:
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "hcooh-hsh_T1A_rel_energetics.csv").write_text(_HCOOH_HSH_T1A, encoding="utf-8", newline="\n")
    (data_dir / "hcooh-hsh_T2A_rotational_constants.csv").write_text(_HCOOH_HSH_T2A, encoding="utf-8", newline="\n")
    (data_dir / "hcooh-hsh_T3_nbo_qtaim_led.csv").write_text(_HCOOH_HSH_T3, encoding="utf-8", newline="\n")
    return data_dir


INTERNAL_SPEC_CODE_RE = re.compile(
    r"\b(OWN-\d+|R[1-9]|R1[0-6]|CONTRA-01|W2-AUDIT|GATE-[A-Z-]+)\b|CoChem-ORACLE AUDIT FAIL"
)


def test_citations_delegate_strictly_to_cochem_base_api(tmp_path: Path) -> None:
    methods = [
        "ORCA 6",
        "revDSD-PBEP86-D4",
        "DLPNO-CCSD(T1)",
        "DLPNO-LED",
        "Multiwfn",
        "IGMH",
        "QTAIM",
        "NBO 7",
        "GPU4PySCF",
        "wB97X-V",
    ]

    # Single-source-of-truth delegation directly to CoChem-BASE scribe_citation_api
    delegated = generate_citations_bundle(methods, tmp_path / "delegated")
    bib_delegated = Path(delegated["bib_path"]).read_text(encoding="utf-8")
    assert delegated["backend"] == "cochem_base.formatters.scribe_citation_api"
    assert delegated["entry_count"] >= 9
    assert "MPQC" not in bib_delegated
    assert "@" in bib_delegated and "doi =" in bib_delegated.lower()
    assert "10.1021/acs.jpca.9b03157" in bib_delegated  # revDSD-PBEP86-D4
    assert "10.1002/jcc.26812" in bib_delegated         # IGMH
    assert "10.1002/jcc.25873" in bib_delegated         # NBO 7 (CoChem-BASE DOI-verified)
    assert Path(delegated["summary_md_path"]).is_file()

    # Stale root bibliography/cache artifacts are archived out of repo root
    repo_root = Path(__file__).resolve().parents[1]
    for stale in ("manuscript.bib", "references.bib", "crossref_cache.json"):
        assert not (repo_root / stale).exists(), f"Stale root file still present: {stale}"
        assert (repo_root / "legacy_archive" / stale).is_file()

    # Legacy --force-fallback-citations CLI flag is removed
    with pytest.raises(SystemExit):
        scribe_cli_main(
            [
                "build-manuscript-starters",
                "--out-dir",
                str(tmp_path / "bad_cli"),
                "--campaign-slug",
                "hcooh-hsh",
                "--force-fallback-citations",
            ]
        )


def test_manuscript_starters_data_grounded_and_zero_orphaned_citations(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    data_dir = _write_hcooh_hsh_data_dir(tmp_path / "data")
    ds_dir = tmp_path / "extracted"
    extract_tables_datasource(data_dir, ds_dir, "hcooh-hsh")

    ledger_path = tmp_path / "figure_ledger.csv"
    fig_pdf = tmp_path / "F1_gallery.pdf"
    fig_pdf.write_bytes(b"%PDF-1.4\n%%EOF\n")
    add_entry(
        fig_pdf,
        "F1",
        ledger_path=ledger_path,
        title="HCOOH-H2S isomer gallery",
        study_role="main_text",
        scientific_claim="Shows 8 unique HCOOH-H2S conformers aligned in the principal a-b plane.",
        companion_table_id="T1A",
        kind="figure",
        campaign_slug="hcooh-hsh",
    )

    out_dir = tmp_path / "manuscript"
    receipt = build_manuscript_starters(
        out_dir,
        campaign_slug="hcooh-hsh",
        pathway="vdw_topos",
        tables_datasource_path=ds_dir / "tables_datasource.json",
        ledger_path=ledger_path,
    )
    assert receipt["campaign_slug"] == "hcooh-hsh"
    assert receipt["citations"]["entry_count"] >= 6

    expected_files = [
        "methods_starter.tex",
        "methods_starter.md",
        "experimental_starter.tex",
        "experimental_starter.md",
        "results_starter.tex",
        "results_starter.md",
        "cochem_citations.bib",
    ]
    for fname in expected_files:
        p = out_dir / fname
        assert p.is_file(), f"Missing manuscript starter output: {fname}"
        assert b"\r" not in p.read_bytes(), f"CR byte found in {fname}"

    methods_tex = (out_dir / "methods_starter.tex").read_text(encoding="utf-8")
    exp_tex = (out_dir / "experimental_starter.tex").read_text(encoding="utf-8")
    exp_md = (out_dir / "experimental_starter.md").read_text(encoding="utf-8")
    res_tex = (out_dir / "results_starter.tex").read_text(encoding="utf-8")
    res_md = (out_dir / "results_starter.md").read_text(encoding="utf-8")
    bib_text = (out_dir / "cochem_citations.bib").read_text(encoding="utf-8")

    # Zero legacy hardcoded MPQC 4.0.0 and zero leaked internal spec codes
    methods_md = (out_dir / "methods_starter.md").read_text(encoding="utf-8")
    for blob in (methods_tex, methods_md, exp_tex, exp_md, res_tex, res_md, bib_text):
        assert "MPQC" not in blob
        assert INTERNAL_SPEC_CODE_RE.search(blob) is None, f"Leaked internal spec code in manuscript starter: {INTERNAL_SPEC_CODE_RE.search(blob)}"

    # Explicit required placeholders
    assert EXPERIMENTAL_PLACEHOLDER in exp_tex
    assert EXPERIMENTAL_PLACEHOLDER in exp_md
    assert INTERPRETATION_PLACEHOLDER in res_tex
    assert INTERPRETATION_PLACEHOLDER in res_md

    # Grounded real verified numbers and Table/Figure citations
    assert "Table T1A" in res_md
    assert "Table T2A" in res_md
    assert "Table T3" in res_md
    assert "Figure F1" in res_md
    assert r"Table~\ref{tab:T1A}" in res_tex
    assert r"Figure~\ref{fig:F1}" in res_tex
    assert "6.88" in res_md  # real max DLPNO dE_e across the 8 HCOOH-H2S isomers

    # Zero orphaned citations: every \cite{k1,k2,...} key in methods_starter.tex must exist in cochem_citations.bib
    bib_keys = set(extract_bibtex_keys(bib_text))
    assert len(bib_keys) >= 6
    cited_keys: set[str] = set()
    for match in re.finditer(r"\\cite\{([^}]+)\}", methods_tex):
        for k in match.group(1).split(","):
            if k.strip():
                cited_keys.add(k.strip())
    assert cited_keys, "Expected \\cite{...} keys in methods_starter.tex"
    assert cited_keys.issubset(bib_keys), f"Orphaned cite keys: {cited_keys - bib_keys}"

    # Verify CLI entrypoint build-manuscript-starters
    cli_out = tmp_path / "cli_manuscript"
    rc = scribe_cli_main(
        [
            "build-manuscript-starters",
            "--out-dir",
            str(cli_out),
            "--campaign-slug",
            "hcooh-hsh",
            "--pathway",
            "vdw_topos",
            "--tables-datasource",
            str(ds_dir / "tables_datasource.json"),
            "--ledger",
            str(ledger_path),
        ]
    )
    assert rc == 0
    cli_receipt = json.loads(capsys.readouterr().out)
    assert cli_receipt["citations"]["backend"] == "cochem_base.formatters.scribe_citation_api"
    assert Path(cli_receipt["files"]["citations_bib"]).is_file()
