# CLEANCSV — From Messy Data to Meaningful Data

**Electromania AI Sprint | Problem Statement 08: Messy CSV Cleaner**

CLEANCSV is a local-first, zero-API-key Python & Streamlit application that cleans messy CSV datasets with mixed date formats, inconsistent phone numbers (`+91` and local), spelling variations in names, completely blank rows, and duplicate rows — while producing a complete, auditable change report of every modification and flagged edge case.

## Problem Statement Coverage (PS 08)
- **Mixed Date Formats & Ambiguous Dates**: Normalizes ISO (`YYYY-MM-DD`), `DD/MM/YYYY`, `DD-Mon-YYYY`, `Month DD, YYYY`, and dot-separated dates to `YYYY-MM-DD`. Explicitly detects ambiguous numeric dates like `03/04/2026` (where both parts are ≤ 12), logs both `DMY` (`2026-04-03`) and `MDY` (`2026-03-04`) interpretations, and allows global policy selection (`DMY`, `MDY`, `INFER`, `FLAG_ONLY`) or per-cell manual override.
- **Phone Number Standardization (`+91` & Local)**: Unifies 10-digit Indian numbers (`9876543210`), leading-zero numbers (`09876543210`), `91`-prefixed, `+91-` hyphenated, and `+910` typo numbers into a consistent E.164 format (`+91 98765 43210` or `+919876543210`) using `phonenumbers` (with deterministic fallback) while flagging invalid entries (`12345`, `abc-phone`) without corrupting them.
- **Fuzzy Name Spelling Variations**: Uses `RapidFuzz` (`ratio` & `token_sort_ratio` with surname/first-name guardrails) to cluster spelling typos (e.g., `Rahul Shrma` → `Rahul Sharma`, `Priya Patle` → `Priya Patel`) and lets users review or override canonical names.
- **Completely Blank & Whitespace Rows**: Detects and removes completely empty (`,,,,`) and whitespace-only (`   ,  ,  `) rows, logging each original row number.
- **Exact & Post-Cleaning Duplicate Detection**: Runs deduplication *after* date, phone, and name normalization so rows that only matched after cleaning are caught and reported alongside exact duplicates.
- **Complete Change Audit Report**: Exports every cell-level and row-level change in **CSV**, **JSON**, and **Markdown** formats with original row index, column, before/after values, category, rule, status (`cleaned`/`flagged`/`removed`), confidence, and human-readable explanation.

## Quick Start

```bash
# 1. Create virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch the Streamlit web app
streamlit run app.py
```

## CLI Mode (Fast Live Demo on Unseen Data)

During live judging, you can clean any unseen CSV in one command:

```bash
python3 cli.py sample_data/electromania_registrations_messy.csv --out-dir results --date-pref DMY
```

Outputs generated in `results/`:
- `<name>_cleaned.csv`
- `<name>_change_report.csv`
- `<name>_change_report.json`
- `<name>_change_report.md`

## Running Automated Tests

```bash
pytest -v
# Or directly with Python:
python3 tests/test_cleancsv.py
```

## Project Structure

```text
CLEANCSV/
├── app.py                     # Streamlit frontend + Plotly visual analytics
├── cli.py                     # Command-line runner for instant unseen-data tests
├── requirements.txt           # Python dependencies (zero paid APIs / keys)
├── README.md                  # Setup & usage guide
├── ARCHITECTURE.md            # System design & pipeline execution order
├── JUDGE_QA_GUIDE.md          # Code explanation guide for AI Sprint Q&A
├── cleancsv/
│   ├── __init__.py
│   ├── models.py              # ChangeRecord, CleaningConfig, InspectionReport, CleaningResult
│   ├── inspector.py           # Encoding detection, delimiter sniffing, auto column classification
│   ├── date_cleaner.py        # Mixed date parser + ambiguous date detector (03/04/2026)
│   ├── phone_cleaner.py       # +91 / local / international normalizer & validator
│   ├── name_cleaner.py        # RapidFuzz clustering + canonical name mapping
│   ├── reporter.py            # CSV / JSON / Markdown audit report generators
│   └── pipeline.py            # 6-stage deterministic pipeline orchestrator
├── sample_data/               # 3 realistic messy CSVs (comma, semicolon, edge-case stress test)
├── sample_outputs/            # Pre-generated cleaned CSVs & change reports
└── tests/
    └── test_cleancsv.py       # Automated pytest test suite
```
