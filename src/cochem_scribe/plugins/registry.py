"""9-Pathway CoChem-SCRIBE v1.0 plugin registry with dynamic `cochem_scribe.figures` discovery (R10)."""

from __future__ import annotations

import importlib
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from typing import Any

from cochem_scribe.tables.build_table_l1_l7_t1 import build_table1
from cochem_scribe.tables.build_table_l1_l7_t3 import build_table3
from cochem_scribe.tables.build_table_t1a import build_t1a
from cochem_scribe.tables.build_table_t2a import build_t2a
from cochem_scribe.tables.build_table_t3 import build_t3

PATHWAY_IDS: tuple[str, ...] = (
    "vdw_topos",
    "rotational_torq",
    "torsional_scan",
    "kinetics",
    "benchmark",
    "nmr_shift",
    "excited_lumos",
    "dynamics_pulse",
    "keratin_cure",
)


@dataclass(frozen=True)
class PathwayPlugin:
    """Declarative publication contract for one of the 9 CoChem research pathways."""

    pathway_id: str
    display_name: str
    ecosystem_modules: tuple[str, ...]
    figure_ids: tuple[str, ...]
    table_ids: tuple[str, ...]
    required_citations: tuple[str, ...]
    schema_contract: str
    default_campaign_slug: str
    aliases: tuple[str, ...] = ()
    study_role_default: str = "main_text"


@dataclass(frozen=True)
class TablePluginEntry:
    """Registered standalone booktabs table builder plugin."""

    table_id: str
    pathway_id: str
    title: str
    study_role: str
    scientific_claim: str
    builder_name: str
    aliases: tuple[str, ...] = ()
    builder_fn: Callable[..., Any] | None = field(default=None, repr=False, compare=False)

    def to_metadata(self) -> dict[str, Any]:
        return {
            "table_id": self.table_id,
            "pathway_id": self.pathway_id,
            "title": self.title,
            "study_role": self.study_role,
            "scientific_claim": self.scientific_claim,
            "builder_name": self.builder_name,
            "aliases": list(self.aliases),
            "available": self.builder_fn is not None,
        }


PATHWAY_PLUGINS: dict[str, PathwayPlugin] = {
    "vdw_topos": PathwayPlugin(
        pathway_id="vdw_topos",
        display_name="Non-Covalent / van der Waals Complexes (CoChem-TOPOS + BASE + BENCH)",
        ecosystem_modules=("CoChem-TOPOS", "CoChem-BASE", "CoChem-BENCH"),
        figure_ids=("F1", "F2", "F3A", "F3B", "F3C", "F4", "F5", "F6", "F7", "F8", "F9", "F_S1", "F_S2", "F_S3"),
        table_ids=("T1A", "T1B", "T2A", "T2B", "T3", "T_STAT"),
        required_citations=(
            "orca_v6",
            "revdsd_pbep86_d4",
            "dlpno_ccsd_t",
            "dlpno_led",
            "dft_d4",
            "helgaker_cbs",
            "boys_bernardi_cp",
            "multiwfn",
            "igmh",
            "qtaim",
            "nbo7",
            "gpu4pyscf",
            "mace_off23",
        ),
        schema_contract="cochem-energy-results/1.0",
        default_campaign_slug="hcooh-hsh",
        aliases=("vdw", "topos", "vdw_complexes"),
    ),
    "rotational_torq": PathwayPlugin(
        pathway_id="rotational_torq",
        display_name="High-Resolution Rotational / Microwave & Anharmonic Vibrational Spectroscopy (CoChem-TORQ + GEOM + SpycFit)",
        ecosystem_modules=("CoChem-TORQ", "CoChem-GEOM", "CoChem-SpycFit"),
        figure_ids=("L1_FIG1", "L1_FIG3", "CS01", "CS02", "CS03", "CS04", "CS05", "CS06", "CS07", "CS08", "CS09", "R1", "R2", "R3", "R4", "R5", "R6", "R7"),
        table_ids=("Table1_master", "Table3_challenge2", "TR1", "TR2", "TR3", "TR4"),
        required_citations=("cfour", "orca_v6", "spcat", "wb97x_v", "gpu4pyscf", "revdsd_pbep86_d4", "colbert_miller_dvr"),
        schema_contract="cochem-ftmw-l1-l7-pure-abinitio-benchmark/v2",
        default_campaign_slug="l1_l7_pure_abinitio",
        aliases=("l1_l7", "torq", "ftmw", "rotational"),
    ),
    "torsional_scan": PathwayPlugin(
        pathway_id="torsional_scan",
        display_name="Torsional PES, Active-Learning Scans & Large-Amplitude Tunneling (CoChem-SCAN + TORQ)",
        ecosystem_modules=("CoChem-SCAN", "CoChem-TORQ"),
        figure_ids=("S1", "S2", "S3", "S4", "S5"),
        table_ids=("TS1", "TS2", "TS3"),
        required_citations=("colbert_miller_dvr", "gpu4pyscf", "orca_v6"),
        schema_contract="cochem-energy-results/1.0",
        default_campaign_slug="torsional-scan",
        aliases=("scan", "pes", "dvr"),
    ),
    "kinetics": PathwayPlugin(
        pathway_id="kinetics",
        display_name="Reaction Mechanisms, Transition States & Microkinetics (CoChem-KINETIC + BASE)",
        ecosystem_modules=("CoChem-KINETIC", "CoChem-BASE"),
        figure_ids=("K1", "K2", "K3", "K4", "K5"),
        table_ids=("TK1", "TK2", "TK3"),
        required_citations=("orca_v6", "grimme_qrrho", "smd", "dlpno_ccsd_t"),
        schema_contract="cochem-kinetic-stationary/1",
        default_campaign_slug="reaction-kinetics",
        aliases=("kinetic", "mechanisms", "tst"),
    ),
    "benchmark": PathwayPlugin(
        pathway_id="benchmark",
        display_name="Electronic Structure & MLFF Method Benchmarking (CoChem-BENCH + EVAL + MAGE)",
        ecosystem_modules=("CoChem-BENCH", "CoChem-EVAL", "CoChem-MAGE"),
        figure_ids=("B1", "B2", "B3", "B4", "F6", "F7"),
        table_ids=("TB1", "TB2", "TB3", "T_STAT"),
        required_citations=("mace_off23", "aimnet2", "r2scan_3c", "wb97x_v", "helgaker_cbs", "dlpno_ccsd_t"),
        schema_contract="cochem-energy-results/1.0",
        default_campaign_slug="method-benchmark",
        aliases=("bench", "mlff", "eval"),
    ),
    "nmr_shift": PathwayPlugin(
        pathway_id="nmr_shift",
        display_name="NMR Chemical Shifts, Couplings & Stereochemical Assignment (CoChem-SHIFT)",
        ecosystem_modules=("CoChem-SHIFT",),
        figure_ids=("N1", "N2", "N3"),
        table_ids=("TN1", "TN2", "TN3"),
        required_citations=("giao", "orca_v6"),
        schema_contract="cochem-nmr-shifts/1",
        default_campaign_slug="nmr-assignment",
        aliases=("shift", "nmr"),
    ),
    "excited_lumos": PathwayPlugin(
        pathway_id="excited_lumos",
        display_name="Excited States, Optical Spectra & Photochemistry (CoChem-LUMOS)",
        ecosystem_modules=("CoChem-LUMOS",),
        figure_ids=("L1", "L2", "L3", "L4"),
        table_ids=("TL1", "TL2", "TL3"),
        required_citations=("orca_v6", "multiwfn"),
        schema_contract="cochem-excited-states/1",
        default_campaign_slug="excited-states",
        aliases=("lumos", "tddft", "photochemistry"),
    ),
    "dynamics_pulse": PathwayPlugin(
        pathway_id="dynamics_pulse",
        display_name="Ultrafast Dynamics, Coherent Control & Theoretical Mass Spectrometry (CoChem-PULSE + QCxMS)",
        ecosystem_modules=("CoChem-PULSE", "QCxMS"),
        figure_ids=("P1", "P2", "P3"),
        table_ids=("TP1", "TP2"),
        required_citations=("qcxms", "gfn2_xtb"),
        schema_contract="cochem-dynamics-pulse/1",
        default_campaign_slug="dynamics-pulse",
        aliases=("pulse", "qcxms", "dynamics"),
    ),
    "keratin_cure": PathwayPlugin(
        pathway_id="keratin_cure",
        display_name="Keratin-Enamel Biomolecular Interfaces & CURE/Undergraduate Research Packages (CoChem-CURE + LABS)",
        ecosystem_modules=("CoChem-CURE", "CoChem-LABS", "CoChem-ORACLE", "CoChem-SCRIBE"),
        figure_ids=("KER_F1", "KER_FIG02A", "KER_F2", "KER_F4"),
        table_ids=("KE_T1",),
        required_citations=("orca_v6", "gfn2_xtb", "multiwfn"),
        schema_contract="cochem-publication-package/1",
        default_campaign_slug="keratin-enamel",
        aliases=("keratin", "keratin_enamel", "cure", "labs"),
    ),
}

TABLE_PLUGINS: dict[str, TablePluginEntry] = {
    "T1A": TablePluginEntry(
        table_id="T1A",
        pathway_id="vdw_topos",
        title="Relative Conformational Energetics Across FF, SQM, MLFF, DFT, and WFT Levels",
        study_role="main_text",
        scientific_claim="Quantifies conformer ranking and relative electronic/ZPE energies across 13 method tiers anchored to DLPNO-CCSD(T1).",
        builder_name="cochem_scribe.tables.build_table_t1a:build_t1a",
        aliases=("vdw_T1A", "T1A_rel_energetics"),
        builder_fn=build_t1a,
    ),
    "T2A": TablePluginEntry(
        table_id="T2A",
        pathway_id="vdw_topos",
        title="Equilibrium and Ground-State Rotational Constants and Signed B_e Benchmark Errors",
        study_role="main_text",
        scientific_claim="Provides revDSD-PBEP86-D4 rotational constants, inertial defects, and signed B_e percentage errors across lower-cost levels.",
        builder_name="cochem_scribe.tables.build_table_t2a:build_t2a",
        aliases=("vdw_T2A", "T2A_rotational_constants"),
        builder_fn=build_t2a,
    ),
    "T3": TablePluginEntry(
        table_id="T3",
        pathway_id="vdw_topos",
        title="NBO 7 Donor-Acceptor, QTAIM Bond Critical Point, and DLPNO-CCSD(T) LED Analysis",
        study_role="main_text",
        scientific_claim="Decomposes non-covalent stabilization via NBO E(2), NPA charge transfer, QTAIM BCP topology, and DLPNO-LED.",
        builder_name="cochem_scribe.tables.build_table_t3:build_t3",
        aliases=("vdw_T3", "T3_nbo_qtaim_led"),
        builder_fn=build_t3,
    ),
    "Table1_master": TablePluginEntry(
        table_id="Table1_master",
        pathway_id="rotational_torq",
        title="Master L1-L7 Pure Ab Initio Hold-Out Rotational Spectroscopy Benchmark",
        study_role="main_text",
        scientific_claim="Compares hold-out transition RMSD and signed B_0 errors across tiers L1-L7 with ORACLE tier-regression flags.",
        builder_name="cochem_scribe.tables.build_table_l1_l7_t1:build_table1",
        aliases=("l1_l7_Table1", "Table1", "L1_L7_T1"),
        builder_fn=build_table1,
    ),
    "Table3_challenge2": TablePluginEntry(
        table_id="Table3_challenge2",
        pathway_id="rotational_torq",
        title="Challenge 2 (HCOOH-C4H6O) Band-Resolved Hold-Out RMSD and L3 1D-DVR/LAM Rescue",
        study_role="main_text",
        scientific_claim="Demonstrates L2 single-well VPT2 blow-up and L3 1D-DVR tunneling + Coriolis + LAM rescue across 84 hold-out transitions.",
        builder_name="cochem_scribe.tables.build_table_l1_l7_t3:build_table3",
        aliases=("l1_l7_Table3", "Table3", "L1_L7_T3"),
        builder_fn=build_table3,
    ),
}

_PATHWAY_ALIAS_LOOKUP: dict[str, str] = {}
for _pid, _plug in PATHWAY_PLUGINS.items():
    _PATHWAY_ALIAS_LOOKUP[_pid.lower()] = _pid
    for _alias in _plug.aliases:
        _PATHWAY_ALIAS_LOOKUP[_alias.lower().replace("-", "_")] = _pid


def resolve_pathway(name: str) -> PathwayPlugin:
    """Resolve a canonical 9-pathway plugin by ID or legacy alias."""
    norm = name.strip().lower().replace("-", "_")
    if norm in _PATHWAY_ALIAS_LOOKUP:
        return PATHWAY_PLUGINS[_PATHWAY_ALIAS_LOOKUP[norm]]
    raise ValueError(f"Unknown pathway {name!r}; valid pathways: {PATHWAY_IDS}")


def discover_figure_archetypes() -> dict[str, Any]:
    """Dynamically discover figure renderers exported by `cochem_scribe.figures.registry` when present.

    Returns a dictionary mapping archetype IDs to normalized metadata + callable entries so
    parallel figure plugins (e.g. `cochem_scribe.figures`) attach seamlessly with zero hard coupling.
    """
    try:
        mod = importlib.import_module("cochem_scribe.figures.registry")
    except ModuleNotFoundError:
        return {}
    raw_registry = getattr(mod, "FIGURE_ARCHETYPES", None)
    if not isinstance(raw_registry, dict):
        return {}

    discovered: dict[str, Any] = {}
    for archetype_id, spec in raw_registry.items():
        if isinstance(spec, dict):
            discovered[str(archetype_id)] = dict(spec)
        elif isinstance(spec, tuple) and len(spec) >= 5:
            extract_fn, panel_fns, assemble_fn, pathway_id, companion_table_id = spec[:5]
            discovered[str(archetype_id)] = {
                "archetype_id": str(archetype_id),
                "extract_fn": extract_fn,
                "panel_fns": list(panel_fns) if isinstance(panel_fns, list | tuple) else [panel_fns],
                "assemble_fn": assemble_fn,
                "pathway_id": str(pathway_id),
                "companion_table_id": str(companion_table_id) if companion_table_id else "NONE",
            }
        else:
            discovered[str(archetype_id)] = {
                "archetype_id": str(archetype_id),
                "pathway_id": getattr(spec, "pathway_id", "vdw_topos"),
                "companion_table_id": getattr(spec, "companion_table_id", "NONE"),
                "spec": spec,
            }
    return discovered


def discover_table_builders(pathway: str | None = None) -> dict[str, TablePluginEntry]:
    """Return built-in standalone booktabs table builders, optionally filtered by pathway."""
    if pathway is None or pathway.strip().lower() == "all":
        return dict(TABLE_PLUGINS)
    resolved = resolve_pathway(pathway).pathway_id
    return {k: v for k, v in TABLE_PLUGINS.items() if v.pathway_id == resolved}


def list_plugins(pathway: str | None = None) -> dict[str, Any]:
    """Return a JSON-serializable inventory of all 9 pathways, table plugins, and discovered figure plugins."""
    if pathway is not None and pathway.strip().lower() != "all":
        selected_pathways = [resolve_pathway(pathway)]
    else:
        selected_pathways = [PATHWAY_PLUGINS[pid] for pid in PATHWAY_IDS]

    selected_ids = {p.pathway_id for p in selected_pathways}
    fig_map = discover_figure_archetypes()
    tbl_map = discover_table_builders(pathway)

    fig_summary: dict[str, dict[str, Any]] = {}
    for fid, info in fig_map.items():
        raw_p = str(info.get("pathway_id", "vdw_topos"))
        try:
            norm_p = resolve_pathway(raw_p).pathway_id
        except ValueError:
            norm_p = raw_p
        if norm_p in selected_ids:
            fig_summary[fid] = {
                "archetype_id": fid,
                "pathway_id": norm_p,
                "companion_table_id": str(info.get("companion_table_id", "NONE")),
                "has_extractor": callable(info.get("extract_fn")),
                "has_assembler": callable(info.get("assemble_fn")),
            }

    return {
        "schema_version": "cochem-scribe-plugin-registry/1.0",
        "pathway_count": len(selected_pathways),
        "total_canonical_pathways": len(PATHWAY_IDS),
        "figures_plugin_loaded": len(fig_map) > 0,
        "discovered_figure_count": len(fig_summary),
        "registered_table_count": len(tbl_map),
        "pathways": [asdict(p) for p in selected_pathways],
        "tables": {k: v.to_metadata() for k, v in tbl_map.items()},
        "figures": fig_summary,
    }


__all__ = [
    "PATHWAY_IDS",
    "PATHWAY_PLUGINS",
    "TABLE_PLUGINS",
    "PathwayPlugin",
    "TablePluginEntry",
    "discover_figure_archetypes",
    "discover_table_builders",
    "list_plugins",
    "resolve_pathway",
]
