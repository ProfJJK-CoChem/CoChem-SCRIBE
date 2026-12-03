"""CoChem-SCRIBE v1.0: modular verified-output scientific publication suite, tables, ledger & provenance."""

from __future__ import annotations

from . import ledger, manuscript, plugins, schema, style, tables
from .manuscript import build_manuscript_starters, generate_citations_bundle
from .plugins import PATHWAY_IDS, list_plugins, resolve_pathway, run_scribe_pipeline
from .provider import VERSION, scribe_provider
from .register import (
    FarIRExclusionError,
    audit_farir_exclusion,
    build_in_scope_register_manifest,
    verify_source_register,
)
from .renderers import render_geom_comparison, render_kinetic_rxn_profile, sha256_file
from .schema import (
    ENERGY_RESULTS_COLUMNS,
    PUBLICATION_PACKAGE_SCHEMA,
    BundleState,
    BundleStatus,
    ByteSpanProvenance,
    PublicationPackageManifest,
)
from .style import pubstyle
from .tables import (
    compile_all_l1l7_tables,
    compile_all_tables,
    export_l1_l7_tables,
    export_table_six_formats,
    export_vdw_tables,
)

__version__ = VERSION

__all__ = [
    "ENERGY_RESULTS_COLUMNS",
    "PATHWAY_IDS",
    "PUBLICATION_PACKAGE_SCHEMA",
    "BundleState",
    "BundleStatus",
    "ByteSpanProvenance",
    "FarIRExclusionError",
    "PublicationPackageManifest",
    "__version__",
    "audit_farir_exclusion",
    "build_in_scope_register_manifest",
    "build_manuscript_starters",
    "compile_all_l1l7_tables",
    "compile_all_tables",
    "export_l1_l7_tables",
    "export_table_six_formats",
    "export_vdw_tables",
    "generate_citations_bundle",
    "ledger",
    "list_plugins",
    "manuscript",
    "plugins",
    "pubstyle",
    "render_geom_comparison",
    "render_kinetic_rxn_profile",
    "resolve_pathway",
    "run_scribe_pipeline",
    "schema",
    "scribe_provider",
    "sha256_file",
    "style",
    "tables",
    "verify_source_register",
]
