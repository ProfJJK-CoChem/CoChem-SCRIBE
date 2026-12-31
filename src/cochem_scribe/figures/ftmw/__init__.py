"""CoChem-SCRIBE v1.0 FTMW methodology figure suite (L1–L7 & auto-detected CS-01..CS-09)."""

from __future__ import annotations

from .case_studies import (
    CS_DEFINITIONS,
    CS_ORDER,
    RETIRED_LEGACY_FIGURES,
    CaseStudyDefinition,
    CaseStudyTriggerResult,
    assemble_case_study,
    assert_f_geom_retired,
    detect_ftmw_case_studies,
    extract_case_study_datasource,
    make_cs_handlers,
)

__all__ = [
    "CS_DEFINITIONS",
    "CS_ORDER",
    "RETIRED_LEGACY_FIGURES",
    "CaseStudyDefinition",
    "CaseStudyTriggerResult",
    "assemble_case_study",
    "assert_f_geom_retired",
    "detect_ftmw_case_studies",
    "extract_case_study_datasource",
    "make_cs_handlers",
]
