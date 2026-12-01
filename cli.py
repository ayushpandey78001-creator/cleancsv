#!/usr/bin/env python3
"""Command-Line Interface for CLEANCSV (ideal for live unseen-data judging)."""

from __future__ import annotations

import argparse
from pathlib import Path

from cleancsv import CleaningConfig, clean_csv_file


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="cleancsv",
        description="CLEANCSV — Clean messy CSV files and export a full change audit report.",
    )
    parser.add_argument("input_csv", help="Path to the messy input CSV file")
    parser.add_argument(
        "-o", "--out-dir", default="cleaned_output", help="Directory to save cleaned CSV and reports"
    )
    parser.add_argument(
        "--date-pref",
        choices=["DMY", "MDY", "INFER", "FLAG_ONLY"],
        default="DMY",
        help="Ambiguous date resolution preference (default: DMY)",
    )
    parser.add_argument(
        "--phone-format",
        choices=["E164", "E164_SPACED"],
        default="E164_SPACED",
        help="Standard phone number format (default: E164_SPACED)",
    )
    parser.add_argument(
        "--fuzzy-threshold",
        type=int,
        default=86,
        help="Fuzzy name similarity threshold 0-100 (default: 86)",
    )
    parser.add_argument(
        "--keep-dup",
        choices=["first", "last"],
        default="first",
        help="Which duplicate row to retain (default: first)",
    )
    args = parser.parse_args()

    cfg = CleaningConfig(
        date_preference=args.date_pref,
        phone_output_format=args.phone_format,
        name_similarity_threshold=args.fuzzy_threshold,
        duplicate_keep=args.keep_dup,
    )

    result, paths = clean_csv_file(args.input_csv, args.out_dir, config=cfg)
    s = result.summary_stats

    print("=" * 60)
    print("CLEANCSV — From Messy Data to Meaningful Data")
    print("=" * 60)
    print(f"Input file       : {Path(args.input_csv).name}")
    print(f"Encoding / Delim : {result.inspection.encoding} / {repr(result.inspection.delimiter)}")
    print(f"Rows             : {s['rows_before']} -> {s['rows_after']} (removed {s['blank_rows_removed']} blank, {s['duplicates_removed']} duplicate)")
    print(f"Total changes    : {s['total_changes']} ({s['flagged_count']} flagged for review)")
    print(f"Quality score    : {result.quality_score_before:.1f}% -> {result.quality_score_after:.1f}%")
    print("-" * 60)
    for label, p in paths.items():
        print(f"  {label:12s}: {p}")
    print("=" * 60)


if __name__ == "__main__":
    main()
