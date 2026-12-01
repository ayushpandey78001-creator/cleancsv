"""End-to-end CSV cleaning pipeline orchestrator."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import re

import pandas as pd

from .date_cleaner import clean_date_value, infer_column_date_order
from .inspector import inspect_csv
from .models import ChangeRecord, CleaningConfig, CleaningResult
from .name_cleaner import clean_name_column
from .phone_cleaner import clean_phone_value
from .reporter import (
    compute_summary_stats,
    export_change_report_csv,
    export_change_report_json,
    export_change_report_markdown,
)


class CleanCSVPipeline:
    """Modular, auditable CSV cleaning pipeline for PS 08: Messy CSV Cleaner."""

    def __init__(self, config: Optional[CleaningConfig] = None) -> None:
        self.config = config or CleaningConfig()

    def run_bytes(self, raw_bytes: bytes) -> CleaningResult:
        """Inspect and clean raw CSV bytes, returning cleaned DataFrame + full audit trail."""
        original_df, inspection = inspect_csv(raw_bytes, overrides=self.config.column_overrides)
        changes: List[ChangeRecord] = []
        ambiguous_dates: List[Dict[str, Any]] = []
        name_clusters: Dict[str, Dict[str, List[str]]] = {}

        if original_df.empty:
            summary = compute_summary_stats(0, 0, changes)
            return CleaningResult(
                original_df=original_df,
                cleaned_df=original_df.copy(),
                inspection=inspection,
                changes=changes,
                name_clusters=name_clusters,
                ambiguous_dates=ambiguous_dates,
                flagged_issues=[],
                quality_score_before=100.0,
                quality_score_after=100.0,
                summary_stats=summary,
            )

        # Track original 1-based row numbers throughout row removals
        working_df = original_df.copy()
        working_df["__orig_row__"] = list(range(1, len(working_df) + 1))

        # Step 1: Remove completely blank / whitespace-only rows
        if self.config.remove_blank_rows:
            data_cols = list(original_df.columns)
            keep_mask: List[bool] = []
            for _, row in working_df.iterrows():
                orig_idx = int(row["__orig_row__"])
                is_blank = all(str(row[c]).strip() == "" for c in data_cols)
                if is_blank:
                    changes.append(
                        ChangeRecord(
                            row_index=orig_idx,
                            column="__ROW__",
                            original_value="<BLANK ROW>",
                            cleaned_value="<REMOVED>",
                            category="blank_row",
                            rule="remove_blank_row",
                            status="removed",
                            confidence=1.0,
                            note="Completely blank or whitespace-only row removed.",
                        )
                    )
                    keep_mask.append(False)
                else:
                    keep_mask.append(True)
            working_df = working_df[keep_mask].reset_index(drop=True)

        # Step 2: General whitespace trimming on non-specialized columns (text/email/id/numeric)
        col_types = inspection.column_types
        if self.config.trim_whitespace:
            for col in original_df.columns:
                ctype = col_types.get(col, "text")
                if ctype in ("date", "phone", "name"):
                    continue  # Handled by specialized cleaners with full change logging
                new_vals: List[str] = []
                for idx_pos, raw_val in enumerate(working_df[col].tolist()):
                    orig_row = int(working_df.loc[idx_pos, "__orig_row__"])
                    cleaned = re.sub(r"\s+", " ", str(raw_val).strip())
                    if ctype == "email" and cleaned:
                        cleaned = cleaned.lower()
                    new_vals.append(cleaned)
                    if cleaned != raw_val:
                        changes.append(
                            ChangeRecord(
                                row_index=orig_row,
                                column=col,
                                original_value=str(raw_val),
                                cleaned_value=cleaned,
                                category="whitespace",
                                rule="email_lowercase_trim" if ctype == "email" else "trim_collapse_whitespace",
                                status="cleaned",
                                confidence=1.0,
                                note="Trimmed leading/trailing or redundant internal whitespace.",
                            )
                        )
                working_df[col] = new_vals

        # Step 3: Date columns (mixed formats + ambiguous date detection)
        for col in original_df.columns:
            if col_types.get(col) != "date":
                continue
            raw_list = working_df[col].tolist()
            inferred_order = infer_column_date_order(raw_list)
            new_vals = []
            for idx_pos, raw_val in enumerate(raw_list):
                orig_row = int(working_df.loc[idx_pos, "__orig_row__"])
                cleaned_val, rec, ambig = clean_date_value(
                    raw_value=str(raw_val),
                    row_index=orig_row,
                    column=col,
                    config=self.config,
                    inferred_order=inferred_order,
                )
                new_vals.append(cleaned_val)
                if rec is not None:
                    changes.append(rec)
                if ambig is not None:
                    ambiguous_dates.append(ambig)
            working_df[col] = new_vals

        # Step 4: Phone columns (+91 / local 10-digit / 0-prefix / validation)
        for col in original_df.columns:
            if col_types.get(col) != "phone":
                continue
            new_vals = []
            for idx_pos, raw_val in enumerate(working_df[col].tolist()):
                orig_row = int(working_df.loc[idx_pos, "__orig_row__"])
                cleaned_val, rec = clean_phone_value(
                    raw_value=str(raw_val),
                    row_index=orig_row,
                    column=col,
                    config=self.config,
                )
                new_vals.append(cleaned_val)
                if rec is not None:
                    changes.append(rec)
            working_df[col] = new_vals

        # Step 5: Name columns (fuzzy spelling clustering + canonicalization)
        for col in original_df.columns:
            if col_types.get(col) != "name":
                continue
            raw_list = working_df[col].tolist()
            row_indices = [int(x) for x in working_df["__orig_row__"].tolist()]
            cleaned_vals, name_changes, col_clusters = clean_name_column(
                raw_values=raw_list,
                row_indices=row_indices,
                column=col,
                config=self.config,
            )
            working_df[col] = cleaned_vals
            changes.extend(name_changes)
            if col_clusters:
                name_clusters[col] = col_clusters

        # Step 6: Duplicate row detection & removal (catches both exact & post-cleaning duplicates!)
        if self.config.remove_duplicates and not working_df.empty:
            subset = self.config.duplicate_subset or list(original_df.columns)
            subset = [c for c in subset if c in original_df.columns]
            if subset:
                # Build normalized key for each row
                seen_rows: Dict[Tuple[str, ...], int] = {}
                dup_drop_indices: List[int] = []
                iter_order = (
                    list(range(len(working_df)))
                    if self.config.duplicate_keep == "first"
                    else list(reversed(range(len(working_df))))
                )

                for pos in iter_order:
                    key = tuple(str(working_df.loc[pos, c]).strip().lower() for c in subset)
                    orig_row = int(working_df.loc[pos, "__orig_row__"])
                    if key in seen_rows:
                        kept_row = seen_rows[key]
                        # Check if it was an exact duplicate before cleaning
                        orig_a = tuple(str(original_df.iloc[orig_row - 1][c]).strip() for c in subset)
                        orig_b = tuple(str(original_df.iloc[kept_row - 1][c]).strip() for c in subset)
                        dup_rule = "exact_duplicate_removed" if orig_a == orig_b else "normalized_duplicate_removed"
                        dup_note = (
                            f"Exact duplicate of original row {kept_row} removed."
                            if orig_a == orig_b
                            else f"Became duplicate of original row {kept_row} after cleaning; removed."
                        )
                        changes.append(
                            ChangeRecord(
                                row_index=orig_row,
                                column="__ROW__",
                                original_value=f"Row {orig_row}",
                                cleaned_value="<REMOVED>",
                                category="duplicate",
                                rule=dup_rule,
                                status="removed",
                                confidence=1.0,
                                note=dup_note,
                            )
                        )
                        dup_drop_indices.append(pos)
                    else:
                        seen_rows[key] = orig_row

                if dup_drop_indices:
                    working_df = working_df.drop(index=dup_drop_indices).reset_index(drop=True)

        cleaned_df = working_df.drop(columns=["__orig_row__"]).reset_index(drop=True)

        # Sort changes by original row index for clean audit readability
        changes.sort(key=lambda c: (c.row_index, c.column))
        flagged_issues = [c for c in changes if c.status == "flagged"]

        # Calculate post-cleaning quality score
        total_cells_after = max(1, cleaned_df.shape[0] * cleaned_df.shape[1])
        missing_after = int(cleaned_df.map(lambda x: str(x).strip() == "").sum().sum()) if not cleaned_df.empty else 0
        flagged_penalty = (len(flagged_issues) / total_cells_after) * 35.0
        missing_penalty = (missing_after / total_cells_after) * 25.0
        quality_after = round(max(0.0, min(100.0, 100.0 - flagged_penalty - missing_penalty)), 1)

        summary = compute_summary_stats(len(original_df), len(cleaned_df), changes)
        return CleaningResult(
            original_df=original_df,
            cleaned_df=cleaned_df,
            inspection=inspection,
            changes=changes,
            name_clusters=name_clusters,
            ambiguous_dates=ambiguous_dates,
            flagged_issues=flagged_issues,
            quality_score_before=inspection.quality_score_before,
            quality_score_after=quality_after,
            summary_stats=summary,
        )


def clean_csv_file(
    input_path: str | Path,
    output_dir: str | Path,
    config: Optional[CleaningConfig] = None,
) -> Tuple[CleaningResult, Dict[str, Path]]:
    """Run CLEANCSV on a file on disk and write cleaned CSV + change reports."""
    in_path = Path(input_path)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_bytes = in_path.read_bytes()
    pipeline = CleanCSVPipeline(config=config)
    result = pipeline.run_bytes(raw_bytes)

    stem = in_path.stem
    cleaned_csv_path = out_dir / f"{stem}_cleaned.csv"
    report_csv_path = out_dir / f"{stem}_change_report.csv"
    report_json_path = out_dir / f"{stem}_change_report.json"
    report_md_path = out_dir / f"{stem}_change_report.md"

    result.cleaned_df.to_csv(cleaned_csv_path, index=False, encoding="utf-8")
    report_csv_path.write_text(export_change_report_csv(result.changes), encoding="utf-8")
    report_json_path.write_text(export_change_report_json(result), encoding="utf-8")
    report_md_path.write_text(export_change_report_markdown(result), encoding="utf-8")

    return result, {
        "cleaned_csv": cleaned_csv_path,
        "report_csv": report_csv_path,
        "report_json": report_json_path,
        "report_md": report_md_path,
    }
