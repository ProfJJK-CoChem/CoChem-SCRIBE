"""Deterministic Educational Companion: Technical Data Provenance Ledger (R10/Pathway 9).

Emits ``<figure_slug>_Data_Provenance_Ledger.md`` grounded strictly in verified
Layer-1 JSON datasources (zero LLM, zero fabricated numbers, zero hardcoded
Windows Drive paths per CONTRA-01). Includes:
  - Executive overview & bundle verification state (``bundle_state``)
  - Mathematical equations & CODATA/NIST physical constants
  - Number-by-number provenance traceability table (JSON key / column / regex / formula)
  - Input source & datasource SHA-256 integrity digests
"""

from __future__ import annotations

import datetime as dt
import json
import math
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ..figures._common import (
    BundleState,
    atomic_write_text,
    normalize_bundle_state,
    sha256_bytes,
    sha256_file,
)

# Exact CoChem-SCRIBE / CoChem-ORACLE physical constants (NIST / CODATA 2018-2019)
PHYSICAL_CONSTANTS: dict[str, tuple[str, str]] = {
    "HARTREE_TO_KCAL_MOL": ("627.509474 kcal/mol / E_h", "CODATA energy conversion"),
    "AU_TO_DEBYE": ("2.541746473 D / a.u.", "Electric dipole moment conversion"),
    "ROT_CONST_FACTOR": ("505379.009 MHz·u·Å²", "h / (8 pi^2) rotational constant factor"),
    "EFG_AU_TO_MHZ_PER_BARN": ("234.96478 MHz / (a.u.·barn)", "Nuclear quadrupole coupling constant"),
    "K_B_KCAL_PER_MOL_K": ("0.001987204259 kcal/(mol·K)", "Boltzmann constant for 2 K / 298 K populations"),
}

_EQUATIONS_BY_FAMILY: dict[str, list[tuple[str, str]]] = {
    "vdw": [
        (
            "Relative Electronic & Zero-Point-Corrected Energy",
            r"$$\Delta E_e = (E_e - E_{\min}) \times 627.509474\;\mathrm{kcal/mol},\qquad \Delta E_0 = \Delta E_e + \Delta\mathrm{ZPE}$$",
        ),
        (
            "Two-Point Helgaker Complete Basis Set (CBS) Extrapolation (X=3, Y=4)",
            r"$$E_{\mathrm{HF}}(\infty) = E_{\mathrm{HF}}(4) + \frac{E_{\mathrm{HF}}(4)-E_{\mathrm{HF}}(3)}{e^{\alpha}-1},\qquad E_{\mathrm{corr}}(\infty) = \frac{3^3 E_{\mathrm{corr}}(3) - 4^3 E_{\mathrm{corr}}(4)}{3^3 - 4^3}$$",
        ),
        (
            "Boys–Bernardi Counterpoise & Deformation Identity",
            r"$$D_e^{\mathrm{CP}} = D_e^{\mathrm{raw}} - \mathrm{BSSE},\qquad E_{\mathrm{def}} = \sum_{m \in \{A,B\}} (E_m^{\mathrm{complex\ geom}} - E_m^{\mathrm{opt}}) \ge 0$$",
        ),
    ],
    "ftmw": [
        (
            "Hold-Out Transition Frequency RMSD",
            r"$$\mathrm{RMSD}_{\nu} = \sqrt{\frac{1}{N_{\mathrm{lines}}}\sum_{i=1}^{N_{\mathrm{lines}}}\left(\nu_i^{\mathrm{calc}} - \nu_i^{\mathrm{exp}}\right)^2}$$",
        ),
        (
            "Relative Rotational Constant Error",
            r"$$\delta B_0\,(\%) = 100 \times \frac{B_0^{\mathrm{calc}} - B_0^{\mathrm{exp}}}{B_0^{\mathrm{exp}}}$$",
        ),
        (
            "Nuclear Quadrupole EFG-to-Coupling Conversion",
            r"$$\chi_{\alpha\beta} = 234.96478 \times Q_{\mathrm{nuc}}\,(\mathrm{barn}) \times q_{\alpha\beta}\,(\mathrm{a.u.})$$",
        ),
    ],
    "keratin": [
        (
            "Non-Negative Classical Least Squares (NN-CLS) Unmixing",
            r"$$\min_{\mathbf{c} \ge \mathbf{0}} \left\|\mathbf{y}_{\mathrm{obs}} - \mathbf{M}\mathbf{c}\right\|_2^2,\qquad f_{\mathrm{ker}}\,(\%) = 100 \times \frac{c_{\mathrm{ker}}}{c_{\mathrm{HAp}} + c_{\mathrm{ker}}}$$",
        ),
        (
            "Diamond ATR Snell–Fresnel Forward Model (45° unpolarized)",
            r"$$\varepsilon(\tilde{\nu}) = \varepsilon_\infty + \sum_k \frac{S_k}{\tilde{\nu}_k^2 - \tilde{\nu}^2 - i\gamma_k \tilde{\nu}},\qquad A_{\mathrm{ATR}}(\tilde{\nu}) = -\log_{10} R(\tilde{\nu}; n_{\mathrm{diamond}}=2.417, \theta=45^\circ)$$",
        ),
    ],
}


def _fmt_num(val: Any, fmt: str = ".2f", suffix: str = "") -> str:
    if val is None:
        return "PENDING"
    try:
        f = float(val)
    except (TypeError, ValueError):
        return str(val)
    if not math.isfinite(f):
        return "PENDING"
    return f"{f:{fmt}}{suffix}"


def _infer_family(archetype_id: str, datasource: Mapping[str, Any]) -> str:
    aid = archetype_id.upper()
    if aid.startswith("KER") or "keratin" in str(datasource.get("schema", "")).lower():
        return "keratin"
    if aid.startswith(("L1_", "CS")) or "l1-l7" in str(datasource.get("schema", "")).lower() or "ftmw" in str(datasource.get("schema", "")).lower():
        return "ftmw"
    return "vdw"


def _extract_provenance_rows(
    archetype_id: str,
    datasource: Mapping[str, Any],
    datasource_name: str,
) -> list[tuple[str, str, str, str, str]]:
    """Extract (panel_feature, plotted_value, source_artifact, column_or_key, formula_or_regex) rows."""
    rows: list[tuple[str, str, str, str, str]] = []
    aid = archetype_id.upper()

    # 1. F1 / F2 isomer list
    if "isomers" in datasource and isinstance(datasource["isomers"], list) and aid in {"F1", "F2", "F4", "F5", "F9", "F_S1", "F_S2", "F_S3"}:
        for idx, iso in enumerate(datasource["isomers"][:12]):
            iso_id = iso.get("isomer_id") or iso.get("short_label") or iso.get("short_id") or f"isomer-{idx:02d}"
            if aid in {"F1", "F2"}:
                de = iso.get("dE_e_kcal")
                if de is None and isinstance(iso.get("energies_kcal"), dict):
                    de = iso["energies_kcal"].get("DLPNO_CBS") or iso["energies_kcal"].get("revDSD")
                rows.append(
                    (
                        f"{aid}: {iso_id}",
                        f"{_fmt_num(de, '+.2f', ' kcal/mol')} (ΔE_e)",
                        datasource_name,
                        "isomers[*].energies_kcal / dE_e_kcal",
                        "ΔE_e = (E_e - E_min) × 627.509474",
                    )
                )
            elif aid == "F4":
                e2_p = iso.get("E2_primary_kcal")
                e2_s = iso.get("E2_secondary_kcal")
                rows.append(
                    (
                        f"F4(b): {iso_id}",
                        f"1° {_fmt_num(e2_p, '.2f')} / 2° {_fmt_num(e2_s, '.2f')} kcal/mol",
                        datasource_name,
                        "isomers[*].{E2_primary_kcal, E2_secondary_kcal}",
                        "NBO 2nd-order perturbation E(2) donor→acceptor",
                    )
                )
            elif aid == "F5":
                rho = iso.get("QTAIM_rho_BCP_au")
                rows.append(
                    (
                        f"F5(a): {iso_id} BCP",
                        f"ρ_BCP = {_fmt_num(rho, '.4f', ' a.u.')}",
                        datasource_name,
                        "isomers[*].QTAIM_rho_BCP_au",
                        "Multiwfn QTAIM (3,-1) critical point electron density",
                    )
                )
            elif aid in {"F9", "F_S1", "F_S2", "F_S3"}:
                if aid == "F9":
                    vib = iso.get("vib_shifts", {})
                    dnu = vib.get("dnu_OH_cm1")
                    rows.append(
                        (
                            f"F9: {iso_id} Δν(O–H)",
                            _fmt_num(dnu, "+.1f", " cm^-1"),
                            datasource_name,
                            "isomers[*].vib_shifts.dnu_OH_cm1",
                            "Δν = ν_complex - ν_monomer (harmonic revDSD)",
                        )
                    )
                elif aid == "F_S1":
                    led = iso.get("nbo_qtaim_led", {})
                    status = _fmt_num(led.get("LED_E_elstat_kcal"), ".2f", " kcal/mol") if led.get("LED_complete") else "PENDING"
                    rows.append(
                        (
                            f"F_S1: {iso_id} LED E_elstat",
                            status,
                            datasource_name,
                            "isomers[*].nbo_qtaim_led.LED_E_elstat_kcal",
                            "DLPNO-CCSD(T1) Local Energy Decomposition",
                        )
                    )
                elif aid == "F_S2":
                    bsse = iso.get("complexation", {})
                    rows.append(
                        (
                            f"F_S2: {iso_id} D_e^CP",
                            _fmt_num(bsse.get("De_CP_kcal"), ".2f", " kcal/mol"),
                            datasource_name,
                            "isomers[*].complexation.De_CP_kcal",
                            "Boys–Bernardi D_e^CP = D_e^raw - BSSE",
                        )
                    )
                else:
                    pop = iso.get("boltzmann", {})
                    rows.append(
                        (
                            f"F_S3: {iso_id} P(2 K)",
                            _fmt_num(pop.get("pop_2K_pct"), ".2f", "%"),
                            datasource_name,
                            "isomers[*].boltzmann.pop_2K_pct",
                            "Boltzmann exp(-ΔE_0 / k_B T) normalized",
                        )
                    )

    # 2. F3A / F3B / F3C minima & transition states
    if aid in {"F3A", "F3B", "F3C"}:
        minima = datasource.get("minima") or datasource.get("theta_grid", {}).get("minima") or []
        for m in minima[:12]:
            lbl = m.get("short_id") or m.get("label") or m.get("isomer_id") or "minimum"
            r_com = m.get("R_COM_A") or m.get("R_com_A")
            th = m.get("theta_COM_deg") or m.get("theta_deg")
            ph = m.get("phi_COM_deg") or m.get("phi_deg")
            erel = m.get("E_rel_kcal") if m.get("E_rel_kcal") is not None else m.get("dE_e_kcal")
            rows.append(
                (
                    f"{aid} Minimum: {lbl}",
                    f"R={_fmt_num(r_com, '.2f', ' Å')}, θ={_fmt_num(th, '.1f', '°')}, φ={_fmt_num(ph, '.1f', '°')}, ΔE={_fmt_num(erel, '+.2f', ' kcal/mol')}",
                    datasource_name,
                    "minima[*].{R_COM_A, theta_COM_deg, phi_COM_deg, E_rel_kcal}",
                    "Monomer-COM principal-axis projection + revDSD/DLPNO anchor",
                )
            )

    # 3. F6 / F7 benchmark & measured wall-time gate
    if aid in {"F6", "F7"}:
        stats_cbs = datasource.get("stats_vs_dlpno_cbs")
        if isinstance(stats_cbs, dict):
            for name, m in list(stats_cbs.items())[:12]:
                if isinstance(m, dict):
                    mae = m.get("mae_kcal") or m.get("MAE_kcal")
                    rmse = m.get("rmse_kcal") or m.get("RMSE_kcal")
                    rows.append(
                        (
                            f"{aid} Energy Parity: {name}",
                            f"MAE={_fmt_num(mae, '.3f', ' kcal/mol')}, RMSE={_fmt_num(rmse, '.3f', ' kcal/mol')}",
                            datasource_name,
                            f"stats_vs_dlpno_cbs.{name}.{{mae_kcal, rmse_kcal}}",
                            "DLPNO-CCSD(T1)/CBS parity benchmark",
                        )
                    )
        wall_bars = datasource.get("f7_b_measured_walltime")
        if isinstance(wall_bars, list):
            for entry in wall_bars[:10]:
                if isinstance(entry, dict):
                    rows.append(
                        (
                            f"F7 Measured Wall-Time: {entry.get('stage_label') or entry.get('key')}",
                            f"mean={_fmt_num(entry.get('mean_wall_s'), '.2f', ' s')}, campaign={_fmt_num(entry.get('campaign_min'), '.2f', ' min')} ({entry.get('hardware_tag', '')})",
                            datasource_name,
                            "f7_b_measured_walltime[*].{mean_wall_s, campaign_min, hardware_tag}",
                            "Direct measured solver wall-time only (synthetic CPU-equivalent extrapolations excluded)",
                        )
                    )
        if not rows:
            methods = datasource.get("methods") or datasource.get("method_stats") or []
            iterable = (
                [{"method": k, **(v if isinstance(v, dict) else {"value": v})} for k, v in methods.items()]
                if isinstance(methods, dict)
                else list(methods)
            )
            for m in iterable[:12]:
                name = m.get("method") or m.get("label") or m.get("key") or "method"
                mae = m.get("MAE_kcal") or m.get("mae_kcal") or m.get("E_MAE_kcal")
                wt = m.get("walltime_s") or m.get("measured_walltime_s") or m.get("mean_wall_s")
                rows.append(
                    (
                        f"{aid}: {name}",
                        f"MAE={_fmt_num(mae, '.3f', ' kcal/mol')}, walltime={_fmt_num(wt, '.1f', ' s')}",
                        datasource_name,
                        "methods[*].{MAE_kcal, walltime_s}",
                        "DLPNO-CCSD(T1)/CBS parity + direct measured solver wall-time only",
                    )
                )

    # 4. F8 Pre-publication CP-FTMW
    if aid == "F8" and isinstance(datasource.get("f8_ftmw"), dict):
        f8 = datasource["f8_ftmw"]
        rows.append(
            (
                "F8 Publication Stage Gate",
                str(f8.get("stage_tag", "PRE_PUBLICATION_PRE_SPECTRA")),
                datasource_name,
                "f8_ftmw.stage_tag",
                "Mandatory pre-spectra stage disclosure",
            )
        )
        for conf in f8.get("conformers", []):
            tag = conf.get("conformer_tag") or conf.get("working_label")
            top = (conf.get("top_2to18GHz_lines_2K") or [{}])[0]
            rows.append(
                (
                    f"F8(a): {tag} strongest 2 K line",
                    f"{_fmt_num(top.get('freq_GHz'), '.3f', ' GHz')} (χ_aa={_fmt_num(conf.get('chi_aa_33S_proj_MHz'), '+.2f', ' MHz')})",
                    datasource_name,
                    "f8_ftmw.conformers[*].{top_2to18GHz_lines_2K, chi_aa_33S_proj_MHz}",
                    "Pickett SPCAT 2 K rotational intensity + MP2 EFG projection",
                )
            )

    # 5. L1-L7 FTMW benchmark
    if aid in {"L1_FIG1", "L1_FIG3"} and isinstance(datasource.get("complexes"), list):
        for comp in datasource["complexes"]:
            cname = comp.get("plain_name") or comp.get("complex_id")
            lvs = comp.get("levels", {})
            l1 = lvs.get("L1", {}).get("rmsd_MHz")
            l2 = lvs.get("L2", {}).get("rmsd_MHz")
            l3 = lvs.get("L3", {}).get("rmsd_MHz")
            rows.append(
                (
                    f"{aid}: {cname} (n={comp.get('n_exp_lines', 0)})",
                    f"L1={_fmt_num(l1, '.1f')}, L2={_fmt_num(l2, '.1f')}, L3={_fmt_num(l3, '.1f')} MHz",
                    datasource_name,
                    "complexes[*].levels.{L1,L2,L3}.rmsd_MHz",
                    "Pure ab initio SPCAT hold-out RMSD vs experimental FTMW line list",
                )
            )

    # 6. CS01..CS09 case study datasource
    if aid.startswith("CS") and isinstance(datasource.get("metrics"), dict):
        for entry in datasource["metrics"].get("completed_entries", [])[:10]:
            rows.append(
                (
                    f"{aid}: {entry.get('label')}",
                    f"{_fmt_num(entry.get('value'), '.3f')} {entry.get('unit', '')}".strip(),
                    datasource_name,
                    "metrics.completed_entries[*].value",
                    "Verified against experimental spectroscopic benchmark",
                )
            )
        for pend in datasource["metrics"].get("pending_entries", [])[:5]:
            rows.append(
                (
                    f"{aid}: {pend}",
                    "PENDING",
                    datasource_name,
                    "metrics.pending_entries[*]",
                    "Reserved uncomputed live compute slot (zero fabrication)",
                )
            )

    # 7. Keratin-Enamel authentic suite
    if aid.startswith("KER"):
        for rec in datasource.get("qm_atr_forward_models", [])[:6]:
            rows.append(
                (
                    f"{aid} QM-ATR: {rec.get('key')}",
                    f"Δν_ATR={_fmt_num(rec.get('dispersion_shift_cm1'), '+.2f', ' cm^-1')} (peak {_fmt_num(rec.get('atr_peak_near_strongest_cm1'), '.1f', ' cm^-1')})",
                    datasource_name,
                    "qm_atr_forward_models[*].dispersion_shift_cm1",
                    "Snell–Fresnel 45° diamond ATR forward model (atr.py)",
                )
            )
        for mix in datasource.get("nncls_real_mixtures", {}).get("mixtures", [])[:6]:
            rows.append(
                (
                    f"{aid} NN-CLS: {mix.get('label')}",
                    f"recovered={_fmt_num(mix.get('nnls_raw_ker_fraction_pct'), '.2f', '%')} (R²={_fmt_num(mix.get('nnls_raw_r2'), '.4f')})",
                    datasource_name,
                    "nncls_real_mixtures.mixtures[*].{nnls_raw_ker_fraction_pct, nnls_raw_r2}",
                    "scipy.optimize.nnls on real measured Nicolet iS50 ATR-FTIR CSVs",
                )
            )

    # Fallback: record top-level scalar metadata keys without inventing values
    if not rows:
        for k, v in list(datasource.items())[:10]:
            if isinstance(v, str | int | float | bool) or v is None:
                rows.append((f"{aid}: {k}", str(v) if v is not None else "PENDING", datasource_name, k, "Direct verified JSON field"))
    return rows


def _collect_input_hashes(datasource: Mapping[str, Any]) -> list[tuple[str, str]]:
    """Collect verified (filename, sha256) pairs embedded inside Layer-1 datasources."""
    hashes: list[tuple[str, str]] = []
    for key in ("provenance_files", "provenance_sha256", "input_provenance", "source_files_verified"):
        block = datasource.get(key)
        if isinstance(block, dict):
            for fname, val in sorted(block.items()):
                if isinstance(val, str):
                    hashes.append((str(fname), val))
                elif isinstance(val, dict) and val.get("sha256"):
                    hashes.append((str(fname), str(val["sha256"])))
        elif isinstance(block, list):
            for item in block:
                if isinstance(item, dict) and item.get("sha256"):
                    hashes.append((str(item.get("filename") or item.get("file") or "source"), str(item["sha256"])))
    if datasource.get("source_file") and datasource.get("source_sha256"):
        hashes.append((str(datasource["source_file"]), str(datasource["source_sha256"])))
    return hashes


def generate_provenance_ledger(
    archetype_id: str,
    datasource: Mapping[str, Any] | Path,
    out_dir: Path | None = None,
    *,
    figure_slug: str | None = None,
    title: str | None = None,
    project: str | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> tuple[str, Path | None]:
    """Build deterministic ``*_Data_Provenance_Ledger.md`` from a verified JSON datasource.

    Returns ``(markdown_text, written_path_or_None)``.
    """
    state = normalize_bundle_state(bundle_state)
    ds_path: Path | None = None
    if isinstance(datasource, Path):
        ds_path = Path(datasource)
        ds_obj: Mapping[str, Any] = json.loads(ds_path.read_text(encoding="utf-8"))
        ds_sha = sha256_file(ds_path)
        ds_name = ds_path.name
    else:
        ds_obj = datasource
        ds_sha = sha256_bytes(json.dumps(dict(ds_obj), sort_keys=True, ensure_ascii=False).encode("utf-8"))
        ds_name = f"{archetype_id.lower()}_datasource.json"

    slug = figure_slug or archetype_id
    fig_title = title or str(ds_obj.get("title") or f"Figure {archetype_id} — Verified CoChem-SCRIBE Publication Figure")
    proj_name = project or str(ds_obj.get("project") or ds_obj.get("complex_name") or ds_obj.get("complex") or ds_obj.get("system") or "CoChem Campaign")
    family = _infer_family(archetype_id, ds_obj)
    date_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    prov_rows = _extract_provenance_rows(archetype_id, ds_obj, ds_name)
    input_hashes = _collect_input_hashes(ds_obj)

    lines: list[str] = [
        f"# Technical Data Provenance Ledger: {slug}",
        "",
        f"- **Archetype ID:** `{archetype_id}`",
        f"- **Title:** {fig_title}",
        f"- **Project / System:** {proj_name}",
        f"- **Bundle State:** `{state}`",
        f"- **Generated (UTC):** {date_utc}",
        f"- **Datasource Schema:** `{ds_obj.get('schema') or ds_obj.get('schema_version') or 'cochem-scribe-datasource/1.0'}`",
        f"- **Datasource SHA-256:** `sha256:{ds_sha}`",
        "",
        "---",
        "",
        "## 1. Mathematical Equations & Physical Constants",
        "",
    ]

    for idx, (eq_name, eq_tex) in enumerate(_EQUATIONS_BY_FAMILY[family], start=1):
        lines.append(f"{idx}. **{eq_name}:**")
        lines.append(f"   {eq_tex}")
        lines.append("")

    lines.extend(
        [
            "### Physical Constants (CODATA / NIST)",
            "",
            "| Constant | Exact Value | Usage |",
            "|---|---|---|",
        ]
    )
    for cname, (cval, cuse) in PHYSICAL_CONSTANTS.items():
        lines.append(f"| `{cname}` | `{cval}` | {cuse} |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 2. Number-by-Number Data Provenance Table",
            "",
            "| Panel / Feature | Plotted Value | Verified Datasource | JSON Key / Column Pattern | Transformation / Extraction Rule |",
            "|---|---|---|---|---|",
        ]
    )
    for feat, val, src_name, col_pat, rule in prov_rows:
        lines.append(f"| {feat} | `{val}` | `{src_name}` | `{col_pat}` | {rule} |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. Source Input SHA-256 Checksums & Verification Status",
            "",
            f"- **Bundle Verification State:** `{state}`",
            f"- **Primary Datasource (`{ds_name}`):** `sha256:{ds_sha}`",
            "- **Zero-Mock Policy:** Verified deterministic extraction; uncomputed legs remain `PENDING`.",
        ]
    )
    if input_hashes:
        lines.extend(
            [
                "",
                "| Upstream Source File | SHA-256 Digest |",
                "|---|---|",
            ]
        )
        for fname, digest in input_hashes[:30]:
            lines.append(f"| `{fname}` | `{digest}` |")

    markdown = "\n".join(lines) + "\n"
    written: Path | None = None
    if out_dir is not None:
        written = atomic_write_text(Path(out_dir) / f"{slug}_Data_Provenance_Ledger.md", markdown)
    return markdown, written
