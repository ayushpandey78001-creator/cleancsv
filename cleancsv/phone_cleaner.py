"""Phone number standardization and validation (+91, local 10-digit, 0-prefix, international)."""

from __future__ import annotations

import re
from typing import Optional, Tuple

from .models import ChangeRecord, CleaningConfig

try:
    import phonenumbers
    from phonenumbers import PhoneNumberFormat
except ImportError:  # pragma: no cover
    phonenumbers = None
    PhoneNumberFormat = None


def _format_indian_number(ten_digits: str, config: CleaningConfig) -> str:
    cc = config.default_country_code.strip()
    if not cc.startswith("+"):
        cc = f"+{cc}"
    if config.phone_output_format == "E164":
        return f"{cc}{ten_digits}"
    return f"{cc} {ten_digits[:5]} {ten_digits[5:]}"


def clean_phone_value(
    raw_value: str,
    row_index: int,
    column: str,
    config: CleaningConfig,
) -> Tuple[str, Optional[ChangeRecord]]:
    """Standardize a phone number to consistent format and flag invalid entries."""
    s = str(raw_value).strip()
    if s == "" or s.lower() in config.null_markers:
        return "", None

    # Reject strings with unexpected letters (e.g., "call me", "abc123")
    if re.search(r"[A-Za-z]", s):
        return (
            raw_value,
            ChangeRecord(
                row_index=row_index,
                column=column,
                original_value=raw_value,
                cleaned_value=raw_value,
                category="phone",
                rule="invalid_phone_letters",
                status="flagged",
                confidence=0.0,
                note="Contains alphabetic characters; cannot normalize as phone number.",
            ),
        )

    # Path A: Google phonenumbers library (when installed)
    if phonenumbers is not None:
        try:
            parsed = phonenumbers.parse(s, config.default_region)
            if phonenumbers.is_valid_number(parsed):
                cc = f"+{parsed.country_code}"
                nat = str(parsed.national_number)
                if cc == "+91" and len(nat) == 10:
                    formatted = _format_indian_number(nat, config)
                else:
                    fmt = (
                        PhoneNumberFormat.E164
                        if config.phone_output_format == "E164"
                        else PhoneNumberFormat.INTERNATIONAL
                    )
                    formatted = phonenumbers.format_number(parsed, fmt)
                if formatted != raw_value:
                    return (
                        formatted,
                        ChangeRecord(
                            row_index=row_index,
                            column=column,
                            original_value=raw_value,
                            cleaned_value=formatted,
                            category="phone",
                            rule="phone_standardized_libphonenumber",
                            status="cleaned",
                            confidence=1.0,
                            note="Validated and standardized via phonenumbers.",
                        ),
                    )
                return formatted, None
        except Exception:
            pass

    # Path B: Deterministic Indian (+91) & international E.164 normalizer
    digits = re.sub(r"\D", "", s)
    has_plus = s.startswith("+") or s.startswith("00")

    # Strip leading 00 international prefix if present
    if s.startswith("00") and len(digits) > 10:
        digits = digits[2:]

    # Case 1: Indian 10-digit mobile number without country code (e.g., 9876543210, 98765-43210)
    if len(digits) == 10 and digits[0] in "6789" and config.default_region.upper() == "IN":
        formatted = _format_indian_number(digits, config)
        rule = "phone_added_country_code"
        note = f"Added {config.default_country_code} country code and standardized spacing."
        if formatted != raw_value:
            return (
                formatted,
                ChangeRecord(
                    row_index=row_index,
                    column=column,
                    original_value=raw_value,
                    cleaned_value=formatted,
                    category="phone",
                    rule=rule,
                    status="cleaned",
                    confidence=0.98,
                    note=note,
                ),
            )
        return formatted, None

    # Case 2: Indian number with leading 0 trunk prefix (e.g., 09876543210)
    if len(digits) == 11 and digits.startswith("0") and digits[1] in "6789" and config.default_region.upper() == "IN":
        formatted = _format_indian_number(digits[1:], config)
        return (
            formatted,
            ChangeRecord(
                row_index=row_index,
                column=column,
                original_value=raw_value,
                cleaned_value=formatted,
                category="phone",
                rule="phone_replaced_leading_zero",
                status="cleaned",
                confidence=0.98,
                note=f"Replaced leading '0' trunk prefix with {config.default_country_code}.",
            ),
        )

    # Case 3: Indian number with 91 or +91 prefix (e.g., +91-9876543210, 919876543210, +91 98765 43210)
    if len(digits) == 12 and digits.startswith("91") and digits[2] in "6789":
        formatted = _format_indian_number(digits[2:], config)
        if formatted != raw_value:
            return (
                formatted,
                ChangeRecord(
                    row_index=row_index,
                    column=column,
                    original_value=raw_value,
                    cleaned_value=formatted,
                    category="phone",
                    rule="phone_standardized_plus91",
                    status="cleaned",
                    confidence=1.0,
                    note="Standardized +91 phone formatting.",
                ),
            )
        return formatted, None

    # Case 4: Indian number with +910... typo (13 digits starting with 910)
    if len(digits) == 13 and digits.startswith("910") and digits[3] in "6789":
        formatted = _format_indian_number(digits[3:], config)
        return (
            formatted,
            ChangeRecord(
                row_index=row_index,
                column=column,
                original_value=raw_value,
                cleaned_value=formatted,
                category="phone",
                rule="phone_removed_redundant_zero_after_91",
                status="cleaned",
                confidence=0.95,
                note="Removed redundant '0' after +91 country code.",
            ),
        )

    # Case 5: Other valid international number with explicit + prefix (11-15 digits)
    if has_plus and 10 <= len(digits) <= 15:
        formatted = f"+{digits}"
        if formatted != raw_value:
            return (
                formatted,
                ChangeRecord(
                    row_index=row_index,
                    column=column,
                    original_value=raw_value,
                    cleaned_value=formatted,
                    category="phone",
                    rule="phone_international_standardized",
                    status="cleaned",
                    confidence=0.9,
                    note="Standardized international E.164 phone number.",
                ),
            )
        return formatted, None

    # Invalid / incomplete number
    return (
        raw_value,
        ChangeRecord(
            row_index=row_index,
            column=column,
            original_value=raw_value,
            cleaned_value=raw_value,
            category="phone",
            rule="invalid_phone_flagged",
            status="flagged",
            confidence=0.0,
            note=f"Invalid phone number ({len(digits)} digits); expected 10-digit Indian mobile or valid E.164 number.",
        ),
    )
