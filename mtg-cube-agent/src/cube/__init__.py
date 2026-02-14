"""
Cube parsing, analysis, design, and export.

Parameter normalization and archetype loading are available at package level.
"""

from .params import (
    RarityConstraint,
    TimePeriodConstraint,
    DesignParams,
    build_design_params,
    normalize_rarity,
    normalize_time_period,
    load_archetypes,
    get_archetype_ids,
    load_design_params_from_file,
)
from .parser import (
    parse_raw_text,
    parse_csv,
    parse_list,
    detect_format,
    resolve_cube_list,
    load_and_resolve,
)
from .analyzer import (
    CurveReport,
    ColorReport,
    TypeReport,
    CubeReport,
    analyze_curve,
    analyze_colors,
    analyze_types,
    analyze_cube,
    analyze,
)
from .metrics import (
    tag_card_with_archetypes,
    compute_archetype_support,
    find_redundancy,
    find_power_outliers,
    suggest_possible_cuts,
)
from .design import (
    slot_targets,
    fill_slots,
    get_design_pool,
    design_cube,
)
from .export_csv import export_cube_to_csv

__all__ = [
    "RarityConstraint",
    "TimePeriodConstraint",
    "DesignParams",
    "build_design_params",
    "normalize_rarity",
    "normalize_time_period",
    "load_archetypes",
    "get_archetype_ids",
    "load_design_params_from_file",
    "parse_raw_text",
    "parse_csv",
    "parse_list",
    "detect_format",
    "resolve_cube_list",
    "load_and_resolve",
    "CurveReport",
    "ColorReport",
    "TypeReport",
    "CubeReport",
    "analyze_curve",
    "analyze_colors",
    "analyze_types",
    "analyze_cube",
    "analyze",
    "tag_card_with_archetypes",
    "compute_archetype_support",
    "find_redundancy",
    "find_power_outliers",
    "suggest_possible_cuts",
    "slot_targets",
    "fill_slots",
    "get_design_pool",
    "design_cube",
    "export_cube_to_csv",
]
