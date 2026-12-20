---
name: use-spreadsheet-data-validation
description: "use this when you want to control what users can enter in spreadsheet cells in Excel, LibreOffice Calc or Google Sheets: dropdown lists from a range or named range, dependent dropdowns, number, date and text-length limits, custom formula rules, input messages and error alerts. Not for conditional formatting or protecting sheets."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "office, data-validation, dropdown-list, spreadsheet, excel, data-entry"
  example-task: "Add a status dropdown and a date check to a task list so users cannot enter invalid values."
---
# Use spreadsheet data validation

## Steps
1. **Select the input cells** (e.g. D2:D500).
2. **Open validation**: Excel Data > Data Validation; Sheets Data > Data validation; Calc Data > Validity.
3. **Choose a rule**:
   - List: type `Open,In progress,Done` or reference a range `=$H$2:$H$5`. Better: put lists on a separate sheet and use a named range.
   - Whole number / decimal: between, greater than …
   - Date: e.g. not in the past: `=D2>=TODAY()` via custom formula.
   - Text length: e.g. postcode exactly 5 characters.
   - Custom formula (written for the first selected cell, e.g. `D2` for `D2:D500`): to require exactly 8 ASCII digits (since `VALUE` also accepts signs, decimals or spaces), test every character: `=AND(LEN(D2)=8,SUMPRODUCT(--ISNUMBER(--MID(D2,ROW(INDIRECT("1:8")),1)))=8)` (or `=REGEXMATCH(TO_TEXT(D2),"^[0-9]{8}$")` in Google Sheets).
4. **Input message**: short hint shown when the cell is selected.
5. **Error alert**: Stop (reject), Warning or Information; explain what is allowed.
6. **Dependent dropdowns**: second list depends on the first, e.g. `=INDIRECT(A2)` where named ranges match the first choice (names without spaces).
7. **Find invalid existing entries**: Excel Data Validation > Circle Invalid Data.

## Pitfalls
- Pasted values bypass validation in Excel; it checks only typed input.
- Lists with commas inside items break comma-separated lists; use a range.
- Sheets: dropdown chips and "reject input" options differ slightly from Excel.
- Copying cells copies validation rules too.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
