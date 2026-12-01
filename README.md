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
# MASTER PROMPT — ELECTROMANIA AI SPRINT | PS 08: MESSY CSV CLEANER

Act as a senior Python developer, data engineer, UI/UX designer, QA engineer and technical mentor. I have selected **Problem Statement 08 – Messy CSV Cleaner** for the Electromania AI Sprint.

I want you to build a complete, working, competition-ready project with all source code, documentation, testing resources and submission deliverables.

Do not just give me instructions, pseudocode or isolated code snippets. **Actually build the entire project and generate all the required files.**

## 1. Understand the problem statement

Refer to the attached PDF, *AI Sprint – Electromania Problem Statements*, specifically:

- Page 4
- Problem Statement 08
- Messy CSV Cleaner

The exact problem is:

"Given a CSV with mixed date formats, inconsistent phone numbers, spelling variations in names and duplicate rows, clean it and report every change that was made."

Required output:
- A cleaned CSV.
- A change report.

Mandatory edge cases:
- Ambiguous dates such as 03/04/2026.
- Phone numbers with and without +91.
- Completely blank rows.

These requirements are non-negotiable. Do not replace them with a generic CSV editor.

## 2. Project vision

Build a tool called:

**CLEANCSV – Intelligent CSV Cleaning & Data Quality Assistant**

Tagline: "From Messy Data to Meaningful Data."

The application should allow a student, researcher or professional to upload a messy CSV, automatically identify data quality issues, preview suggested corrections, approve or modify them, and download the cleaned dataset alongside a comprehensive change report.

The application must work on previously unseen CSV files, not just the sample dataset.

## 3. Technology stack

Use the following stack unless there is a compelling technical reason to change it:

- Programming language: Python 3
- Frontend: Streamlit
- Data processing: Pandas
- String similarity: RapidFuzz
- Date processing: Python datetime and dateutil
- Phone validation and standardisation: phonenumbers
- Testing: pytest
- Visualisation: Plotly
- File handling: Python standard libraries

Keep the application lightweight and easy to run locally.

Do not use:
- Paid APIs.
- Mandatory API keys.
- External databases.
- Authentication or login systems.
- Unnecessary backend infrastructure.

The project must work offline after dependencies are installed.

## 4. Core application features

### A. CSV Upload and Inspection

Build an intuitive upload interface that:

- Accepts CSV files.
- Supports UTF-8, UTF-8 with BOM and common alternative encodings.
- Detects delimiters where possible.
- Handles missing values.
- Displays file name, size, row count and column count.
- Shows a preview of the uploaded dataset.
- Detects completely blank rows.
- Identifies likely date, phone number and name columns automatically.
- Allows users to manually override column classifications.

Do not assume every CSV has the same column names or structure.

### B. Intelligent Date Standardisation

Detect and standardise mixed date formats, including:

- DD/MM/YYYY
- MM/DD/YYYY
- YYYY-MM-DD
- DD-MM-YYYY
- Dates containing time information.
- Dates written with month names.

Standardise valid dates into YYYY-MM-DD format.

Critical requirement: Handle ambiguous dates such as 03/04/2026.

Do not silently assume whether this means 3 April or 4 March.

Instead:
1. Detect ambiguous dates.
2. Flag them in the interface.
3. Show possible interpretations.
4. Allow the user to select the preferred date convention.
5. Preserve unresolved ambiguous values and report them.

Also handle:
- Invalid dates.
- Missing dates.
- Impossible calendar dates.
- Inconsistent date formats within the same column.

### C. Indian Phone Number Standardisation

Build phone number cleaning primarily for Indian numbers.

Examples:

- 9876543210
- +919876543210
- 919876543210
- 09876543210
- 98765 43210

Standardise valid Indian mobile numbers into:

+919876543210

Requirements:
- Remove unnecessary spaces and separators.
- Handle +91 and 91 prefixes.
- Handle leading zeroes appropriately.
- Validate number length and country code.
- Do not fabricate missing digits.
- Flag invalid or uncertain numbers.
- Preserve original values in the change report.

Do not modify numbers that cannot be confidently validated.

### D. Name Spelling Variation Detection

Implement intelligent spelling variation detection using RapidFuzz.

Examples:
- Rahul Sharma / Rahul Sharam
- Amit Kumar / Amit Kmar
- Priya Singh / Priya Sngh

Requirements:
- Identify potentially similar names.
- Use configurable similarity thresholds.
- Suggest the most likely standard spelling.
- Allow users to approve, reject or modify suggestions.
- Avoid automatically merging two genuinely different people with similar names.
- Preserve original values.
- Support names with different capitalisation and extra spaces.

Important: Similarity does not guarantee identity. Keep uncertain matches for manual review.

### E. Duplicate Detection

Implement two levels of duplicate detection:

1. Exact duplicate rows:
   - Identify completely identical rows.
   - Allow users to remove them.

2. Potential duplicate records:
   - Identify rows that are similar despite minor differences.
   - Allow users to inspect and decide whether they are duplicates.

Never automatically delete potentially different records just because their names or phone numbers are similar.

Display how many duplicates were detected and removed.

### F. Blank Row Removal

Identify and remove completely blank rows.

Requirements:
- Detect rows where every cell is empty or contains only whitespace.
- Report the number of blank rows removed.
- Do not delete rows containing partially missing information.

### G. Change Tracking and Audit Report

This is one of the most important features.

Record every transformation in a structured change log.

Include:
- Row number.
- Column name.
- Original value.
- Cleaned value.
- Type of modification.
- Reason for modification.
- Status: automatically corrected, user-approved, unresolved or skipped.

Generate:
1. A downloadable CSV change report.
2. A human-readable summary.
3. A summary of unresolved issues.
4. Before-and-after data quality statistics.

No silent modifications should take place.

## 5. Application workflow

Design the application around this workflow:

Step 1: Upload CSV.

Step 2: Inspect dataset and detect columns.

Step 3: Run automatic data quality analysis.

Step 4: Display detected issues.

Step 5: Show suggested corrections.

Step 6: Allow users to approve, reject or manually edit suggestions.

Step 7: Apply approved transformations.

Step 8: Display before-and-after comparison.

Step 9: Generate and download:
- Cleaned CSV.
- Change report CSV.
- Data quality summary.

Include a reset option so users can return to the original uploaded dataset.

## 6. UI/UX design

Create a polished, modern dashboard.

Design inspiration:
- Linear
- Notion
- Modern SaaS analytics dashboards

Use:
- Clean typography.
- Consistent spacing.
- Professional colour palette.
- Clear navigation.
- Well-designed tables.
- Data visualisations.
- Responsive layout.

Dashboard sections:

1. Overview
   - Total rows.
   - Total columns.
   - Issues detected.
   - Corrections applied.
   - Duplicates removed.
   - Data quality score.

2. Upload Data
   - Drag-and-drop CSV upload.
   - Dataset preview.

3. Data Quality Analysis
   - Issue categories.
   - Charts showing issue distribution.
   - Column-wise data quality statistics.

4. Cleaning Workspace
   - Date corrections.
   - Phone number corrections.
   - Name standardisation.
   - Duplicate detection.
   - Blank row removal.

5. Change Log
   - Complete record of modifications.

6. Export
   - Download cleaned CSV.
   - Download change report.
   - Download summary.

Make the interface visually impressive but prioritise functionality and clarity.

## 7. Data quality scoring

Implement a transparent data quality score out of 100.

Use measurable indicators such as:
- Valid date percentage.
- Valid phone number percentage.
- Consistent name formatting.
- Duplicate record percentage.
- Missing or unresolved values.

Explain the calculation clearly.

Do not arbitrarily award a perfect score simply because cleaning has completed.

Show both original and final scores.

## 8. Unseen dataset robustness

The judges will provide a new dataset during the final 10 minutes.

Therefore, design the application to work with different CSV structures.

Test:
- Different column names.
- Different column orders.
- Missing columns.
- Extra columns.
- Empty datasets.
- Completely blank rows.
- Mixed data types.
- Different date formats.
- Ambiguous dates.
- Invalid phone numbers.
- Duplicate records.
- Similar but distinct names.
- Special characters.
- Missing values.
- Very small and reasonably large datasets.

The application must not depend on fixed column names or hardcoded sample data.

Provide sensible fallbacks whenever automatic column detection is uncertain.

## 9. Sample datasets

Create at least three sample CSV files.

Dataset 1: Basic Messy Dataset
- Mixed date formats.
- Inconsistent phone numbers.
- Name spelling variations.
- Exact duplicates.
- Blank rows.

Dataset 2: Challenging Dataset
- Ambiguous dates.
- Invalid phone numbers.
- Similar but distinct names.
- Partial missing values.
- Potential duplicates.

Dataset 3: Unseen-Data Simulation
- Different column names.
- Different column order.
- Additional unrelated columns.
- Multiple data quality problems.

Also provide expected cleaning outcomes so that we can verify the application.

## 10. Testing and validation

Create a proper pytest test suite.

Write unit tests for:
- Date detection.
- Date standardisation.
- Ambiguous date handling.
- Phone number validation.
- Phone number standardisation.
- Name similarity detection.
- Duplicate detection.
- Blank row removal.
- Change log generation.
- CSV export.

Include integration tests covering the complete cleaning workflow.

Run all tests and fix failures before declaring the project complete.

Clearly distinguish between features that have actually been tested and those that have not.

## 11. Required project deliverables

Create a well-organised project directory.

Use this structure or improve it where necessary:

CLEANCSV/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── src/
│   ├── __init__.py
│   ├── csv_loader.py
│   ├── date_cleaner.py
│   ├── phone_cleaner.py
│   ├── name_cleaner.py
│   ├── duplicate_detector.py
│   ├── blank_row_handler.py
│   ├── change_logger.py
│   ├── quality_score.py
│   └── export_handler.py
│
├── tests/
│   ├── test_dates.py
│   ├── test_phones.py
│   ├── test_names.py
│   ├── test_duplicates.py
│   ├── test_blank_rows.py
│   └── test_integration.py
│
├── sample_data/
│   ├── basic_messy.csv
│   ├── challenging_messy.csv
│   └── unseen_simulation.csv
│
├── reports/
│   └── sample_change_report.csv
│
└── docs/
    ├── PROJECT_OVERVIEW.md
    ├── TECHNICAL_DOCUMENTATION.md
    ├── TESTING_REPORT.md
    ├── USER_GUIDE.md
    ├── ARCHITECTURE.md
    └── DEMO_SCRIPT.md

Additionally, create:

1. A project presentation in PPTX format (approximately 8–10 slides).
2. A concise project synopsis.
3. A complete technical explanation of the algorithms.
4. A demonstration walkthrough.
5. A list of possible judge questions and strong technical answers.
6. A final submission checklist.
7. A ZIP file containing the complete project.

Do not claim that any deliverable exists unless you have actually generated it.

## 12. Project presentation

Create an 8–10 slide presentation covering:

1. Title and team introduction.
2. Problem statement.
3. Why messy CSV data is a real-world problem.
4. Our proposed solution.
5. Application workflow.
6. Technical architecture and technology stack.
7. Key algorithms and edge-case handling.
8. Live demonstration and results.
9. Limitations and future improvements.
10. Conclusion.

Use clear diagrams, concise content and professional visual design.

Do not invent team names, member names or experimental results.

## 13. Technical explanation and judge preparation

I must be able to explain the entire project.

Prepare explanations of:

- How Pandas processes CSV files.
- How mixed date formats are detected.
- Why ambiguous dates require user confirmation.
- How RapidFuzz calculates string similarity.
- How phone numbers are validated.
- How duplicate detection works.
- How the change log is maintained.
- How the quality score is calculated.
- How the application handles unseen datasets.
- Why the system does not automatically modify uncertain values.

Prepare at least 20 potential judge questions with detailed answers.

Include challenging questions about algorithmic decisions, false positives, performance, scalability, privacy and edge cases.

## 14. Competition-specific optimisation

The competition is a 1-hour build challenge.

The problem statement says that:
- Every team gets 60 minutes.
- The judges introduce a new rule when the clock starts.
- New unseen input is provided during the final 10 minutes.
- A working demo and source code are required.
- Code explanation is part of the evaluation.

Therefore, additionally prepare:

A. A minimal working version that can be built and executed quickly.

B. A feature-priority list:
- Must-have.
- Should-have.
- Nice-to-have.

C. A 60-minute implementation plan divided into logical time blocks.

D. An adaptation guide explaining how to modify the program if the judges announce a new rule.

E. An unseen-data testing checklist.

F. A quick debugging guide for common runtime errors.

Do not sacrifice core correctness for unnecessary features.

## 15. Execution instructions

Follow these instructions carefully:

1. Start by analysing the problem statement.
2. Finalise the architecture.
3. Create the complete project directory.
4. Implement all modules.
5. Build the Streamlit application.
6. Generate sample datasets.
7. Write and execute automated tests.
8. Fix all identified errors.
9. Generate the documentation.
10. Create the PowerPoint presentation.
11. Generate the final ZIP archive.

If you have access to a terminal or coding environment, use it to create actual files and execute the application and tests.

Do not just print hundreds of lines of code in the chat when you can create the files directly.

If you cannot create a particular file format, explain the limitation and provide the closest usable alternative.

## 16. Final quality requirements

Before completing the project, verify:

- The application launches successfully.
- CSV upload works.
- Automatic column detection works.
- All mandatory cleaning features work.
- Ambiguous dates are flagged instead of silently changed.
- Indian phone numbers are standardised correctly.
- Name suggestions require appropriate confirmation.
- Duplicate handling is safe.
- Blank rows are removed correctly.
- All changes are recorded.
- Cleaned CSV downloads work.
- Change report downloads work.
- Unseen datasets can be processed.
- Automated tests pass.

## 17. Final response format

When finished, provide:

1. A brief overview of the completed project.
2. The complete project directory structure.
3. A list of all generated deliverables.
4. A direct link to the ZIP archive.
5. Instructions to install dependencies and run the project.
6. Test execution results.
7. Any limitations or incomplete components.
8. A suggested 3–5 minute competition demonstration.

**MOST IMPORTANT INSTRUCTION:**

I do not want a theoretical project proposal. I want a fully implemented, executable, tested and documented project.

Make sensible technical decisions independently. Do not stop to ask me about minor implementation details.

Prioritise correctness, robustness, explainability and performance on unseen CSV datasets. The final result should be something I can run, demonstrate to judges, explain technically and submit as my actual Electromania AI Sprint PS 08 project.
