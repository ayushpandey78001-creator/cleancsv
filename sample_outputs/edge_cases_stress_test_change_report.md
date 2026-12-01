# CLEANCSV — Data Cleaning & Change Audit Report

## Executive Summary
- **Original Rows:** 8
- **Cleaned Rows:** 6
- **Blank Rows Removed:** 2
- **Duplicate Rows Removed:** 0
- **Total Changes Logged:** 13
- **Flagged Items for Review:** 7
- **Data Quality Score:** 83.8% → **89.8%**

## Changes by Category
| Category | Count |
| :--- | ---: |
| phone | 5 |
| date | 5 |
| name | 1 |
| blank_row | 2 |

## Ambiguous Dates Detected
| Row | Column | Original | DMY Option | MDY Option | Applied |
| ---: | :--- | :--- | :--- | :--- | :--- |
| 1 | DOB | `03/04/2026` | 2026-04-03 | 2026-03-04 | **2026-04-03** (DMY) |
| 2 | DOB | `03/04/2026` | 2026-04-03 | 2026-03-04 | **2026-04-03** (DMY) |
| 5 | DOB | `12/11/2026` | 2026-11-12 | 2026-12-11 | **2026-11-12** (DMY) |

## Fuzzy Name Spelling Clusters
### Column: `Name`
- **Aditi Mishra** ← `Aditi Mishra`, `Aditi Misra`

## Detailed Change Log
| Row | Column | Original | Cleaned | Category | Status | Note |
| ---: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Contact | `9876543210` | `+91 98765 43210` | phone | cleaned | Added +91 country code and standardized spacing. |
| 1 | DOB | `03/04/2026` | `2026-04-03` | date | flagged | Ambiguous date resolved as DMY (2026-04-03); alternative MDY is 2026-03-04. |
| 2 | DOB | `03/04/2026` | `2026-04-03` | date | flagged | Ambiguous date resolved as DMY (2026-04-03); alternative MDY is 2026-03-04. |
| 2 | Name | `Aditi Misra` | `Aditi Mishra` | name | cleaned | Matched spelling variation 'Aditi Misra' to canonical name 'Aditi Mishra' (95% similarity). |
| 3 | __ROW__ | `<BLANK ROW>` | `<REMOVED>` | blank_row | removed | Completely blank or whitespace-only row removed. |
| 4 | __ROW__ | `<BLANK ROW>` | `<REMOVED>` | blank_row | removed | Completely blank or whitespace-only row removed. |
| 5 | Contact | `09876543211` | `+91 98765 43211` | phone | cleaned | Replaced leading '0' trunk prefix with +91. |
| 5 | DOB | `12/11/2026` | `2026-11-12` | date | flagged | Ambiguous date resolved as DMY (2026-11-12); alternative MDY is 2026-12-11. |
| 6 | Contact | `+9109876543212` | `+91 98765 43212` | phone | cleaned | Removed redundant '0' after +91 country code. |
| 7 | Contact | `abc-phone` | `abc-phone` | phone | flagged | Contains alphabetic characters; cannot normalize as phone number. |
| 7 | DOB | `not-a-date` | `not-a-date` | date | flagged | Could not parse as a valid calendar date; manual review required. |
| 8 | Contact | `98765` | `98765` | phone | flagged | Invalid phone number (5 digits); expected 10-digit Indian mobile or valid E.164 number. |
| 8 | DOB | `29/02/2026` | `29/02/2026` | date | flagged | Could not parse as a valid calendar date; manual review required. |
