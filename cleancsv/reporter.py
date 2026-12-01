"""Change report serialization (CSV, JSON, Markdown) and summary analytics."""

from __future__ import annotations

import json
from collections import Counter
from typing import Any, Dict, List

import pandas as pd

from .models import ChangeRecord, CleaningResult


def changes_to_dataframe(changes: List[ChangeRecord]) -> pd.DataFrame:
    """Convert change log list into a structured Pandas DataFrame."""
    cols = [
        "row_index",
        "column",
        "original_value",
        "cleaned_value",
        "category",
        "rule",
        "status",
        "confidence",
        "note",
    ]
    if not changes:
        return pd.DataFrame(columns=cols)
    return pd.DataFrame([c.to_dict() for c in changes], columns=cols)


def export_change_report_csv(changes: List[ChangeRecord]) -> str:
    """Serialize the change report as CSV text."""
    return changes_to_dataframe(changes).to_csv(index=False)


def export_change_report_json(result: CleaningResult) -> str:
    """Serialize summary statistics + full change log as formatted JSON."""
    payload = {
        "project": "CLEANCSV",
        "summary": result.summary_stats,
        "quality_score": {
            "before": result.quality_score_before,
            "after": result.quality_score_after,
        },
        "ambiguous_dates": result.ambiguous_dates,
        "name_clusters": result.name_clusters,
        "changes": [c.to_dict() for c in result.changes],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def export_change_report_markdown(result: CleaningResult) -> str:
    """Generate a clean, human-readable Markdown audit report."""
    s = result.summary_stats
    lines: List[str] = [
        "# CLEANCSV — Data Cleaning & Change Audit Report",
        "",
        "## Executive Summary",
        f"- **Original Rows:** {s['rows_before']}",
        f"- **Cleaned Rows:** {s['rows_after']}",
        f"- **Blank Rows Removed:** {s['blank_rows_removed']}",
        f"- **Duplicate Rows Removed:** {s['duplicates_removed']}",
        f"- **Total Changes Logged:** {s['total_changes']}",
        f"- **Flagged Items for Review:** {s['flagged_count']}",
        f"- **Data Quality Score:** {result.quality_score_before:.1f}% → **{result.quality_score_after:.1f}%**",
        "",
        "## Changes by Category",
        "| Category | Count |",
        "| :--- | ---: |",
    ]
    for cat, cnt in s["changes_by_category"].items():
        lines.append(f"| {cat} | {cnt} |")

    if result.ambiguous_dates:
        lines.extend([
            "",
            "## Ambiguous Dates Detected",
            "| Row | Column | Original | DMY Option | MDY Option | Applied |",
            "| ---: | :--- | :--- | :--- | :--- | :--- |",
        ])
        for ad in result.ambiguous_dates:
            lines.append(
                f"| {ad['row_index']} | {ad['column']} | `{ad['original_value']}` | "
                f"{ad['dmy_interpretation']} | {ad['mdy_interpretation']} | **{ad['applied_value']}** ({ad['applied_order']}) |"
            )

    if result.name_clusters:
        lines.extend(["", "## Fuzzy Name Spelling Clusters"])
        for col, clusters in result.name_clusters.items():
            lines.append(f"### Column: `{col}`")
            for canonical, variants in clusters.items():
                lines.append(f"- **{canonical}** ← {', '.join(f'`{v}`' for v in variants)}")

    lines.extend([
        "",
        "## Detailed Change Log",
        "| Row | Column | Original | Cleaned | Category | Status | Note |",
        "| ---: | :--- | :--- | :--- | :--- | :--- | :--- |",
    ])
    for c in result.changes:
        orig = str(c.original_value).replace("|", "\\|")
        clean = str(c.cleaned_value).replace("|", "\\|")
        note = str(c.note).replace("|", "\\|")
        lines.append(
            f"| {c.row_index} | {c.column} | `{orig}` | `{clean}` | {c.category} | {c.status} | {note} |"
        )
    return "\n".join(lines) + "\n"


def compute_summary_stats(
    rows_before: int,
    rows_after: int,
    changes: List[ChangeRecord],
) -> Dict[str, Any]:
    """Compute aggregated metrics for UI cards, charts, and reports."""
    by_cat = Counter(c.category for c in changes)
    by_status = Counter(c.status for c in changes)
    by_col = Counter(c.column for c in changes if c.column != "__ROW__")

    return {
        "rows_before": rows_before,
        "rows_after": rows_after,
        "rows_removed": rows_before - rows_after,
        "blank_rows_removed": by_cat.get("blank_row", 0),
        "duplicates_removed": by_cat.get("duplicate", 0),
        "dates_cleaned": by_cat.get("date", 0),
        "phones_cleaned": by_cat.get("phone", 0),
        "names_cleaned": by_cat.get("name", 0),
        "whitespace_cleaned": by_cat.get("whitespace", 0),
        "total_changes": len(changes),
        "cleaned_count": by_status.get("cleaned", 0),
        "flagged_count": by_status.get("flagged", 0),
        "removed_count": by_status.get("removed", 0),
        "changes_by_category": dict(by_cat),
        "changes_by_column": dict(by_col),
    }
