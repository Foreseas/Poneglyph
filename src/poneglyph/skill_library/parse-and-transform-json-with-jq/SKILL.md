---
name: parse-and-transform-json-with-jq
description: "use this when inspecting, filtering, reshaping or converting JSON API responses, logs or config files from the command line using jq safely without fragile regex/grep hacks. Not for full streaming multi-GB binary analytics (see query-csv-and-parquet-with-duckdb)."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-22"
  resources: "references/background.md"
  tags: "dev, json, jq, cli, data-processing"
  example-task: "Extract active user emails from a paginated JSON log, convert them cleanly to CSV with @csv and safely pass shell variables via --arg."
---
# Parse and transform JSON with jq

## When to use / not
- Use in shell pipelines, debugging REST API outputs, CI scripts and ad-hoc log analysis.
- Not for editing YAML/TOML directly (use yq/python) or complex multi-GB analytical joins (see query-csv-and-parquet-with-duckdb).

## Steps
1. Inspect structure first with `keys` or path sampling (`jq 'keys' file.json` or `jq '.[0] | keys' file.json`); handle missing/null fields with `//` (note: `//` ALSO replaces boolean `false`, not only `null`—use `if .flag == null then default else .flag end` for booleans) or `?` on optional paths.
2. Filter arrays cleanly with map(select(...)) and reshape into clean objects: jq '[.items[] | select(.status == "open") | {id, owner: (.owner // "unassigned")}]'.
3. Pass shell strings safely via --arg (and numbers/booleans via --argjson) instead of interpolating shell quotes straight into the jq filter—prevents syntax breaks and injection bugs.
4. Use -r (--raw-output) when assigning plain strings to shell variables or piping to other tools, and @csv / @tsv (or @sh) when exporting tabular rows to avoid broken quoting.
5. For newline-delimited JSON logs (JSONL/NDJSON), stream line-by-line and add `-c` (`--compact-output`) whenever writing JSONL back out so each JSON record stays on one line; use `-s` (`--slurp`) only when the file fits in RAM.

## Pitfalls
- Interpolating untrusted "$VAR" directly inside single/double-quoted jq filter expressions instead of --arg.
- Using -s (--slurp) on a 10 GB JSONL file: loads the entire dataset into memory and gets OOM-killed.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
