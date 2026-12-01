# CLEANCSV Architecture & Pipeline Design

## Why Pipeline Stage Order Matters

CLEANCSV executes a strict **6-stage deterministic pipeline** in `cleancsv/pipeline.py`. Each stage preserves original 1-based CSV row numbers (`__orig_row__`) so every entry in the Change Report maps directly back to the exact line in the user's source file.

1. **Stage 0 — Ingestion & Inspection (`inspector.py`)**:
   - Detects byte encoding (`utf-8-sig`, `utf-8`, `chardet`, `cp1252`, `latin-1`).
   - Sniffs delimiter (`,`, `;`, `\t`, `|`) using `csv.Sniffer` + line-frequency variance scoring.
   - Uses Python's `csv.reader` instead of `pd.read_csv(..., skip_blank_lines=True)` so completely blank rows are **preserved, counted, and audited**.
   - Classifies columns (`date`, `phone`, `name`, `email`, `numeric`, `id`, `text`) via header heuristics + regex value coverage, with manual user overrides.
2. **Stage 1 — Blank Row Removal**:
   - Drops rows where every cell is empty or whitespace-only and logs `__ROW__` removal with original row index.
3. **Stage 2 — Whitespace & Email Normalization**:
   - Trims leading/trailing whitespace, collapses repeated internal spaces, and lowercases email columns.
4. **Stage 3 — Date Normalization & Ambiguity Detection (`date_cleaner.py`)**:
   - Infers column-level `DMY` vs `MDY` preference from unambiguous rows (where one number > 12).
   - Flags any numeric date where `1 <= first <= 12`, `1 <= second <= 12`, and `first != second` (e.g. `03/04/2026`), recording both `2026-04-03` (DMY) and `2026-03-04` (MDY).
   - Applies user policy (`DMY`, `MDY`, `INFER`, `FLAG_ONLY`) or per-cell manual override.
5. **Stage 4 — Phone Standardization (`phone_cleaner.py`)**:
   - Uses `phonenumbers` (Google libphonenumber) with a deterministic Indian `+91` / E.164 fallback.
   - Handles `9876543210`, `09876543210`, `919876543210`, `+91-98765-43210`, and `+910...` typos.
   - Flags invalid numbers (`12345`, alphabetic strings) without silently deleting or corrupting user data.
6. **Stage 5 — Fuzzy Name Canonicalization (`name_cleaner.py`)**:
   - Uses `RapidFuzz` (`max(ratio, token_sort_ratio)`) with a token-compatibility guardrail to prevent false merges between unrelated names.
   - Selects the most frequent (or longest on tie) spelling as canonical, with interactive override support.
7. **Stage 6 — Post-Cleaning Deduplication (`pipeline.py`)**:
   - Runs **last** so rows that only differed by formatting or typos (e.g. `Rahul Shrma, 2026-04-03, 9876543210` vs `Rahul Sharma, 03/04/2026, +91 98765 43210`) are caught as `normalized_duplicate_removed`, while identical source rows are labeled `exact_duplicate_removed`.

## Twist Readiness (Electromania AI Sprint Rule)
Because all thresholds, formats, country codes, column classifications, and ambiguity policies live in `CleaningConfig` (`models.py`), adapting to a live sprint twist (e.g. "flag ambiguous dates instead of converting", "keep last duplicate", "use compact E.164 phones", or "change fuzzy threshold to 90%") requires **zero code rewrites** — just a sidebar toggle or CLI flag.
