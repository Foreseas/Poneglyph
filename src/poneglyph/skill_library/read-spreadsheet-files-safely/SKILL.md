---
name: read-spreadsheet-files-safely
description: "use this when importing untrusted XLSX or ODS workbooks. Preserve identifiers, interpret date systems and cached formulas, handle merged and repeated cells, and bound ZIP, XML and worksheet expansion."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 17/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "spreadsheet-import, xlsx, ods, openpyxl, formulas, resource-limits"
  example-task: "Import customer codes and dates from XLSX and ODS without evaluating formulas or exhausting memory."
---

# Read spreadsheet files safely

## When to use

Use for typed tabular imports with a known sheet and schema. Route legacy binary XLS, encrypted files and macro-enabled packages to a separate policy. Never open an upload in an interactive office session for conversion.

## Prerequisites

Use an isolated, network-disabled worker with CPU, memory, wall-time and scratch limits. Examples use Python 3.12, openpyxl 3.1 with defusedxml installed and ODF 1.3. Require hardened XML parsing with DTDs, entities and external access disabled.

## Decision table

| Situation | Action |
| --- | --- |
| Identifier or account code | Require stored text. A numeric cell with display format `00000` has lost the original lexical representation. |
| Formula or cached result | Reject formulas by default. Cached values can be absent or stale. Never run macros or follow external references. |
| Merged data region | Reject ambiguous rows or explicitly map one anchor to the intended header span. Distinguish covered cells from missing values. |
| Date, timestamp or duration | Require the schema type and workbook epoch. Do not infer a timezone or reinterpret a duration as a date. |

## Steps / commands

1. Limit bytes before opening. Example policy limits are 10 MiB input, 1,000 entries, 50 MiB total decompressed, 100,000 rows, 100 columns and 1 million logical cells. Tune against legitimate fixtures. Budget every sheet and shared string, including hidden data.
2. Pass a `pathlib.Path` for an immutable upload to `check_expansion` in the worker. Check duplicate and ambiguous paths, reject encryption and unsupported types. Never extract paths from the archive. Confirm XLSX package relationships or ODS mimetype, manifest and `content.xml`. Reject macros, external links and embedded objects under this policy.

```python
import zipfile
def check_expansion(path):
    if path.stat().st_size > 10 * 1024**2: raise ValueError("input size")
    left = 50 * 1024**2
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if len(names) > 1000 or len(set(names)) != len(names): raise ValueError("entries")
        for e in z.infolist():
            if e.flag_bits & 1 or e.file_size > left: raise ValueError("encrypted or too large")
            with z.open(e) as part:
                while block := part.read(65536):
                    left -= len(block)
                    if left < 0: raise ValueError("expansion budget")
```

3. Before library conversion, stream-validate XML depth, element and text lengths, worksheet coordinates, merge ranges, formula elements and dimensions. Bound the rectangular work implied by sparse cells. Treat declared dimensions as untrusted. The ZIP check alone cannot cap XML or library memory.
4. For preflighted XLSX, supply `validate_and_stage` to enforce column types before commit. Check `book.epoch` for 1900 versus 1904. Reject fictitious 1900-02-29 (serial day 60 in the 1900 system) from raw values before conversion can conflate it with February 28.

```python
from contextlib import closing
from openpyxl import load_workbook
with closing(load_workbook(path, read_only=True, data_only=False, keep_links=False)) as book:
    for row in book["Data"].iter_rows(values_only=False):
        if any(c.data_type in ("f", "e") for c in row): raise ValueError("formula or error cell")
        validate_and_stage(row, book.epoch)
```

5. For ODS stream `content.xml` by namespace URI. Reject `table:formula` even when a value exists. Decode `office:value-type` using `office:value`, `office:date-value`, `office:time-value`, `office:boolean-value` or string content, including text paragraphs and repeated spaces.
6. Read `table:number-rows-repeated` and `table:number-columns-repeated` as positive counts defaulting to one. Before expanding, reject when `repeat > remaining_cells // row_width` for positive logical width. Bound rows and columns separately. Track spans and `table:covered-table-cell`. Clear processed XML elements.
7. Validate column names, duplicates, nullability, decimals, lengths and business keys in staging. Only promote a complete accepted batch. Keep formula-like literal text inert on later spreadsheet export.

## Pitfalls

- `data_only=True` reads stored results. openpyxl never recalculates formulas. Read-only mode still loads shared structures. A tiny ZIP can describe an enormous logical grid.
- An empty string, omitted cell, numeric zero and Boolean false require distinct conversions. Reject ambiguous locale-dependent date strings unless the import contract specifies the format.

## Result format and failure cases

See [references/background.md](references/background.md).

Sources: see [references/background.md](references/background.md).
