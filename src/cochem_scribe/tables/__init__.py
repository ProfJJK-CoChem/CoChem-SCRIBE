"""CoChem-SCRIBE v1.0 standalone booktabs tables & 6-format publication exporter (R4)."""

from __future__ import annotations

from .build_table_l1_l7_t1 import (
    L1L7_T1_COLUMNS,
    build_table1,
    generate_l1_l7_table1_tabular,
    l1_l7_t1_to_dataframe,
)
from .build_table_l1_l7_t3 import (
    L1L7_T3_COLUMNS,
    build_table3,
    generate_l1_l7_table3_tabular,
    l1_l7_t3_to_dataframe,
)
from .build_table_t1a import (
    T1A_COLUMNS,
    T1A_HEADERS,
    build_t1a,
    generate_t1a_tabular,
    t1a_records_to_dataframe,
)
from .build_table_t2a import (
    T2A_COLUMNS,
    T2A_HEADERS,
    build_t2a,
    generate_t2a_tabular,
    t2a_records_to_dataframe,
)
from .build_table_t3 import (
    T3_COLUMNS,
    T3_HEADERS,
    build_t3,
    generate_t3_tabular,
    t3_records_to_dataframe,
)
from .compiler import (
    L1L7_TABLE_SPECS,
    TABLE_SPECS,
    CompileResult,
    build_standalone_wrapper_tex,
    compile_all_l1l7_tables,
    compile_all_tables,
    compile_single_l1l7_table,
    compile_single_table,
    compile_tabular_to_pdf,
    find_pdflatex,
    parse_latex_log,
)
from .exporter import (
    TableExportResult,
    escape_latex,
    export_l1_l7_tables,
    export_table_six_formats,
    export_vdw_tables,
    infer_unit_and_format,
    write_clean_docx,
    write_clean_xlsx,
)
from .extract import (
    compute_non_dominated_pareto,
    evaluate_l1_l7_oracle_gates,
    extract_l1_l7_datasource,
    extract_tables_datasource,
)

__all__ = [
    "L1L7_T1_COLUMNS",
    "L1L7_T3_COLUMNS",
    "L1L7_TABLE_SPECS",
    "T1A_COLUMNS",
    "T1A_HEADERS",
    "T2A_COLUMNS",
    "T2A_HEADERS",
    "T3_COLUMNS",
    "T3_HEADERS",
    "TABLE_SPECS",
    "CompileResult",
    "TableExportResult",
    "build_standalone_wrapper_tex",
    "build_t1a",
    "build_t2a",
    "build_t3",
    "build_table1",
    "build_table3",
    "compile_all_l1l7_tables",
    "compile_all_tables",
    "compile_single_l1l7_table",
    "compile_single_table",
    "compile_tabular_to_pdf",
    "compute_non_dominated_pareto",
    "escape_latex",
    "evaluate_l1_l7_oracle_gates",
    "export_l1_l7_tables",
    "export_table_six_formats",
    "export_vdw_tables",
    "extract_l1_l7_datasource",
    "extract_tables_datasource",
    "find_pdflatex",
    "generate_l1_l7_table1_tabular",
    "generate_l1_l7_table3_tabular",
    "generate_t1a_tabular",
    "generate_t2a_tabular",
    "generate_t3_tabular",
    "infer_unit_and_format",
    "l1_l7_t1_to_dataframe",
    "l1_l7_t3_to_dataframe",
    "parse_latex_log",
    "t1a_records_to_dataframe",
    "t2a_records_to_dataframe",
    "t3_records_to_dataframe",
    "write_clean_docx",
    "write_clean_xlsx",
]
