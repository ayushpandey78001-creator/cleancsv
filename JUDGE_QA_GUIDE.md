# Judge Q&A & Code Explanation Guide — CLEANCSV

Prepared for the **Technical Depth & Code Explanation (15/100 pts)** judging criterion in Electromania AI Sprint.

### Q1: How do you handle ambiguous dates like `03/04/2026`?
In `cleancsv/date_cleaner.py`, `NUMERIC_DMY_MDY_RE` extracts numeric 3-part dates (`DD/MM/YYYY` or `MM/DD/YYYY`). Whenever `1 <= a <= 12`, `1 <= b <= 12`, and `a != b`, we explicitly mark the cell as ambiguous, compute both `dmy_interpretation` (`2026-04-03`) and `mdy_interpretation` (`2026-03-04`), and apply the configured policy (`DMY`, `MDY`, `INFER` from unambiguous dates in the same column, or `FLAG_ONLY`). Even when auto-resolved, the cell is flagged in the Change Report with both interpretations and can be overridden per cell in the UI.

### Q2: Why did you use Python's `csv.reader` instead of `pandas.read_csv()` directly?
`pandas.read_csv()` skips completely blank lines by default (`skip_blank_lines=True`), which would hide blank rows from the audit log and shift row numbers. Reading with `csv.reader` in `inspector.py` preserves every blank line so we can record its exact original row index as `blank_row` removed.

### Q3: How do you prevent fuzzy name matching from wrongly merging two different students?
In `cleancsv/name_cleaner.py`, `_are_compatible_names()` requires both a high overall similarity score (`>= 86` via `RapidFuzz` `ratio` / `token_sort_ratio`) **and** token-level compatibility on multi-word names (either first and last names both match above 65%, or swapped first/last names match). Users can also adjust the threshold slider and override any cluster canonical name in Tab 2.

### Q4: Why does duplicate removal happen at Stage 6 instead of Stage 1?
If deduplication ran first, two records for the same person with `"Rahul Shrma"` + `"9876543210"` + `"2026-04-03"` and `"Rahul Sharma"` + `"+91 98765 43210"` + `"03/04/2026"` would look completely different and survive as duplicates. Running deduplication *after* cleaning catches both exact duplicates (`exact_duplicate_removed`) and newly revealed duplicates (`normalized_duplicate_removed`).

### Q5: What happens when a phone number or date is genuinely invalid (e.g., `31/02/2026` or `12345`)?
We follow a **non-destructive audit principle**: invalid values are never silently erased or guessed. They remain intact in the cleaned CSV and are logged with `status="flagged"` and `confidence=0.0` in the Change Report so an analyst can fix them manually.
