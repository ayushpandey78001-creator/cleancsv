"""Automated test suite for CLEANCSV (PS 08: Messy CSV Cleaner).

Run with:
    pytest -v
Or without pytest installed:
    python3 tests/test_cleancsv.py
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cleancsv import CleanCSVPipeline, CleaningConfig, clean_csv_file, detect_delimiter, detect_encoding, inspect_csv
from cleancsv.reporter import export_change_report_csv, export_change_report_json, export_change_report_markdown


def test_ambiguous_date_dmy_vs_mdy_and_flag_only():
    csv_bytes = b"Name,Date\nRahul Sharma,03/04/2026\n"

    # DMY default -> 2026-04-03 and flagged as ambiguous
    res_dmy = CleanCSVPipeline(CleaningConfig(date_preference="DMY")).run_bytes(csv_bytes)
    assert res_dmy.cleaned_df.loc[0, "Date"] == "2026-04-03"
    assert len(res_dmy.ambiguous_dates) == 1
    assert res_dmy.ambiguous_dates[0]["dmy_interpretation"] == "2026-04-03"
    assert res_dmy.ambiguous_dates[0]["mdy_interpretation"] == "2026-03-04"
    assert any(c.rule == "ambiguous_date_resolved_dmy" and c.status == "flagged" for c in res_dmy.changes)

    # MDY preference -> 2026-03-04
    res_mdy = CleanCSVPipeline(CleaningConfig(date_preference="MDY")).run_bytes(csv_bytes)
    assert res_mdy.cleaned_df.loc[0, "Date"] == "2026-03-04"
    assert any(c.rule == "ambiguous_date_resolved_mdy" for c in res_mdy.changes)

    # FLAG_ONLY -> keeps original 03/04/2026 and flags it
    res_flag = CleanCSVPipeline(CleaningConfig(date_preference="FLAG_ONLY")).run_bytes(csv_bytes)
    assert res_flag.cleaned_df.loc[0, "Date"] == "03/04/2026"
    assert any(c.rule == "ambiguous_date_flagged" and c.status == "flagged" for c in res_flag.changes)


def test_phone_numbers_with_and_without_plus91():
    csv_bytes = (
        b"Name,Phone\n"
        b"A,9876543210\n"
        b"B,+91 98765 43210\n"
        b"C,+91-9876543210\n"
        b"D,09876543210\n"
        b"E,919876543210\n"
        b"F,+9109876543210\n"
        b"G,12345\n"
        b"H,abc-98765\n"
    )
    res = CleanCSVPipeline(CleaningConfig(remove_duplicates=False)).run_bytes(csv_bytes)
    phones = res.cleaned_df["Phone"].tolist()
    for i in range(6):
        assert phones[i] == "+91 98765 43210", f"Row {i} failed: {phones[i]}"
    # Invalid phones stay uncorrupted and are flagged
    assert phones[6] == "12345"
    assert phones[7] == "abc-98765"
    flagged_phones = [c for c in res.flagged_issues if c.category == "phone"]
    assert len(flagged_phones) == 2


def test_completely_blank_and_whitespace_rows_removed():
    csv_bytes = (
        b"Name,Date,Phone\n"
        b"Priya Patel,15/03/2026,9811223344\n"
        b",,\n"
        b"   ,   ,   \n"
        b"\n"
        b"Aarav Verma,22/03/2026,9876501234\n"
    )
    res = CleanCSVPipeline().run_bytes(csv_bytes)
    assert len(res.cleaned_df) == 2
    assert res.summary_stats["blank_rows_removed"] == 3
    blank_logs = [c for c in res.changes if c.category == "blank_row"]
    assert len(blank_logs) == 3
    assert [c.row_index for c in blank_logs] == [2, 3, 4]


def test_fuzzy_name_variations_and_post_cleaning_deduplication():
    csv_bytes = (
        b"Student Name,Registration Date,Phone Number\n"
        b"Rahul Sharma,03/04/2026,+91 98765 43210\n"
        b"Rahul Shrma,2026-04-03,9876543210\n"
        b"Priya Patel,15-Mar-2026,09811223344\n"
        b"Priya Patle,15/03/2026,+91-98112-23344\n"
    )
    res = CleanCSVPipeline(CleaningConfig(date_preference="DMY")).run_bytes(csv_bytes)
    assert len(res.cleaned_df) == 2
    assert res.summary_stats["duplicates_removed"] == 2
    assert "Student Name" in res.name_clusters
    dup_rules = [c.rule for c in res.changes if c.category == "duplicate"]
    assert dup_rules == ["normalized_duplicate_removed", "normalized_duplicate_removed"]


def test_semicolon_delimiter_and_latin1_encoding():
    text = "Name;Date;Phone\nJosé García;18-Apr-2026;9876543210\n"
    raw_latin1 = text.encode("latin-1")
    enc = detect_encoding(raw_latin1)
    assert enc.lower() in ("latin-1", "iso-8859-1", "windows-1252", "cp1252")
    assert detect_delimiter(text) == ";"

    res = CleanCSVPipeline().run_bytes(raw_latin1)
    assert res.inspection.delimiter == ";"
    assert res.cleaned_df.loc[0, "Date"] == "2026-04-18"
    assert res.cleaned_df.loc[0, "Phone"] == "+91 98765 43210"


def test_manual_column_override_and_date_cell_override():
    csv_bytes = b"ColA,ColB\n03/04/2026,9876543210\n"
    cfg = CleaningConfig(
        column_overrides={"ColA": "date", "ColB": "phone"},
        date_cell_overrides={"1:ColA": "2026-03-04"},
    )
    res = CleanCSVPipeline(cfg).run_bytes(csv_bytes)
    assert res.cleaned_df.loc[0, "ColA"] == "2026-03-04"
    assert res.cleaned_df.loc[0, "ColB"] == "+91 98765 43210"


def test_report_exports_and_file_pipeline():
    sample = ROOT / "sample_data" / "electromania_registrations_messy.csv"
    out_dir = ROOT / "sample_outputs" / "test_run"
    result, paths = clean_csv_file(sample, out_dir)

    assert paths["cleaned_csv"].exists()
    assert paths["report_csv"].exists()
    assert paths["report_json"].exists()
    assert paths["report_md"].exists()

    parsed_json = json.loads(export_change_report_json(result))
    assert parsed_json["project"] == "CLEANCSV"
    assert parsed_json["summary"]["total_changes"] == len(result.changes)
    assert "Ambiguous Dates Detected" in export_change_report_markdown(result)
    assert "row_index,column,original_value" in export_change_report_csv(result.changes)


if __name__ == "__main__":
    tests = [
        test_ambiguous_date_dmy_vs_mdy_and_flag_only,
        test_phone_numbers_with_and_without_plus91,
        test_completely_blank_and_whitespace_rows_removed,
        test_fuzzy_name_variations_and_post_cleaning_deduplication,
        test_semicolon_delimiter_and_latin1_encoding,
        test_manual_column_override_and_date_cell_override,
        test_report_exports_and_file_pipeline,
    ]
    for t in tests:
        t()
        print(f"  PASS  {t.__name__}")
    print(f"\nAll {len(tests)}/{len(tests)} tests passed!")
