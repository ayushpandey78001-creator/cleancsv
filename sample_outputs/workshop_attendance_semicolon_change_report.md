# CLEANCSV — Data Cleaning & Change Audit Report

## Executive Summary
- **Original Rows:** 7
- **Cleaned Rows:** 3
- **Blank Rows Removed:** 1
- **Duplicate Rows Removed:** 3
- **Total Changes Logged:** 16
- **Flagged Items for Review:** 2
- **Data Quality Score:** 90.7% → **94.2%**

## Changes by Category
| Category | Count |
| :--- | ---: |
| date | 5 |
| phone | 5 |
| name | 2 |
| duplicate | 3 |
| blank_row | 1 |

## Ambiguous Dates Detected
| Row | Column | Original | DMY Option | MDY Option | Applied |
| ---: | :--- | :--- | :--- | :--- | :--- |
| 1 | Event Date | `06/07/2026` | 2026-07-06 | 2026-06-07 | **2026-07-06** (DMY) |
| 7 | Event Date | `09/04/2026` | 2026-04-09 | 2026-09-04 | **2026-04-09** (DMY) |

## Fuzzy Name Spelling Clusters
### Column: `Participant Name`
- **Devansh Kulkarni** ← `Devansh Kulkarni`, `Devansh Kulkerni`
- **Meera Krishnan** ← `Meera Krishnan`, `Meera Krishnn`

## Detailed Change Log
| Row | Column | Original | Cleaned | Category | Status | Note |
| ---: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Event Date | `06/07/2026` | `2026-07-06` | date | flagged | Ambiguous date resolved as DMY (2026-07-06); alternative MDY is 2026-06-07. |
| 1 | Mobile | `9876511122` | `+91 98765 11122` | phone | cleaned | Added +91 country code and standardized spacing. |
| 2 | Participant Name | `Meera Krishnn` | `Meera Krishnan` | name | cleaned | Matched spelling variation 'Meera Krishnn' to canonical name 'Meera Krishnan' (96% similarity). |
| 2 | __ROW__ | `Row 2` | `<REMOVED>` | duplicate | removed | Became duplicate of original row 1 after cleaning; removed. |
| 3 | __ROW__ | `<BLANK ROW>` | `<REMOVED>` | blank_row | removed | Completely blank or whitespace-only row removed. |
| 4 | Event Date | `18-Apr-2026` | `2026-04-18` | date | cleaned | Parsed mixed date format to %Y-%m-%d. |
| 4 | Mobile | `09765432109` | `+91 97654 32109` | phone | cleaned | Replaced leading '0' trunk prefix with +91. |
| 5 | Event Date | `18/04/2026` | `2026-04-18` | date | cleaned | Normalized numeric date to %Y-%m-%d. |
| 5 | Mobile | `+91-97654-32109` | `+91 97654 32109` | phone | cleaned | Standardized +91 phone formatting. |
| 5 | Participant Name | `Devansh Kulkerni` | `Devansh Kulkarni` | name | cleaned | Matched spelling variation 'Devansh Kulkerni' to canonical name 'Devansh Kulkarni' (93% similarity). |
| 5 | __ROW__ | `Row 5` | `<REMOVED>` | duplicate | removed | Became duplicate of original row 4 after cleaning; removed. |
| 6 | Event Date | `April 9, 2026` | `2026-04-09` | date | cleaned | Parsed mixed date format to %Y-%m-%d. |
| 6 | Mobile | `9810098100` | `+91 98100 98100` | phone | cleaned | Added +91 country code and standardized spacing. |
| 7 | Event Date | `09/04/2026` | `2026-04-09` | date | flagged | Ambiguous date resolved as DMY (2026-04-09); alternative MDY is 2026-09-04. |
| 7 | Mobile | `919810098100` | `+91 98100 98100` | phone | cleaned | Standardized +91 phone formatting. |
| 7 | __ROW__ | `Row 7` | `<REMOVED>` | duplicate | removed | Became duplicate of original row 6 after cleaning; removed. |
