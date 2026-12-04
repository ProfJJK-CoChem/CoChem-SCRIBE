"""Canonical Registry for CoChem-SCRIBE v1.0 Modular Figure Archetypes (R1, R5–R10).

Exports ``FIGURE_ARCHETYPES`` mapping all 29 canonical archetype IDs across the
vdW (``vdw_topos``), FTMW methodology & auto-detected case studies
(``rotational_torq``), and Keratin-Enamel biomolecular interface
(``keratin_cure``) suites to their 4-layer modular tuple:

    ``(extract_fn, panel_fns, assemble_fn, pathway_id, companion_table_id)``

Legacy ``F_GEOM`` is explicitly retired per SRS R9 in favor of auto-detected
FTMW challenge case studies ``CS01``–``CS09``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, NamedTuple

from .ftmw import (
    assemble_l1_l7_fig1,
    assemble_l1_l7_fig3,
    panel_l1l7_fig1_a_rmsd,
    panel_l1l7_fig1_b_b0_acc,
    panel_l1l7_fig1_c_pareto,
    panel_l1l7_fig1_ribbon,
    panel_l1l7_fig3_a_doublewell,
    panel_l1l7_fig3_b_diagnostic,
    panel_l1l7_fig3_c_bands,
    verify_and_extract_l1_l7,
)
from .ftmw.case_studies import CS_DEFINITIONS, CS_ORDER, RETIRED_LEGACY_FIGURES, make_cs_handlers
from .keratin import (
    assemble_keratin_f2,
    assemble_keratin_f4,
    assemble_keratin_fig02a,
    keratin_f1_authentic,
    panel_f2_qm_vs_atr,
    panel_f4_nncls,
    panel_fig02a_packing,
    verify_and_extract_keratin_authentic,
)
from .vdw import (
    assemble_f1,
    assemble_f2,
    assemble_f3a,
    assemble_f3b,
    assemble_f3c,
    assemble_f4,
    assemble_f5,
    assemble_f6,
    assemble_f7,
    assemble_f8,
    assemble_f9,
    assemble_fs1,
    assemble_fs2,
    assemble_fs3,
    panel_f1_gallery,
    panel_f2_a_ladder,
    panel_f2_b_zpe,
    panel_f3a_a_polar,
    panel_f3a_b_3d,
    panel_f3a_c_valley,
    panel_f3b_a_polar,
    panel_f3b_b_3d,
    panel_f3b_c_valley,
    panel_f3c_a_2d_angles,
    panel_f3c_b_3d_angles,
    panel_f3c_c_valley_ts,
    panel_f4_a_3d,
    panel_f4_b_e2,
    panel_f4_c_ct,
    panel_f5_a_3d,
    panel_f5_b_igmh2d,
    panel_f5_c_led,
    panel_f6_a_parity,
    panel_f6_b_be_symlog,
    panel_f6_c_bland_altman,
    panel_f6_d_rank,
    panel_f7_a_pareto,
    panel_f7_b_walltime,
    panel_f8_a_spectra,
    panel_f8_b_quadrupole,
    panel_f9_vib,
    panel_fs1_sapt_led,
    panel_fs2_bsse_cbs,
    panel_fs3_a_jet_network,
    panel_fs3_b_isotopes,
    verify_and_extract_f1_f2,
    verify_and_extract_f3_com,
    verify_and_extract_f3_f8,
    verify_and_extract_f3c_angles,
    verify_and_extract_f4_f5,
    verify_and_extract_f6_f7,
    verify_and_extract_vdw_extended,
)


class FigureArchetype(NamedTuple):
    """4-layer modular figure archetype contract (R1)."""

    extract_fn: Callable[..., Any]
    panel_fns: tuple[Callable[..., Any], ...]
    assemble_fn: Callable[..., Any]
    pathway_id: str
    companion_table_id: str


RETIRED_ARCHETYPES: dict[str, str] = {
    name: "Retired per SRS R9 in favor of auto-detected FTMW challenge case studies CS01..CS09."
    for name in sorted(RETIRED_LEGACY_FIGURES)
}


def _build_registry() -> dict[str, FigureArchetype]:
    reg: dict[str, FigureArchetype] = {
        # --- Pathway: vdw_topos (14 canonical archetypes) ---
        "F1": FigureArchetype(
            extract_fn=verify_and_extract_f1_f2.extract_f1_f2_datasource,
            panel_fns=(panel_f1_gallery.render_f1_gallery,),
            assemble_fn=assemble_f1.assemble_f1,
            pathway_id="vdw_topos",
            companion_table_id="T1A",
        ),
        "F2": FigureArchetype(
            extract_fn=verify_and_extract_f1_f2.extract_f1_f2_datasource,
            panel_fns=(panel_f2_a_ladder.render_f2_a_ladder, panel_f2_b_zpe.render_f2_b_zpe),
            assemble_fn=assemble_f2.assemble_f2,
            pathway_id="vdw_topos",
            companion_table_id="T1A",
        ),
        "F3A": FigureArchetype(
            extract_fn=verify_and_extract_f3_com.extract_f3_com,
            panel_fns=(
                panel_f3a_a_polar.render_panel,
                panel_f3a_b_3d.render_panel,
                panel_f3a_c_valley.render_panel,
            ),
            assemble_fn=assemble_f3a.assemble_f3a,
            pathway_id="vdw_topos",
            companion_table_id="T1A",
        ),
        "F3B": FigureArchetype(
            extract_fn=verify_and_extract_f3_com.extract_f3_com,
            panel_fns=(
                panel_f3b_a_polar.render_panel,
                panel_f3b_b_3d.render_panel,
                panel_f3b_c_valley.render_panel,
            ),
            assemble_fn=assemble_f3b.assemble_f3b,
            pathway_id="vdw_topos",
            companion_table_id="T1A",
        ),
        "F3C": FigureArchetype(
            extract_fn=verify_and_extract_f3c_angles.verify_and_extract_f3c_angles,
            panel_fns=(
                panel_f3c_a_2d_angles.render_panel,
                panel_f3c_b_3d_angles.render_panel,
                panel_f3c_c_valley_ts.render_panel,
            ),
            assemble_fn=assemble_f3c.assemble_f3c,
            pathway_id="vdw_topos",
            companion_table_id="T1A",
        ),
        "F4": FigureArchetype(
            extract_fn=verify_and_extract_f4_f5.verify_and_extract,
            panel_fns=(panel_f4_a_3d.draw, panel_f4_b_e2.draw, panel_f4_c_ct.draw),
            assemble_fn=assemble_f4.assemble,
            pathway_id="vdw_topos",
            companion_table_id="T3",
        ),
        "F5": FigureArchetype(
            extract_fn=verify_and_extract_f4_f5.verify_and_extract,
            panel_fns=(panel_f5_a_3d.draw, panel_f5_b_igmh2d.draw, panel_f5_c_led.draw),
            assemble_fn=assemble_f5.assemble,
            pathway_id="vdw_topos",
            companion_table_id="T3",
        ),
        "F6": FigureArchetype(
            extract_fn=verify_and_extract_f6_f7.extract_f6_f7_datasource,
            panel_fns=(
                panel_f6_a_parity.draw_panel,
                panel_f6_b_be_symlog.draw_panel,
                panel_f6_c_bland_altman.draw_panel,
                panel_f6_d_rank.draw_panel,
            ),
            assemble_fn=assemble_f6.assemble_f6,
            pathway_id="vdw_topos",
            companion_table_id="T_STAT",
        ),
        "F7": FigureArchetype(
            extract_fn=verify_and_extract_f6_f7.extract_f6_f7_datasource,
            panel_fns=(panel_f7_a_pareto.draw_panel, panel_f7_b_walltime.draw_panel),
            assemble_fn=assemble_f7.assemble_f7,
            pathway_id="vdw_topos",
            companion_table_id="T_STAT",
        ),
        "F8": FigureArchetype(
            extract_fn=verify_and_extract_f3_f8.extract_all,
            panel_fns=(panel_f8_a_spectra.render_panel, panel_f8_b_quadrupole.render_panel),
            assemble_fn=assemble_f8.assemble_f8,
            pathway_id="vdw_topos",
            companion_table_id="T2A",
        ),
        "F9": FigureArchetype(
            extract_fn=verify_and_extract_vdw_extended.extract_datasource,
            panel_fns=(panel_f9_vib.render_vib_shifts, panel_f9_vib.render_electronic_correlation),
            assemble_fn=assemble_f9.assemble,
            pathway_id="vdw_topos",
            companion_table_id="T3_vib",
        ),
        "F_S1": FigureArchetype(
            extract_fn=verify_and_extract_vdw_extended.extract_datasource,
            panel_fns=(panel_fs1_sapt_led.render_led_bars, panel_fs1_sapt_led.render_sapt_crosscheck),
            assemble_fn=assemble_fs1.assemble,
            pathway_id="vdw_topos",
            companion_table_id="T3",
        ),
        "F_S2": FigureArchetype(
            extract_fn=verify_and_extract_vdw_extended.extract_datasource,
            panel_fns=(
                panel_fs2_bsse_cbs.render_binding_comparison,
                panel_fs2_bsse_cbs.render_bsse_edef_convergence,
            ),
            assemble_fn=assemble_fs2.assemble,
            pathway_id="vdw_topos",
            companion_table_id="T1B",
        ),
        "F_S3": FigureArchetype(
            extract_fn=verify_and_extract_vdw_extended.extract_datasource,
            panel_fns=(panel_fs3_a_jet_network.render_jet_network, panel_fs3_b_isotopes.render_isotopologues),
            assemble_fn=assemble_fs3.assemble,
            pathway_id="vdw_topos",
            companion_table_id="TS3",
        ),
        # --- Pathway: rotational_torq (L1-L7 + CS01..CS09, 11 canonical archetypes) ---
        "L1_FIG1": FigureArchetype(
            extract_fn=verify_and_extract_l1_l7.extract_l1_l7_datasource,
            panel_fns=(
                panel_l1l7_fig1_ribbon.draw_panel,
                panel_l1l7_fig1_a_rmsd.draw_panel,
                panel_l1l7_fig1_b_b0_acc.draw_panel,
                panel_l1l7_fig1_c_pareto.draw_panel,
            ),
            assemble_fn=assemble_l1_l7_fig1.assemble_fig1,
            pathway_id="rotational_torq",
            companion_table_id="L1_L7_T1",
        ),
        "L1_FIG3": FigureArchetype(
            extract_fn=verify_and_extract_l1_l7.extract_l1_l7_datasource,
            panel_fns=(
                panel_l1l7_fig3_a_doublewell.draw_panel,
                panel_l1l7_fig3_b_diagnostic.draw_panel,
                panel_l1l7_fig3_c_bands.draw_panel,
            ),
            assemble_fn=assemble_l1_l7_fig3.assemble_fig3,
            pathway_id="rotational_torq",
            companion_table_id="L1_L7_T3",
        ),
    }

    for cs_id in CS_ORDER:
        extract_fn, panel_fns, assemble_fn = make_cs_handlers(cs_id)
        reg[cs_id] = FigureArchetype(
            extract_fn=extract_fn,
            panel_fns=panel_fns,
            assemble_fn=assemble_fn,
            pathway_id="rotational_torq",
            companion_table_id=CS_DEFINITIONS[cs_id].companion_table_id,
        )

    # --- Pathway: keratin_cure (4 canonical authentic archetypes) ---
    reg["KER_F1"] = FigureArchetype(
        extract_fn=keratin_f1_authentic.load_xyz,
        panel_fns=(keratin_f1_authentic.render_f1,),
        assemble_fn=keratin_f1_authentic.render_f1,
        pathway_id="keratin_cure",
        companion_table_id="TK_ATR_5Region",
    )
    reg["KER_FIG02A"] = FigureArchetype(
        extract_fn=verify_and_extract_keratin_authentic.extract_all,
        panel_fns=(
            panel_fig02a_packing.plot_panel_a_hair_packing,
            panel_fig02a_packing.plot_panel_b_hap_packing,
            panel_fig02a_packing.plot_panel_c_saturation,
        ),
        assemble_fn=assemble_keratin_fig02a.build_fig02a,
        pathway_id="keratin_cure",
        companion_table_id="TK_ATR_5Region",
    )
    reg["KER_F2"] = FigureArchetype(
        extract_fn=verify_and_extract_keratin_authentic.extract_all,
        panel_fns=(
            panel_f2_qm_vs_atr.plot_panel_a_measured_experimental,
            panel_f2_qm_vs_atr.plot_panel_b_qm_fresnel_atr,
            panel_f2_qm_vs_atr.plot_panel_c_dispersion_and_pending,
        ),
        assemble_fn=assemble_keratin_f2.build_f2,
        pathway_id="keratin_cure",
        companion_table_id="TK_ATR_5Region",
    )
    reg["KER_F4"] = FigureArchetype(
        extract_fn=verify_and_extract_keratin_authentic.extract_all,
        panel_fns=(
            panel_f4_nncls.plot_panel_a_real_mixture_series,
            panel_f4_nncls.plot_panel_b_real_50_50_decomposition,
            panel_f4_nncls.plot_panel_c_real_calibration,
        ),
        assemble_fn=assemble_keratin_f4.build_f4,
        pathway_id="keratin_cure",
        companion_table_id="TK_ATR_5Region",
    )
    return reg


FIGURE_ARCHETYPES: dict[str, FigureArchetype] = _build_registry()


def get_archetype(archetype_id: str) -> FigureArchetype:
    """Resolve a canonical figure archetype ID, rejecting retired legacy IDs (``F_GEOM``)."""
    key = str(archetype_id).strip()
    if key in RETIRED_ARCHETYPES:
        raise ValueError(f"Archetype {key!r} is retired: {RETIRED_ARCHETYPES[key]}")
    if key not in FIGURE_ARCHETYPES:
        raise KeyError(f"Unknown figure archetype {key!r}; available: {sorted(FIGURE_ARCHETYPES)}")
    return FIGURE_ARCHETYPES[key]


def list_archetypes(pathway_id: str | None = None) -> list[str]:
    """Return canonical archetype IDs (optionally filtered by ``pathway_id``)."""
    if pathway_id is None:
        return list(FIGURE_ARCHETYPES.keys())
    return [k for k, v in FIGURE_ARCHETYPES.items() if v.pathway_id == pathway_id]
