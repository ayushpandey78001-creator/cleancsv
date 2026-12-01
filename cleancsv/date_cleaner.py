"""Mixed date format normalization and ambiguous date detection (e.g. 03/04/2026)."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from dateutil import parser as dateutil_parser

from .models import ChangeRecord, CleaningConfig

# Matches numeric 3-part dates like 03/04/2026, 3-4-26, 03.04.2026
NUMERIC_DMY_MDY_RE = re.compile(r"^(\d{1,2})([/\-\.])(\d{1,2})\2(\d{2,4})$")
# Matches ISO YYYY-MM-DD or YYYY/MM/DD
ISO_DATE_RE = re.compile(r"^(\d{4})([/\-\.])(\d{1,2})\2(\d{1,2})$")


def _expand_year(y: int) -> int:
    if y < 100:
        return 2000 + y if y <= 49 else 1900 + y
    return y


def infer_column_date_order(values: List[str]) -> str:
    """Infer DMY vs MDY from unambiguous numeric dates in the same column."""
    dmy_votes = 0
    mdy_votes = 0
    for raw in values:
        s = str(raw).strip()
        m = NUMERIC_DMY_MDY_RE.match(s)
        if not m:
            continue
        first, _, second, _ = m.groups()
        a, b = int(first), int(second)
        if a > 12 and 1 <= b <= 12:
            dmy_votes += 1
        elif b > 12 and 1 <= a <= 12:
            mdy_votes += 1
    if mdy_votes > dmy_votes:
        return "MDY"
    return "DMY"


def clean_date_value(
    raw_value: str,
    row_index: int,
    column: str,
    config: CleaningConfig,
    inferred_order: str = "DMY",
) -> Tuple[str, Optional[ChangeRecord], Optional[Dict[str, Any]]]:
    """Normalize a single date value and detect ambiguity (e.g. 03/04/2026)."""
    s = str(raw_value).strip()
    if s == "" or s.lower() in config.null_markers:
        return "", None, None

    # Manual cell override takes top precedence
    cell_key = f"{row_index}:{column}"
    if cell_key in config.date_cell_overrides:
        override_val = config.date_cell_overrides[cell_key]
        rec = ChangeRecord(
            row_index=row_index,
            column=column,
            original_value=raw_value,
            cleaned_value=override_val,
            category="date",
            rule="manual_date_override",
            status="cleaned",
            confidence=1.0,
            note="User manually resolved date value.",
        )
        return override_val, rec, None

    # 1. Check unambiguous ISO YYYY-MM-DD / YYYY/MM/DD
    m_iso = ISO_DATE_RE.match(s)
    if m_iso:
        year, _, month, day = m_iso.groups()
        try:
            dt = datetime(int(year), int(month), int(day))
            formatted = dt.strftime(config.date_output_format)
            if formatted != raw_value:
                return (
                    formatted,
                    ChangeRecord(
                        row_index=row_index,
                        column=column,
                        original_value=raw_value,
                        cleaned_value=formatted,
                        category="date",
                        rule="iso_date_standardize",
                        status="cleaned",
                        confidence=1.0,
                        note="Standardized ISO date separator/zero-padding.",
                    ),
                    None,
                )
            return formatted, None, None
        except ValueError:
            pass

    # 2. Check numeric DD/MM/YYYY vs MM/DD/YYYY (mandatory edge case: 03/04/2026)
    m_num = NUMERIC_DMY_MDY_RE.match(s)
    if m_num:
        p1, _, p2, p3 = m_num.groups()
        a, b, y = int(p1), int(p2), _expand_year(int(p3))

        is_ambiguous = (1 <= a <= 12) and (1 <= b <= 12) and (a != b)
        if is_ambiguous:
            try:
                dt_dmy = datetime(y, b, a)
                dt_mdy = datetime(y, a, b)
            except ValueError:
                dt_dmy = None
                dt_mdy = None

            if dt_dmy and dt_mdy:
                dmy_str = dt_dmy.strftime(config.date_output_format)
                mdy_str = dt_mdy.strftime(config.date_output_format)

                pref = config.date_preference.upper()
                if pref == "INFER":
                    chosen_order = inferred_order
                elif pref == "FLAG_ONLY":
                    chosen_order = "FLAG_ONLY"
                else:
                    chosen_order = pref  # DMY or MDY

                ambig_info = {
                    "row_index": row_index,
                    "column": column,
                    "original_value": raw_value,
                    "dmy_interpretation": dmy_str,
                    "mdy_interpretation": mdy_str,
                    "applied_order": chosen_order,
                    "applied_value": raw_value if chosen_order == "FLAG_ONLY" else (dmy_str if chosen_order == "DMY" else mdy_str),
                }

                if chosen_order == "FLAG_ONLY":
                    rec = ChangeRecord(
                        row_index=row_index,
                        column=column,
                        original_value=raw_value,
                        cleaned_value=raw_value,
                        category="date",
                        rule="ambiguous_date_flagged",
                        status="flagged",
                        confidence=0.5,
                        note=f"Ambiguous date: could be {dmy_str} (DMY) or {mdy_str} (MDY). Left unchanged for review.",
                    )
                    return raw_value, rec, ambig_info

                chosen_str = dmy_str if chosen_order == "DMY" else mdy_str
                alt_str = mdy_str if chosen_order == "DMY" else dmy_str
                alt_order = "MDY" if chosen_order == "DMY" else "DMY"
                rec = ChangeRecord(
                    row_index=row_index,
                    column=column,
                    original_value=raw_value,
                    cleaned_value=chosen_str,
                    category="date",
                    rule=f"ambiguous_date_resolved_{chosen_order.lower()}",
                    status="flagged" if config.flag_ambiguous_dates else "cleaned",
                    confidence=0.75,
                    note=f"Ambiguous date resolved as {chosen_order} ({chosen_str}); alternative {alt_order} is {alt_str}.",
                )
                return chosen_str, rec, ambig_info

        # Unambiguous numeric date (e.g. 25/04/2026 or 04/25/2026 or 05/05/2026)
        try:
            if a > 12 and 1 <= b <= 12:
                dt = datetime(y, b, a)
                rule = "numeric_dmy_parsed"
            elif b > 12 and 1 <= a <= 12:
                dt = datetime(y, a, b)
                rule = "numeric_mdy_parsed"
            else:
                dt = datetime(y, b, a)  # a == b
                rule = "numeric_symmetric_parsed"

            formatted = dt.strftime(config.date_output_format)
            if formatted != raw_value:
                return (
                    formatted,
                    ChangeRecord(
                        row_index=row_index,
                        column=column,
                        original_value=raw_value,
                        cleaned_value=formatted,
                        category="date",
                        rule=rule,
                        status="cleaned",
                        confidence=1.0,
                        note=f"Normalized numeric date to {config.date_output_format}.",
                    ),
                    None,
                )
            return formatted, None, None
        except ValueError:
            pass

    # 3. General textual/mixed date parsing via dateutil (e.g., "14 Mar 2026", "March 5, 2026", "5th Apr 2026")
    try:
        dayfirst = config.date_preference.upper() != "MDY"
        dt = dateutil_parser.parse(s, dayfirst=dayfirst, fuzzy=False)
        formatted = dt.strftime(config.date_output_format)
        if formatted != raw_value:
            return (
                formatted,
                ChangeRecord(
                    row_index=row_index,
                    column=column,
                    original_value=raw_value,
                    cleaned_value=formatted,
                    category="date",
                    rule="mixed_text_date_parsed",
                    status="cleaned",
                    confidence=0.95,
                    note=f"Parsed mixed date format to {config.date_output_format}.",
                ),
                None,
            )
        return formatted, None, None
    except (ValueError, OverflowError, TypeError):
        rec = ChangeRecord(
            row_index=row_index,
            column=column,
            original_value=raw_value,
            cleaned_value=raw_value,
            category="date",
            rule="invalid_date_flagged",
            status="flagged",
            confidence=0.0,
            note="Could not parse as a valid calendar date; manual review required.",
        )
        return raw_value, rec, None
