"""Data models and configuration classes for CLEANCSV."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional
import pandas as pd


@dataclass
class ChangeRecord:
    """Single atomic change or flagged warning recorded during CSV cleaning."""

    row_index: int  # 1-based data row number in original CSV (excluding header)
    column: str  # Column name or "__ROW__" for row-level operations
    original_value: str
    cleaned_value: str
    category: str  # blank_row | whitespace | date | phone | name | duplicate
    rule: str  # Specific rule applied
    status: str = "cleaned"  # cleaned | flagged | removed
    confidence: float = 1.0
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CleaningConfig:
    """User-configurable cleaning rules (built for flexibility & sprint twists)."""

    # Date settings
    date_preference: str = "DMY"  # "DMY", "MDY", "INFER", or "FLAG_ONLY"
    date_output_format: str = "%Y-%m-%d"
    flag_ambiguous_dates: bool = True

    # Phone settings
    default_country_code: str = "+91"
    default_region: str = "IN"
    phone_output_format: str = "E164_SPACED"  # "E164" (+919876543210) or "E164_SPACED" (+91 98765 43210)

    # Name fuzzy matching settings
    name_similarity_threshold: int = 86  # 0-100
    normalize_name_case: bool = True
    name_overrides: Dict[str, str] = field(default_factory=dict)

    # Duplicate settings
    remove_duplicates: bool = True
    duplicate_keep: str = "first"  # "first" or "last"
    duplicate_subset: Optional[List[str]] = None

    # Blank row & whitespace settings
    remove_blank_rows: bool = True
    trim_whitespace: bool = True
    null_markers: List[str] = field(
        default_factory=lambda: ["", "na", "n/a", "null", "none", "nan", "-"]
    )

    # Column classification overrides: {col_name: "date"|"phone"|"name"|"email"|"numeric"|"text"|"ignore"}
    column_overrides: Dict[str, str] = field(default_factory=dict)

    # Date cell overrides: {"row_index:column": "YYYY-MM-DD"}
    date_cell_overrides: Dict[str, str] = field(default_factory=dict)


@dataclass
class InspectionReport:
    """Metadata and initial data quality profile of an uploaded CSV."""

    encoding: str
    delimiter: str
    row_count: int
    column_count: int
    columns: List[str]
    column_types: Dict[str, str]
    column_confidences: Dict[str, float]
    missing_cells: int
    completely_blank_rows: int
    exact_duplicate_rows: int
    sample_rows: List[Dict[str, Any]] = field(default_factory=list)
    quality_score_before: float = 0.0


@dataclass
class CleaningResult:
    """Complete output of a CLEANCSV pipeline run."""

    original_df: pd.DataFrame
    cleaned_df: pd.DataFrame
    inspection: InspectionReport
    changes: List[ChangeRecord]
    name_clusters: Dict[str, Dict[str, List[str]]]  # col -> {canonical: [variants]}
    ambiguous_dates: List[Dict[str, Any]]
    flagged_issues: List[ChangeRecord]
    quality_score_before: float
    quality_score_after: float
    summary_stats: Dict[str, Any]
