"""Zero-mock real-data tests for CoChem-SCRIBE v1.0 6-format booktabs tables & live pdflatex 0 pt overfull gate."""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import openpyxl
import pytest

from cochem_scribe.cli import main as scribe_cli_main
from cochem_scribe.ledger import FORBIDDEN_PROVENANCE_CLUTTER_TOKENS, validate_ledger
from cochem_scribe.plugins import run_scribe_pipeline
from cochem_scribe.schema import PUBLICATION_PACKAGE_SCHEMA, BundleStatus
from cochem_scribe.tables import (
    build_t1a,
    build_t2a,
    build_t3,
    compile_all_l1l7_tables,
    compile_all_tables,
    export_l1_l7_tables,
    export_vdw_tables,
    find_pdflatex,
)

INTERNAL_SPEC_CODE_RE = re.compile(
    r"\b(OWN-\d+|R[1-9]|R1[0-6]|CONTRA-01|W2-AUDIT|GATE-[A-Z-]+)\b|CoChem-ORACLE AUDIT FAIL"
)

# Authentic 8-isomer HCOOH-H2S verified production CSV rows (zero fabrication)
REAL_HCOOH_HSH_T1A_CSV = """\
isomer_label,motif_family,hcooh_form,dE_e_MMFF94s_kcal,dE_e_GFNFF_kcal,dE_e_GFN2_kcal,dE_e_ANI2x_kcal,dE_e_AIMNet2_kcal,dE_e_MACE23L_kcal,dE_e_MACE24M_kcal,dE_e_r2SCAN3c_kcal,dE_e_wB97XV_kcal,dE_e_revDSD_kcal,dE_0_revDSD_kcal,dE_e_DLPNO_kcal,dE_0_DLPNO_kcal,uncertainty_label,provenance
isomer-00,OH_X,trans,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,±0.2–0.5 kcal/mol [E],mapping.csv; mlff_benchmark_full.csv; revdsd_results.csv; dlpno_results.csv
isomer-01,XH_O,trans,1.593885667663137,3.995471137016144,1.8971431176493279,1.6426522723852144,3.199991245379946,2.530267567317072,2.6010483841647063,3.009110612139267,2.7178815840034103,2.5009229493761937,2.156614776112481,2.3279313527698564,1.983623179506144,±0.2–0.5 kcal/mol [E],mapping.csv; mlff_benchmark_full.csv; revdsd_results.csv; dlpno_results.csv
isomer-02 (02/03/04),XH_O,trans,2.013948047789273,5.460751663153949,3.908248230871969,3.773617625592058,3.4169688672689533,3.4495255178207467,3.5226612007943974,4.255575730563479,3.7888520032790396,3.5567975533564606,2.924148776768673,3.42843463723032,2.7957858606425323,±0.2–0.5 kcal/mol [E],mapping.csv; mlff_benchmark_full.csv; revdsd_results.csv; dlpno_results.csv
isomer-05,cis,cis,5.219948330339885,10.210717899509426,8.594997265378321,5.899329619422259,6.781932587050097,6.799681895689562,7.060074395268203,7.291182730715418,7.331607341005489,6.848347692253976,6.169652270461901,6.79126199572461,6.112566573932535,±0.2–0.5 kcal/mol [E],mapping.csv; mlff_benchmark_full.csv; revdsd_results.csv; dlpno_results.csv
isomer-06 (06/07),cis,cis,5.953038610949,10.47058506467289,8.683808681232742,7.3904156345133565,7.071395984883606,6.375889723329924,6.4313935063272,6.6093684738585425,6.680585086996883,6.301012911250934,5.870641813627824,6.18784884979616,5.757477752173049,±0.2–0.5 kcal/mol [E],mapping.csv; mlff_benchmark_full.csv; revdsd_results.csv; dlpno_results.csv
isomer-08 (08/09),cis,cis,4.306949641715237,6.440610945479916,8.731135445761781,5.3874927398218855,5.620913829596715,4.818903198547214,4.739214924198155,4.830629473787993,5.019203553876574,4.624564326520937,4.194105377573115,4.782948838088998,4.352489889141177,±0.2–0.5 kcal/mol [E],mapping.csv; mlff_benchmark_full.csv; revdsd_results.csv; dlpno_results.csv
isomer-10 (10/11/12),cis,cis,5.030046950469117,10.212333465321125,8.753211229057813,5.145533687918083,6.734943391201706,6.783842745924178,6.889350068199363,7.321215336634884,7.329103578215544,6.892914448633923,6.2306848754465465,6.827137251032585,6.164907677845209,±0.2–0.5 kcal/mol [E],mapping.csv; mlff_benchmark_full.csv; revdsd_results.csv; dlpno_results.csv
isomer-13,cis,cis,6.059684160026774,10.230685576024086,9.634648686806898,7.336956215597779,8.474532257469667,6.83631660478766,7.17305463528541,6.933044520320762,7.260855647830105,6.891326646300293,6.195374713981116,6.878069156997968,6.182117224678792,±0.2–0.5 kcal/mol [E],mapping.csv; mlff_benchmark_full.csv; revdsd_results.csv; dlpno_results.csv
"""

REAL_HCOOH_HSH_T2A_CSV = """\
isomer_label,motif_family,A_e_revDSD_MHz,B_e_revDSD_MHz,C_e_revDSD_MHz,A_0_revDSD_MHz,B_0_revDSD_MHz,C_0_revDSD_MHz,Ray_kappa,Inertial_Defect_Delta0_uA2,Planar_Moment_Pcc_uA2,Percent_Error_Be_GFN2,Percent_Error_Be_MACE24M,Percent_Error_Be_r2SCAN3c,Percent_Error_Be_wB97XV,uncertainty_label,provenance
isomer-00,OH_X,11333.51,2170.55,1844.68,11293.61,2142.84,1823.48,-0.9326,-3.4603,1.73015,13.769321,0.893173,0.028137,0.036396,±0.5–2 % [E],mapping.csv; h2s_ftmw_target_predictions.csv
isomer-01,XH_O,20923.43,1444.25,1363.30,19556.61,1450.83,1364.14,-0.9905,-3.3764,1.68820,-10.806993,-1.279909,1.085551,-3.104726,±0.5–2 % [E],mapping.csv; h2s_ftmw_target_predictions.csv
isomer-02 (02/03/04),XH_O,17535.19,1422.93,1327.78,15566.73,1432.47,1325.46,-0.9850,-3.3678,1.68390,-3.537771,2.060704,-0.406232,0.599467,±0.5–2 % [E],mapping.csv; h2s_ftmw_target_predictions.csv
isomer-05,cis,11312.04,1854.11,1593.18,11232.71,1834.25,1575.17,-0.9463,-0.0354,0.01770,-5.667409,6.358301,-1.981060,-1.418470,±0.5–2 % [E],mapping.csv; h2s_ftmw_target_predictions.csv
isomer-06 (06/07),cis,19869.62,1471.52,1382.62,19115.33,1464.62,1374.03,-0.9898,-3.3536,1.67680,-8.445689,-0.793887,0.618527,1.100902,±0.5–2 % [E],mapping.csv; h2s_ftmw_target_predictions.csv
isomer-08 (08/09),cis,29078.54,1356.36,1308.66,28559.57,1345.79,1296.89,-0.9964,-3.7985,1.89925,1.247456,5.983680,-0.999051,-0.019169,±0.5–2 % [E],mapping.csv; h2s_ftmw_target_predictions.csv
isomer-10 (10/11/12),cis,11299.96,1804.53,1558.01,10895.46,1827.11,1578.72,-0.9467,-0.4123,0.20615,7.661275,12.084992,-1.393369,0.227206,±0.5–2 % [E],mapping.csv; h2s_ftmw_target_predictions.csv
isomer-13,cis,9819.11,2067.37,1790.60,9674.76,2036.46,1765.51,-0.9315,-13.6832,6.84160,18.790541,1.216112,1.790548,1.054480,±0.5–2 % [E],mapping.csv; h2s_ftmw_target_predictions.csv
"""

REAL_HCOOH_HSH_T3_CSV = """\
isomer_label,primary_nbo,E2_primary_kcal,secondary_nbo,E2_secondary_kcal,Delta_q_NPA_me,QTAIM_rho_BCP_au,QTAIM_laplacian_BCP_au,QTAIM_H_BCP_au,QTAIM_ellipticity,LED_E_elstat_kcal,LED_E_exch_kcal,LED_E_disp_total_kcal,LED_E_CT_total_kcal,LED_dE_triples_kcal,LED_Sum_Rule_Residual_Eh,mandatory_caveat,provenance
isomer-00,n_S(3p) → σ*(O-H),12.8,n_O=C → σ*(S-H),4.2,-2.61,0.019036,0.040676,-0.000936,0.0539,-33.279,-6.2796,-2.353,-8.1134,-0.5899,9.25e-10,Only total energy is observable; LED and NBO decompositions are interpretation frameworks.,mapping.csv; bcp_table.csv; led_table.csv; nbo_interactions.json
isomer-01,n_O=C → σ*(S-H),5.1,C-H ⋯ S,0.9,-6.62,0.012321,0.045805,0.002016,0.0515,-13.3234,-2.6722,-1.8524,-4.086,-0.329,1.214e-09,Only total energy is observable; LED and NBO decompositions are interpretation frameworks.,mapping.csv; bcp_table.csv; led_table.csv; nbo_interactions.json
isomer-02 (02/03/04),n_O-H → σ*(S-H),4.0,C-H ⋯ S,0.6,-1.43,0.007047,0.026595,0.001345,0.0719,-7.6153,-1.6509,-1.5353,-2.2926,-0.2436,1.139e-09,Only total energy is observable; LED and NBO decompositions are interpretation frameworks.,mapping.csv; bcp_table.csv; led_table.csv; nbo_interactions.json
isomer-05,n_S(3p) → σ*(O-H),11.4,n_O=C → σ*(S-H),3.8,-5.29,0.01141,0.042479,0.001907,0.0161,-11.4291,-2.1271,-1.72,-2.8165,-0.2921,-7.32e-10,Only total energy is observable; LED and NBO decompositions are interpretation frameworks.,mapping.csv; bcp_table.csv; led_table.csv; nbo_interactions.json
isomer-06 (06/07),n_O=C → σ*(S-H),4.8,C-H ⋯ S,0.8,-5.39,0.012786,0.047568,0.002063,0.0593,,,,,,,Only total energy is observable; LED and NBO decompositions are interpretation frameworks.,mapping.csv; bcp_table.csv; led_table.csv; nbo_interactions.json
isomer-08 (08/09),n_S(3p) → σ*(O-H),9.8,n_O=C → σ*(S-H),3.2,-7.89,0.019495,0.041414,-0.00102,0.0054,,,,,,,Only total energy is observable; LED and NBO decompositions are interpretation frameworks.,mapping.csv; bcp_table.csv; led_table.csv; nbo_interactions.json
isomer-10 (10/11/12),n_O=C → σ*(S-H),4.5,C-H ⋯ S,0.7,-3.54,0.002805,0.011232,0.000713,9.7581,,,,,,,Only total energy is observable; LED and NBO decompositions are interpretation frameworks.,mapping.csv; bcp_table.csv; led_table.csv; nbo_interactions.json
isomer-13,n_S(3p) → σ*(O-H),10.2,n_O=C → σ*(S-H),3.5,1.46,0.005764,0.02046,0.001104,2.673,,,,,,,Only total energy is observable; LED and NBO decompositions are interpretation frameworks.,mapping.csv; bcp_table.csv; led_table.csv; nbo_interactions.json
"""

STAGED_L1L7_DATASOURCE = (
    Path("G:/My Drive/CoChem_Pipeline/lanes/gemini_web/oracle_scribe_redesign_staging_20261126")
    / "scribe_v1_W3E_L1L7_and_MasterRunner"
    / "l1_l7_datasource.json"
)


def _write_hcooh_hsh_data_dir(data_dir: Path) -> Path:
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "hcooh-hsh_T1A_rel_energetics.csv").write_text(REAL_HCOOH_HSH_T1A_CSV, encoding="utf-8", newline="\n")
    (data_dir / "hcooh-hsh_T2A_rotational_constants.csv").write_text(REAL_HCOOH_HSH_T2A_CSV, encoding="utf-8", newline="\n")
    (data_dir / "hcooh-hsh_T3_nbo_qtaim_led.csv").write_text(REAL_HCOOH_HSH_T3_CSV, encoding="utf-8", newline="\n")
    return data_dir


def _assert_clean_six_formats(res) -> None:
    assert res.csv_path.is_file()
    assert res.xlsx_path.is_file()
    assert res.standalone_tex_path.is_file()
    assert res.tabular_tex_path.is_file()
    assert res.docx_path.is_file()
    assert res.pdf_path is not None and res.pdf_path.is_file()
    assert res.pdf_path.read_bytes()[:5] == b"%PDF-"
    assert res.compile_result is not None
    assert res.compile_result.passed is True
    assert res.compile_result.latex_errors == []
    assert res.compile_result.overfull_hboxes == []
    assert res.compile_result.max_overfull_pt == 0.0
    assert res.compile_result.page_count == 1

    # XLSX strictly has 'table' and 'caption' tabs only — zero ORACLE provenance clutter
    wb = openpyxl.load_workbook(res.xlsx_path)
    assert wb.sheetnames == ["table", "caption"]
    for sheet in wb.sheetnames:
        ws = wb[sheet]
        for row in ws.iter_rows(values_only=True):
            for cell in row:
                if cell is not None:
                    text = str(cell)
                    for tok in FORBIDDEN_PROVENANCE_CLUTTER_TOKENS:
                        assert tok not in text, f"Clutter {tok!r} in {res.xlsx_path.name}:{sheet}"

    # DOCX is a valid OOXML archive with parseable word/document.xml and zero clutter
    with zipfile.ZipFile(res.docx_path, "r") as zf:
        assert "word/document.xml" in zf.namelist()
        doc_xml = zf.read("word/document.xml").decode("utf-8")
        ET.fromstring(doc_xml)
        for tok in FORBIDDEN_PROVENANCE_CLUTTER_TOKENS:
            assert tok not in doc_xml, f"Clutter {tok!r} in {res.docx_path.name}"

    # Standalone .tex and _tabular.tex have 9.5 pt booktabs and zero provenance clutter or internal spec codes
    tex_body = res.standalone_tex_path.read_text(encoding="utf-8")
    tab_body = res.tabular_tex_path.read_text(encoding="utf-8")
    csv_body = res.csv_path.read_text(encoding="utf-8")
    assert r"\usepackage{booktabs}" in tex_body
    assert "9.5pt" in tex_body
    assert r"\toprule" in tab_body and r"\bottomrule" in tab_body
    for tok in FORBIDDEN_PROVENANCE_CLUTTER_TOKENS:
        assert tok not in tex_body
        assert tok not in tab_body
    for label, blob in (
        (res.standalone_tex_path.name, tex_body),
        (res.tabular_tex_path.name, tab_body),
        (res.csv_path.name, csv_body),
        (res.docx_path.name, doc_xml),
    ):
        hit = INTERNAL_SPEC_CODE_RE.search(blob)
        assert hit is None, f"Leaked internal spec code {hit.group(0)!r} in {label}"


def test_vdw_tables_six_format_export_and_live_pdflatex_zero_overfull(tmp_path: Path) -> None:
    pdflatex = find_pdflatex()
    assert pdflatex.is_file()

    data_dir = _write_hcooh_hsh_data_dir(tmp_path / "data")
    out_dir = tmp_path / "out_vdw"
    results = export_vdw_tables(data_dir, out_dir, "hcooh-hsh", compile_pdf=True, pdflatex_bin=pdflatex)
    assert [r.table_id for r in results] == ["T1A", "T2A", "T3"]
    for res in results:
        _assert_clean_six_formats(res)

    # Also verify direct individual builders + compile_all_tables path
    out_direct = tmp_path / "out_direct"
    build_t1a(data_dir, out_direct, "hcooh-hsh")
    build_t2a(data_dir, out_direct, "hcooh-hsh")
    build_t3(data_dir, out_direct, "hcooh-hsh")
    compiled = compile_all_tables(out_direct, "hcooh-hsh", pdflatex_bin=pdflatex)
    assert len(compiled) == 3
    for cr in compiled:
        assert cr.passed is True
        assert cr.latex_errors == []
        assert cr.overfull_hboxes == []
        assert cr.max_overfull_pt == 0.0
        assert cr.page_count == 1


def test_l1_l7_tables_six_format_export_and_live_pdflatex_zero_overfull(tmp_path: Path) -> None:
    if not STAGED_L1L7_DATASOURCE.is_file():
        pytest.skip(f"Staged L1-L7 datasource not mounted: {STAGED_L1L7_DATASOURCE}")

    pdflatex = find_pdflatex()
    data_dir = tmp_path / "l1_l7_data"
    data_dir.mkdir()
    (data_dir / "l1_l7_datasource.json").write_text(
        STAGED_L1L7_DATASOURCE.read_text(encoding="utf-8"),
        encoding="utf-8",
        newline="\n",
    )

    out_dir = tmp_path / "out_l1_l7"
    results = export_l1_l7_tables(data_dir, out_dir, compile_pdf=True, pdflatex_bin=pdflatex)
    assert [r.table_id for r in results] == ["Table1_master", "Table3_challenge2"]
    for res in results:
        _assert_clean_six_formats(res)

    compiled = compile_all_l1l7_tables(out_dir, pdflatex_bin=pdflatex)
    assert all(c.passed and c.max_overfull_pt == 0.0 and c.page_count == 1 for c in compiled)


def test_run_pipeline_and_build_tables_cli_end_to_end(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    data_dir = _write_hcooh_hsh_data_dir(tmp_path / "data")

    # 1. CLI build-tables
    tbl_out = tmp_path / "cli_tables"
    rc_tbl = scribe_cli_main(
        [
            "build-tables",
            "--data-dir",
            str(data_dir),
            "--out-dir",
            str(tbl_out),
            "--campaign-slug",
            "hcooh-hsh",
            "--pathway",
            "vdw_topos",
        ]
    )
    assert rc_tbl == 0
    tbl_payload = json.loads(capsys.readouterr().out)
    assert tbl_payload["overall_passed"] is True
    assert len(tbl_payload["tables"]) == 3
    assert all(t["pdf_passed"] is True and t["max_overfull_pt"] == 0.0 for t in tbl_payload["tables"])

    # 1b. CLI build-tables exits non-zero if pdflatex reports a compile error / overfull
    bad_pdf_bin = tmp_path / "fail_pdflatex.bat"
    bad_pdf_bin.write_text("@echo ! LaTeX Error: forced failure\n@exit /b 1\n", encoding="utf-8")
    rc_fail = scribe_cli_main(
        [
            "build-tables",
            "--data-dir",
            str(data_dir),
            "--out-dir",
            str(tmp_path / "cli_tables_fail"),
            "--campaign-slug",
            "hcooh-hsh",
            "--pathway",
            "vdw_topos",
            "--tables",
            "T1A",
            "--pdflatex",
            str(bad_pdf_bin),
        ]
    )
    assert rc_fail == 1
    fail_payload = json.loads(capsys.readouterr().out)
    assert fail_payload["overall_passed"] is False

    # 2. Full 4-layer pipeline via Python & CLI
    pipe_out = tmp_path / "cli_pipeline"
    manifest = run_scribe_pipeline(
        data_dir=data_dir,
        out_dir=pipe_out,
        campaign_slug="hcooh-hsh",
        pathway="vdw_topos",
        compile_pdf=True,
        with_manuscript_starters=True,
    )
    assert manifest["schema"] == PUBLICATION_PACKAGE_SCHEMA
    assert manifest["overall_passed"] is True
    assert manifest["bundle_status"] == BundleStatus.AWAITING_HUMAN_VERIFICATION.value

    ledger_audit = validate_ledger(pipe_out / "figure_ledger.csv")
    assert ledger_audit["passed"] is True
    assert ledger_audit["row_count"] >= 18
    assert (pipe_out / "methods_starter.tex").is_file()
    assert (pipe_out / "experimental_starter.md").is_file()
    assert (pipe_out / "results_starter.tex").is_file()
    assert (pipe_out / "cochem_citations.bib").is_file()
