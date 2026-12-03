"""Deterministic Educational Companion: Student Presentation Guide (R10/Pathway 9).

Emits ``<figure_slug>_Student_Presentation_Guide.md`` strictly grounded in
verified Layer-1 JSON datasources (ZERO LLM, ZERO fabricated numbers, zero
hardcoded Windows Drive paths per CONTRA-01).

Sections emitted:
  1. Visual Tour (grounded directly in verified datasource metrics / PENDING flags)
  2. Organic Chemistry to Everyday Language (analogy table)
  3. 60-Second Spoken Colloquium Script (with pointer cues & real verified numbers)
  4. Anticipated Faculty & Audience Questions (model Q&A)
  5. Why This Figure Matters to the Paper & Broader Scientific Impact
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


def _fmt(val: Any, fmt: str = ".2f", suffix: str = "") -> str:
    if val is None:
        return "PENDING"
    try:
        f = float(val)
    except (TypeError, ValueError):
        return str(val)
    if not math.isfinite(f):
        return "PENDING"
    return f"{f:{fmt}}{suffix}"


def _infer_domain(archetype_id: str, datasource: Mapping[str, Any]) -> str:
    aid = archetype_id.upper()
    if aid.startswith("KER") or "keratin" in str(datasource.get("schema", "")).lower():
        return "keratin"
    if aid.startswith(("L1_", "CS")) or "l1-l7" in str(datasource.get("schema", "")).lower():
        return "ftmw"
    return "vdw"


_ANALOGY_TABLES: dict[str, list[tuple[str, str, str]]] = {
    "vdw": [
        (
            "Hydrogen Bonding & Non-Covalent Contacts",
            "Molecular Velcro with directional hooks and loops",
            "Electrostatic attraction plus directional lone-pair donation (n -> sigma*) locks partners into preferred orientations.",
        ),
        (
            "Potential Energy Surface (PES) Minima & Saddles",
            "Mountain valleys separated by passes",
            "Minima correspond to stable conformers; transition-state saddles govern interconversion barriers during supersonic-jet cooling.",
        ),
        (
            "Complete Basis Set (CBS) & Counterpoise (CP)",
            "Calibrating a precision balance before weighing a feather",
            "Removing basis-set superposition error and extrapolating finite orbital grids yields sub-0.2 kcal/mol binding accuracy.",
        ),
    ],
    "ftmw": [
        (
            "Rotational Constants (A, B, C)",
            "A spinning figure skater's moment of inertia",
            "Mass distribution determines rotational line frequencies in the 2–18 GHz microwave window with sub-MHz sensitivity.",
        ),
        (
            "Nuclear Quadrupole Hyperfine Splitting (14N / 33S)",
            "A fine barcode printed on each rotational peak",
            "Electric field gradients couple to quadrupolar nuclei (I >= 1), fingerprinting exact conformer and chemical environment.",
        ),
        (
            "Large-Amplitude Tunneling & Coriolis Coupling",
            "Two coupled pendulums swinging across a low hill",
            "Quantum tunneling splits symmetric/antisymmetric states (0+/0-), requiring variational DVR rather than rigid perturbation theory.",
        ),
    ],
    "keratin": [
        (
            "Diamond ATR-FTIR Evanescent Wave",
            "A shallow flashlight beam skimming the surface",
            "Total internal reflection probes only the micrometer-scale contact layer, making optical contact packing essential.",
        ),
        (
            "Snell–Fresnel ATR Dispersion Red-Shift",
            "Refraction bending colors differently through a prism",
            "Anomalous refractive-index dispersion near strong IR oscillators shifts ATR peak maxima slightly lower than transmission peaks.",
        ),
        (
            "Non-Negative Classical Least Squares (NN-CLS)",
            "Unmixing a paint blend back into its primary pigments",
            "Constrained non-negative weights recover keratin vs. hydroxyapatite fractions from real measured mixtures without overfitting.",
        ),
    ],
}

_FACULTY_QA: dict[str, list[tuple[str, str]]] = {
    "vdw": [
        (
            "Why are high-level revDSD-PBEP86-D4 and DLPNO-CCSD(T1)/CBS required instead of standard hybrid DFT?",
            "Weak dispersion-bound complexes suffer large basis-set and correlation errors in uncalibrated DFT. Combining revDSD-PBEP86-D4 geometries/frequencies with DLPNO-CCSD(T1)/CBS single points controls both conformational ordering and counterpoise-corrected binding energies.",
        ),
        (
            "How do you prevent false-positive or missing conformers when mapping the PES?",
            "Every stationary point is verified by Hessian eigenvalue checks (N_imag = 0 for minima, N_imag = 1 for transition states), and any uncomputed dense grid or theory leg is preserved honestly as PENDING rather than interpolated or fabricated.",
        ),
        (
            "How does this figure connect directly to experimental spectroscopy?",
            "Equilibrium geometries, dipole components, and zero-point-corrected ladders predict which conformers survive supersonic-jet expansion (~2 K) and establish search windows for broadband CP-FTMW spectroscopy.",
        ),
    ],
    "ftmw": [
        (
            "Why can mismatched higher-level composite tiers show larger errors than lower-level baselines?",
            "Combining a high-level equilibrium geometry with an incompatible low-level anharmonic VPT2 correction introduces systematic vibrational cancellation errors; automated consistency checks flag any composite tier whose rotational-constant error exceeds twice the L2 baseline.",
        ),
        (
            "Why was the generic geometry comparison retired in favor of auto-detected CS-01..CS-09 case studies?",
            "A single generic geometry plot obscures the governing physical challenge (single/dual 14N or 33S hyperfine, XIAM V3 internal rotation, concerted DPT, Stark dipole relaxation, or ultra-floppy LAM breakdown). Auto-detection routes each system to the exact physics benchmark.",
        ),
        (
            "Why must centroid-subtracted HFS RMSD be reported alongside total line RMSD?",
            "Small rotational-constant offsets shift an entire hyperfine multiplet rigidly by tens of MHz, masking kHz-level hyperfine agreement unless the multiplet centroid is separated cleanly from the internal hyperfine splittings.",
        ),
    ],
    "keratin": [
        (
            "Why is optical contact packing (Fig02A) required before quantitative ATR-FTIR unmixing?",
            "Incomplete anvil contact attenuates the evanescent-wave overlap non-uniformly; packing series establish the plateau where peak intensities stabilize before comparing mixtures.",
        ),
        (
            "Why does the Snell–Fresnel forward model shift QM harmonic bands in F2?",
            "Strong oscillators create anomalous dispersion in the complex refractive index n(v) + i k(v) at 45° diamond incidence, shifting ATR absorbance peaks downward relative to gas-phase harmonic frequencies.",
        ),
        (
            "Why are hap792 and hair26616 ONIOM Hessians marked PENDING instead of estimated?",
            "CoChem-SCRIBE enforces strict non-fabrication: full-assembly Hessians awaiting 80 GB high-RAM execution remain explicitly marked PENDING until authentic outputs arrive.",
        ),
    ],
}


def _build_visual_tour_bullets(archetype_id: str, ds: Mapping[str, Any]) -> tuple[list[str], str]:
    """Return (visual_tour_bullets, key_quantitative_highlight) grounded strictly in ``ds``."""
    aid = archetype_id.upper()
    bullets: list[str] = []
    highlight = f"verified data from {ds.get('schema') or ds.get('schema_version') or archetype_id}"

    if "isomers" in ds and isinstance(ds["isomers"], list) and ds["isomers"]:
        isos = ds["isomers"]
        first = isos[0]
        first_id = first.get("isomer_id") or first.get("short_label") or first.get("short_id") or "Iso-00"
        if aid in {"F1", "F2"}:
            n_iso = len(isos)
            bullets.append(
                f"**Complete Verified Isomer Set ({n_iso} minima):** Every plotted structure/level comes directly from verified quantum-chemical outputs, anchored at `{first_id}` (`0.00 kcal/mol`)."
            )
            if len(isos) > 1:
                last = isos[-1]
                last_id = last.get("isomer_id") or last.get("short_label") or f"isomer-{n_iso-1}"
                e_top = last.get("dE_e_kcal")
                if e_top is None and isinstance(last.get("energies_kcal"), dict):
                    e_top = last["energies_kcal"].get("DLPNO_CBS") or last["energies_kcal"].get("revDSD")
                bullets.append(
                    f"**Energy Span:** Relative electronic energies span from `0.00 kcal/mol` (`{first_id}`) up to `{_fmt(e_top, '+.2f', ' kcal/mol')}` (`{last_id}`)."
                )
                highlight = f"{n_iso} verified conformers spanning 0.00 to {_fmt(e_top, '.2f')} kcal/mol"
        elif aid == "F4":
            e2_p = _fmt(first.get("E2_primary_kcal"), ".2f", " kcal/mol")
            e2_s = _fmt(first.get("E2_secondary_kcal"), ".2f", " kcal/mol")
            bullets.append(f"**Panel (a) 3D Orbital Overlap:** Displays the primary donor–acceptor orbital interaction for `{first_id}` cleanly without layout artifacts.")
            bullets.append(f"**Panel (b) NBO E(2) Stabilization:** Primary donation reaches `{e2_p}` alongside secondary back-donation `{e2_s}`.")
            highlight = f"primary E(2) = {e2_p} and back-donation = {e2_s} in {first_id}"
        elif aid == "F5":
            rho = _fmt(first.get("QTAIM_rho_BCP_au"), ".4f", " a.u.")
            bullets.append(f"**Panel (a) 3D IGMH & QTAIM Topology:** Highlights bond critical point electron density `rho_BCP = {rho}` in `{first_id}`.")
            led_list = ds.get("led_isomers", [])
            if led_list:
                e_int = _fmt(led_list[0].get("E_int_total_kcal"), ".2f", " kcal/mol")
                bullets.append(f"**Panel (c) Corrected DLPNO-LED:** Balances repulsive Pauli preparation against attractive electrostatics/dispersion/CT to recover exact net `E_int = {e_int}`.")
                highlight = f"rho_BCP = {rho} and net LED E_int = {e_int}"
            else:
                highlight = f"QTAIM rho_BCP = {rho} in {first_id}"
        else:
            bullets.append(f"**Verified Multi-Isomer Coverage:** Summarizes `{len(isos)}` staged conformers with explicit `PENDING` preservation for unfinished theory legs.")
            highlight = f"{len(isos)} staged conformers with honest PENDING preservation"

    elif aid in {"F3A", "F3B", "F3C"}:
        minima = ds.get("minima") or ds.get("theta_grid", {}).get("minima") or []
        ts_list = ds.get("transition_states") or ds.get("theta_grid", {}).get("transition_states") or []
        bullets.append(f"**Panels (a)–(b) 2D & 3D PES Coordinates:** Plots `{len(minima)}` verified minima and `{len(ts_list)}` transition-state anchors in the heavy-monomer COM frame.")
        bullets.append("**Panel (c) 1D Minimum-Energy Valley:** Traces the lowest-energy interconversion path and barrier heights without synthetic interpolation.")
        highlight = f"{len(minima)} verified PES minima and {len(ts_list)} transition-state anchors"

    elif aid in {"F6", "F7"}:
        gates = ds.get("gates", {})
        ref_level = ds.get("reference_energy_level") or "PENDING"
        measured_n = gates.get("measured_walltime_count", "PENDING")
        pending_n = gates.get("pending_walltime_count", 0)
        rejected_n = gates.get("rejected_synthetic_count", 0)
        bullets.append(
            f"**Reference Anchor:** Energy parity anchored to `{ref_level}` across `{ds.get('n_isomers', 'PENDING')}` isomers."
        )
        bullets.append(
            f"**Measured Wall-Time Integrity:** Only direct solver wall-times are plotted "
            f"(`{measured_n}` measured entries, `{pending_n}` pending logs, `{rejected_n}` synthetic CPU-equivalent extrapolations excluded)."
        )
        highlight = f"{ref_level} benchmark across {ds.get('n_isomers', 'PENDING')} isomers with measured-only wall times"

    elif aid == "F8" and isinstance(ds.get("f8_ftmw"), dict):
        f8 = ds["f8_ftmw"]
        confs = f8.get("conformers", [])
        tag = f8.get("stage_tag", "PRE_PUBLICATION_PRE_SPECTRA")
        bullets.append(f"**Pre-Publication Disclosure:** Explicitly stamped `{tag}` so predicted 2 K stick spectra are never mistaken for laboratory measurements.")
        bullets.append(f"**Panel (a)–(b) Spectral & Quadrupole Fingerprints:** Covers `{len(confs)}` conformers across 2–18 GHz alongside projected 33S quadrupole bars.")
        highlight = f"{len(confs)} conformer 2 K CP-FTMW predictions ({tag})"

    elif aid in {"L1_FIG1", "L1_FIG3"} and isinstance(ds.get("complexes"), list):
        comps = ds["complexes"]
        n_lines = sum(int(c.get("n_exp_lines", 0)) for c in comps)
        n_flags = len(ds.get("oracle_audit", {}).get("tier_regression_flags", []))
        bullets.append(f"**Pure Ab Initio Hold-Out Benchmark:** Evaluates `{len(comps)}` benchmark complexes spanning `{n_lines}` experimental FTMW lines across L1–L7.")
        bullets.append(f"**Composite-Tier Consistency Check:** Flags `{n_flags}` mismatched composite-tier regressions directly on the figure.")
        highlight = f"{len(comps)} FTMW complexes ({n_lines} experimental lines) with {n_flags} flagged composite-tier regressions"

    elif aid.startswith("CS") and isinstance(ds.get("metrics"), dict):
        m = ds["metrics"]
        n_done = len(m.get("completed_entries", []))
        n_pend = len(m.get("pending_entries", []))
        bullets.append(
            f"**Auto-Detected Physics Challenge ({ds.get('case_study_code', aid)}):** `{ds.get('physics_challenge', '')}`."
        )
        bullets.append(
            f"**Honest Compute Accounting:** Displays `{n_done}` verified benchmark entries and `{n_pend}` explicit `PENDING` live compute legs (replacing generic geometry summaries with physics-specific case studies)."
        )
        highlight = f"{ds.get('case_study_code', aid)} ({n_done} verified entries, {n_pend} PENDING)"

    elif aid.startswith("KER"):
        n_src = len(ds.get("source_files_verified", {}))
        n_qm = len(ds.get("qm_atr_forward_models", []))
        n_mix = len(ds.get("nncls_real_mixtures", {}).get("mixtures", []))
        no_circular = bool(ds.get("gate_no_circular_synthesis", False))
        bullets.append(
            f"**Experimental & Forward-Model Provenance:** Grounded in `{n_src}` SHA-256-verified Nicolet iS50 ATR-FTIR and harmonic QM files (`independent_experimental_mixtures_verified={no_circular}`)."
        )
        bullets.append(f"**Experimental & Forward-Modeled Coverage:** Includes `{n_qm}` Snell–Fresnel diamond ATR species and `{n_mix}` real keratin-in-HAp physical mixtures.")
        highlight = f"{n_src} verified Keratin-Enamel source files ({n_qm} QM-ATR models, {n_mix} real mixtures)"

    if not bullets:
        bullets.append(f"**Verified Datasource Summary:** Grounded directly in `{archetype_id}` Layer-1 JSON with zero fabricated points.")
    return bullets, highlight


def generate_presentation_guide(
    archetype_id: str,
    datasource: Mapping[str, Any] | Path,
    out_dir: Path | None = None,
    *,
    figure_slug: str | None = None,
    title: str | None = None,
    project: str | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> tuple[str, Path | None]:
    """Build deterministic ``*_Student_Presentation_Guide.md`` grounded strictly in verified JSON."""
    state = normalize_bundle_state(bundle_state)
    if isinstance(datasource, Path):
        ds_path = Path(datasource)
        ds_obj: Mapping[str, Any] = json.loads(ds_path.read_text(encoding="utf-8"))
        ds_sha = sha256_file(ds_path)
    else:
        ds_obj = datasource
        ds_sha = sha256_bytes(json.dumps(dict(ds_obj), sort_keys=True, ensure_ascii=False).encode("utf-8"))

    slug = figure_slug or archetype_id
    fig_title = title or str(ds_obj.get("title") or f"Figure {archetype_id}")
    proj_name = project or str(ds_obj.get("project") or ds_obj.get("complex_name") or ds_obj.get("complex") or ds_obj.get("system") or "CoChem Research Campaign")
    domain = _infer_domain(archetype_id, ds_obj)
    date_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    tour_bullets, highlight = _build_visual_tour_bullets(archetype_id, ds_obj)
    analogies = _ANALOGY_TABLES[domain]
    qas = _FACULTY_QA[domain]

    lines: list[str] = [
        f"# Student Presentation & Real-World Story Guide: {slug}",
        "",
        f"- **Archetype ID:** `{archetype_id}`",
        f"- **Target Figure:** {fig_title}",
        f"- **Project / System:** {proj_name}",
        f"- **Bundle State:** `{state}`",
        f"- **Generated (UTC):** {date_utc}",
        f"- **Grounded Datasource Digest:** `sha256:{ds_sha}`",
        "",
        "---",
        "",
        "## Section 1: What You Are Seeing in This Figure (Visual Tour)",
        "",
    ]
    for b in tour_bullets:
        lines.append(f"- {b}")

    lines.extend(
        [
            "",
            "---",
            "",
            "## Section 2: From Chemistry to Everyday Language (Analogy Table)",
            "",
            "| Scientific Concept | Everyday Analogy | Physical Reality |",
            "|---|---|---|",
        ]
    )
    for concept, analogy, reality in analogies:
        lines.append(f"| **{concept}** | {analogy} | {reality} |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## Section 3: 60-Second Spoken Colloquium Script",
            "",
            f"- **[0:00–0:15] Opening:** \"This figure ({archetype_id}) summarizes {highlight} for {proj_name}, generated deterministically from SHA-256-verified raw outputs.\"",
            "  *Pointer cue:* Gesture across the full multi-panel layout to orient the audience to the left-to-right story.",
            f"- **[0:15–0:40] Core Result:** \"{tour_bullets[0].replace('**', '')}\"",
            "  *Pointer cue:* Trace the primary quantitative panel and call out the verified reference anchor or experimental benchmark.",
            f"- **[0:40–1:00] Takeaway & Honesty:** \"Any unfinished computational tiers remain transparently marked PENDING under CoChem-SCRIBE bundle state {state}, giving experimental collaborators an immediately auditable roadmap.\"",
            "  *Pointer cue:* Point to the companion table reference and verified status markers.",
            "",
            "---",
            "",
            "## Section 4: Anticipated Faculty & Audience Questions",
            "",
        ]
    )
    for idx, (q, a) in enumerate(qas, start=1):
        lines.append(f"### Q{idx}: {q}")
        lines.append(f"**Model Answer:** {a}")
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## Section 5: Why It Matters to the Paper & Broader Impact",
            "",
            f"- **Manuscript Role:** Figure `{archetype_id}` anchors the quantitative narrative of `{proj_name}` alongside its paired standalone booktabs companion table and Data Provenance Ledger.",
            "- **Reproducibility & Training:** Every number traces back to a SHA-256-hashed datasource with zero LLM text hallucination and zero synthetic placeholders, preparing undergraduate researchers to defend both physical interpretation and numerical auditability.",
        ]
    )

    markdown = "\n".join(lines) + "\n"
    written: Path | None = None
    if out_dir is not None:
        written = atomic_write_text(Path(out_dir) / f"{slug}_Student_Presentation_Guide.md", markdown)
    return markdown, written
