# CLEANCSV — Data Cleaning & Change Audit Report

## Executive Summary
- **Original Rows:** 16
- **Cleaned Rows:** 8
- **Blank Rows Removed:** 2
- **Duplicate Rows Removed:** 6
- **Total Changes Logged:** 39
- **Flagged Items for Review:** 4
- **Data Quality Score:** 90.3% → **96.5%**

## Changes by Category
| Category | Count |
| :--- | ---: |
| date | 12 |
| whitespace | 1 |
| phone | 13 |
| name | 5 |
| duplicate | 6 |
| blank_row | 2 |

## Ambiguous Dates Detected
| Row | Column | Original | DMY Option | MDY Option | Applied |
| ---: | :--- | :--- | :--- | :--- | :--- |
| 1 | Registration Date | `03/04/2026` | 2026-04-03 | 2026-03-04 | **2026-04-03** (DMY) |
| 9 | Registration Date | `07/08/2026` | 2026-08-07 | 2026-07-08 | **2026-08-07** (DMY) |

## Fuzzy Name Spelling Clusters
### Column: `Student Name`
- **Rohan Deshmukh** ← `Rohan Deshmukh`, `Rohan Deshmuk`
- **Rahul Sharma** ← `Rahul Sharma`, `Rahul Shrma`
- **Aarav Varma** ← `Aarav Varma`, `Aarav Verma`
- **Priya Patel** ← `Priya Patel`, `Priya Patle`

## Detailed Change Log
| Row | Column | Original | Cleaned | Category | Status | Note |
| ---: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Registration Date | `03/04/2026` | `2026-04-03` | date | flagged | Ambiguous date resolved as DMY (2026-04-03); alternative MDY is 2026-03-04. |
| 2 | Email | `  RAHUL.SHARMA@COLLEGE.EDU ` | `rahul.sharma@college.edu` | whitespace | cleaned | Trimmed leading/trailing or redundant internal whitespace. |
| 2 | Phone Number | `9876543210` | `+91 98765 43210` | phone | cleaned | Added +91 country code and standardized spacing. |
| 2 | Student Name | `Rahul Shrma` | `Rahul Sharma` | name | cleaned | Matched spelling variation 'Rahul Shrma' to canonical name 'Rahul Sharma' (95% similarity). |
| 2 | __ROW__ | `Row 2` | `<REMOVED>` | duplicate | removed | Became duplicate of original row 1 after cleaning; removed. |
| 3 | Phone Number | `09811223344` | `+91 98112 23344` | phone | cleaned | Replaced leading '0' trunk prefix with +91. |
| 3 | Registration Date | `15/03/2026` | `2026-03-15` | date | cleaned | Normalized numeric date to %Y-%m-%d. |
| 4 | __ROW__ | `<BLANK ROW>` | `<REMOVED>` | blank_row | removed | Completely blank or whitespace-only row removed. |
| 5 | Phone Number | `+91-98112-23344` | `+91 98112 23344` | phone | cleaned | Standardized +91 phone formatting. |
| 5 | Registration Date | `15-Mar-2026` | `2026-03-15` | date | cleaned | Parsed mixed date format to %Y-%m-%d. |
| 5 | Student Name | `Priya Patle` | `Priya Patel` | name | cleaned | Matched spelling variation 'Priya Patle' to canonical name 'Priya Patel' (90% similarity). |
| 5 | __ROW__ | `Row 5` | `<REMOVED>` | duplicate | removed | Became duplicate of original row 3 after cleaning; removed. |
| 6 | Phone Number | `919876501234` | `+91 98765 01234` | phone | cleaned | Standardized +91 phone formatting. |
| 6 | Registration Date | `March 22, 2026` | `2026-03-22` | date | cleaned | Parsed mixed date format to %Y-%m-%d. |
| 6 | Student Name | `Aarav Verma` | `Aarav Varma` | name | cleaned | Matched spelling variation 'Aarav Verma' to canonical name 'Aarav Varma' (90% similarity). |
| 7 | Phone Number | `+91 9876501234` | `+91 98765 01234` | phone | cleaned | Standardized +91 phone formatting. |
| 7 | Registration Date | `22.03.2026` | `2026-03-22` | date | cleaned | Normalized numeric date to %Y-%m-%d. |
| 7 | __ROW__ | `Row 7` | `<REMOVED>` | duplicate | removed | Became duplicate of original row 6 after cleaning; removed. |
| 8 | __ROW__ | `<BLANK ROW>` | `<REMOVED>` | blank_row | removed | Completely blank or whitespace-only row removed. |
| 9 | Phone Number | `9988776655` | `+91 99887 76655` | phone | cleaned | Added +91 country code and standardized spacing. |
| 9 | Registration Date | `07/08/2026` | `2026-08-07` | date | flagged | Ambiguous date resolved as DMY (2026-08-07); alternative MDY is 2026-07-08. |
| 10 | Phone Number | `+919988776655` | `+91 99887 76655` | phone | cleaned | Standardized +91 phone formatting. |
| 10 | Registration Date | `2026/08/07` | `2026-08-07` | date | cleaned | Standardized ISO date separator/zero-padding. |
| 10 | Student Name | `ananya  gupta` | `Ananya Gupta` | name | cleaned | Normalized capitalization and extra whitespace. |
| 10 | __ROW__ | `Row 10` | `<REMOVED>` | duplicate | removed | Became duplicate of original row 9 after cleaning; removed. |
| 11 | Phone Number | `+9109123456789` | `+91 91234 56789` | phone | cleaned | Removed redundant '0' after +91 country code. |
| 12 | Phone Number | `9123456789` | `+91 91234 56789` | phone | cleaned | Added +91 country code and standardized spacing. |
| 12 | Registration Date | `19/03/2026` | `2026-03-19` | date | cleaned | Normalized numeric date to %Y-%m-%d. |
| 12 | Student Name | `Rohan Deshmuk` | `Rohan Deshmukh` | name | cleaned | Matched spelling variation 'Rohan Deshmuk' to canonical name 'Rohan Deshmukh' (96% similarity). |
| 12 | __ROW__ | `Row 12` | `<REMOVED>` | duplicate | removed | Became duplicate of original row 11 after cleaning; removed. |
| 13 | Phone Number | `98201-55432` | `+91 98201 55432` | phone | cleaned | Added +91 country code and standardized spacing. |
| 13 | Registration Date | `04/25/2026` | `2026-04-25` | date | cleaned | Normalized numeric date to %Y-%m-%d. |
| 14 | Phone Number | `12345` | `12345` | phone | flagged | Invalid phone number (5 digits); expected 10-digit Indian mobile or valid E.164 number. |
| 14 | Registration Date | `31/02/2026` | `31/02/2026` | date | flagged | Could not parse as a valid calendar date; manual review required. |
| 15 | Phone Number | `98450 11223` | `+91 98450 11223` | phone | cleaned | Added +91 country code and standardized spacing. |
| 15 | Registration Date | `05/05/2026` | `2026-05-05` | date | cleaned | Normalized numeric date to %Y-%m-%d. |
| 16 | Phone Number | `98450 11223` | `+91 98450 11223` | phone | cleaned | Added +91 country code and standardized spacing. |
| 16 | Registration Date | `05/05/2026` | `2026-05-05` | date | cleaned | Normalized numeric date to %Y-%m-%d. |
| 16 | __ROW__ | `Row 16` | `<REMOVED>` | duplicate | removed | Exact duplicate of original row 15 removed. |
