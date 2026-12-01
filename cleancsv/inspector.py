"""CSV loading, encoding/delimiter detection, and automatic column classification."""

from __future__ import annotations

import csv
import io
import re
from typing import Dict, List, Optional, Tuple

import pandas as pd

try:
    import chardet
except ImportError:  # pragma: no cover
    chardet = None

try:
    from charset_normalizer import from_bytes as cn_from_bytes
except ImportError:  # pragma: no cover
    cn_from_bytes = None


FALLBACK_ENCODINGS = ["utf-8-sig", "utf-8", "cp1252", "latin-1", "iso-8859-1"]

DATE_HEADER_HINTS = ("date", "dob", "birth", "joined", "created", "updated", "timestamp", "registered", "day", "deadline")
PHONE_HEADER_HINTS = ("phone", "mobile", "contact", "tel", "cell", "whatsapp", "number", "ph_no", "phno")
NAME_HEADER_HINTS = ("name", "student", "full_name", "fullname", "person", "author", "customer", "employee", "member", "applicant")
EMAIL_HEADER_HINTS = ("email", "e-mail", "mail")
ID_HEADER_HINTS = ("id", "roll", "reg_no", "regno", "code", "uid", "sr", "sno", "index")

DATE_VALUE_PATTERNS = [
    re.compile(r"^\d{4}[-/\.]\d{1,2}[-/\.]\d{1,2}$"),
    re.compile(r"^\d{1,2}[-/\.]\d{1,2}[-/\.]\d{2,4}$"),
    re.compile(r"^\d{1,2}\s+[A-Za-z]{3,9}[,\s]+\d{2,4}$"),
    re.compile(r"^[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{2,4}$"),
    re.compile(r"^\d{1,2}[-/][A-Za-z]{3,9}[-/]\d{2,4}$"),
]
PHONE_VALUE_RE = re.compile(r"^[\+\(\)\d\s\-\.]{7,20}$")
EMAIL_VALUE_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
NUMERIC_VALUE_RE = re.compile(r"^[+-]?(\d+(\.\d+)?|\.\d+)$")
NAME_VALUE_RE = re.compile(r"^[A-Za-z][A-Za-z\s\.\-']{1,60}$")


def detect_encoding(raw_bytes: bytes) -> str:
    """Detect byte encoding with reliable fallback chain."""
    if not raw_bytes:
        return "utf-8"

    # Check UTF-8 BOM first
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"

    # Fast check: strict UTF-8
    try:
        raw_bytes.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        pass

    if chardet is not None:
        res = chardet.detect(raw_bytes[:65536])
        enc = res.get("encoding")
        conf = res.get("confidence", 0.0) or 0.0
        if enc and conf >= 0.65:
            try:
                raw_bytes.decode(enc)
                return enc
            except (UnicodeDecodeError, LookupError):
                pass

    if cn_from_bytes is not None:
        best = cn_from_bytes(raw_bytes[:65536]).best()
        if best and best.encoding:
            try:
                raw_bytes.decode(best.encoding)
                return best.encoding
            except (UnicodeDecodeError, LookupError):
                pass

    for enc in FALLBACK_ENCODINGS:
        try:
            raw_bytes.decode(enc)
            return enc
        except UnicodeDecodeError:
            continue

    return "latin-1"


def detect_delimiter(text: str) -> str:
    """Detect CSV delimiter among comma, semicolon, tab, and pipe."""
    sample_lines = [ln for ln in text.splitlines() if ln.strip()][:20]
    if not sample_lines:
        return ","
    sample = "\n".join(sample_lines)

    candidates = [",", ";", "\t", "|"]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters="".join(candidates))
        if dialect.delimiter in candidates:
            return dialect.delimiter
    except csv.Error:
        pass

    # Frequency + consistency heuristic across first lines
    best_delim = ","
    best_score = -1.0
    for d in candidates:
        counts = [ln.count(d) for ln in sample_lines]
        if max(counts) == 0:
            continue
        avg = sum(counts) / len(counts)
        variance = sum((c - avg) ** 2 for c in counts) / len(counts)
        score = avg / (1.0 + variance)
        if score > best_score:
            best_score = score
            best_delim = d
    return best_delim


def load_csv_bytes(raw_bytes: bytes) -> Tuple[pd.DataFrame, str, str]:
    """Load raw CSV bytes into a string-typed DataFrame preserving blank rows."""
    encoding = detect_encoding(raw_bytes)
    text = raw_bytes.decode(encoding, errors="replace")
    delimiter = detect_delimiter(text)

    # Use Python's csv.reader so completely blank lines are preserved and counted!
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = list(reader)
    if not rows:
        return pd.DataFrame(), encoding, delimiter

    # Find first non-empty row as header
    header_idx = 0
    while header_idx < len(rows) and all(cell.strip() == "" for cell in rows[header_idx]):
        header_idx += 1

    if header_idx >= len(rows):
        return pd.DataFrame(), encoding, delimiter

    raw_headers = [h.strip() if h.strip() else f"unnamed_{i+1}" for i, h in enumerate(rows[header_idx])]
    # Deduplicate column names if needed
    seen: Dict[str, int] = {}
    headers: List[str] = []
    for h in raw_headers:
        if h in seen:
            seen[h] += 1
            headers.append(f"{h}_{seen[h]}")
        else:
            seen[h] = 0
            headers.append(h)

    num_cols = len(headers)
    data_rows: List[List[str]] = []
    for r in rows[header_idx + 1 :]:
        if len(r) == 0:
            data_rows.append([""] * num_cols)
        elif len(r) < num_cols:
            data_rows.append(r + [""] * (num_cols - len(r)))
        else:
            data_rows.append(r[:num_cols])

    df = pd.DataFrame(data_rows, columns=headers, dtype=str)
    return df, encoding, delimiter


def _classify_single_column(col_name: str, series: pd.Series) -> Tuple[str, float]:
    """Classify a single column by header hints + value regex patterns."""
    name_lower = col_name.strip().lower()
    non_empty = [str(v).strip() for v in series.tolist() if str(v).strip() != ""]

    if not non_empty:
        return "text", 0.5

    n = len(non_empty)
    email_ratio = sum(1 for v in non_empty if EMAIL_VALUE_RE.match(v)) / n
    date_ratio = sum(1 for v in non_empty if any(p.match(v) for p in DATE_VALUE_PATTERNS)) / n
    phone_ratio = sum(
        1
        for v in non_empty
        if PHONE_VALUE_RE.match(v) and 7 <= len(re.sub(r"\D", "", v)) <= 15
    ) / n
    numeric_ratio = sum(1 for v in non_empty if NUMERIC_VALUE_RE.match(v)) / n
    name_ratio = sum(1 for v in non_empty if NAME_VALUE_RE.match(v)) / n

    if email_ratio >= 0.6 or any(h in name_lower for h in EMAIL_HEADER_HINTS):
        if email_ratio >= 0.3:
            return "email", round(max(email_ratio, 0.8), 2)

    if any(h in name_lower for h in PHONE_HEADER_HINTS) and phone_ratio >= 0.3:
        return "phone", round(min(0.99, max(phone_ratio, 0.85)), 2)

    if any(h in name_lower for h in DATE_HEADER_HINTS) and date_ratio >= 0.25:
        return "date", round(min(0.99, max(date_ratio, 0.85)), 2)

    if date_ratio >= 0.55:
        return "date", round(date_ratio, 2)

    if phone_ratio >= 0.55 and not any(h in name_lower for h in ID_HEADER_HINTS):
        # Distinguish 10+ digit phones from short numeric scores
        avg_digits = sum(len(re.sub(r"\D", "", v)) for v in non_empty) / n
        if avg_digits >= 9.0:
            return "phone", round(phone_ratio, 2)

    if any(h in name_lower for h in NAME_HEADER_HINTS) and name_ratio >= 0.4:
        return "name", round(min(0.98, max(name_ratio, 0.85)), 2)

    if any(h == name_lower or name_lower.endswith(f"_{h}") for h in ID_HEADER_HINTS):
        return "id", 0.85

    if numeric_ratio >= 0.8:
        return "numeric", round(numeric_ratio, 2)

    if name_ratio >= 0.8 and sum(1 for v in non_empty if " " in v) / n >= 0.4:
        return "name", round(name_ratio * 0.85, 2)

    return "text", 0.7


def classify_columns(
    df: pd.DataFrame, overrides: Optional[Dict[str, str]] = None
) -> Tuple[Dict[str, str], Dict[str, float]]:
    """Classify every column automatically, applying any manual overrides."""
    overrides = overrides or {}
    col_types: Dict[str, str] = {}
    col_confs: Dict[str, float] = {}

    for col in df.columns:
        if col in overrides and overrides[col]:
            col_types[col] = overrides[col]
            col_confs[col] = 1.0
        else:
            ctype, conf = _classify_single_column(col, df[col])
            col_types[col] = ctype
            col_confs[col] = conf

    return col_types, col_confs


def inspect_csv(
    raw_bytes: bytes, overrides: Optional[Dict[str, str]] = None
) -> Tuple[pd.DataFrame, "InspectionReport"]:
    """Load and profile a CSV file before cleaning."""
    from .models import InspectionReport

    df, encoding, delimiter = load_csv_bytes(raw_bytes)
    col_types, col_confs = classify_columns(df, overrides=overrides)

    if df.empty:
        report = InspectionReport(
            encoding=encoding,
            delimiter=delimiter,
            row_count=0,
            column_count=len(df.columns),
            columns=list(df.columns),
            column_types=col_types,
            column_confidences=col_confs,
            missing_cells=0,
            completely_blank_rows=0,
            exact_duplicate_rows=0,
            sample_rows=[],
            quality_score_before=100.0,
        )
        return df, report

    trimmed = df.map(lambda x: str(x).strip())
    blank_mask = trimmed.eq("").all(axis=1)
    completely_blank_rows = int(blank_mask.sum())
    missing_cells = int(trimmed.eq("").sum().sum())
    non_blank_df = trimmed[~blank_mask]
    exact_dups = int(non_blank_df.duplicated().sum())

    total_cells = max(1, df.shape[0] * df.shape[1])
    penalty = (
        (missing_cells / total_cells) * 40.0
        + (completely_blank_rows / max(1, len(df))) * 25.0
        + (exact_dups / max(1, len(df))) * 25.0
    )
    quality_before = round(max(0.0, 100.0 - penalty), 1)

    report = InspectionReport(
        encoding=encoding,
        delimiter=delimiter,
        row_count=int(len(df)),
        column_count=int(len(df.columns)),
        columns=list(df.columns),
        column_types=col_types,
        column_confidences=col_confs,
        missing_cells=missing_cells,
        completely_blank_rows=completely_blank_rows,
        exact_duplicate_rows=exact_dups,
        sample_rows=df.head(10).to_dict(orient="records"),
        quality_score_before=quality_before,
    )
    return df, report
