"""CoChem-SCRIBE v1.0 9-pathway plugin registry and 4-layer pipeline orchestrator (R1, R10)."""

from __future__ import annotations

from .pipeline import discover_stage_scripts, run_scribe_pipeline, run_script_pipeline
from .registry import (
    PATHWAY_IDS,
    PATHWAY_PLUGINS,
    TABLE_PLUGINS,
    PathwayPlugin,
    TablePluginEntry,
    discover_figure_archetypes,
    discover_table_builders,
    list_plugins,
    resolve_pathway,
)

__all__ = [
    "PATHWAY_IDS",
    "PATHWAY_PLUGINS",
    "TABLE_PLUGINS",
    "PathwayPlugin",
    "TablePluginEntry",
    "discover_figure_archetypes",
    "discover_stage_scripts",
    "discover_table_builders",
    "list_plugins",
    "resolve_pathway",
    "run_scribe_pipeline",
    "run_script_pipeline",
]
