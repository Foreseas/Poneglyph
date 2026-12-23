---
name: process-json-with-jq
description: "Use this when filtering, transforming or extracting JSON on the command line or in scripts (API responses, kubectl -o json, logs). Covers selecting and mapping, -r raw output, --arg for safe variable passing, handling null and missing keys, NDJSON input, slurping, and common idioms."
metadata:
  version: "1.0.1"
  tags: "jq, json, cli, shell-scripting, kubectl, ndjson, data-processing"
  example-task: "Extract names and images of all pods not Running from kubectl JSON, and safely pass a user-provided name into a jq filter in a script."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Process json with jq

## Decision table

| Situation | Do |
| --- | --- |
| Pick fields | .items[] \| {name: .metadata.name, phase: .status.phase} |
| Values from shell variables | --arg name "$n" (strings) / --argjson (JSON), never string interpolation into the filter |
| Line-delimited JSON logs | jq -c 'select(.level=="error")' file.ndjson |
| Need all input as one array | -s (slurp), or jq -n with reduce inputs (without -n the first value is consumed as .) |

## Commands and code

```bash
kubectl get pods -A -o json | jq -r '.items[] | select(.status.phase != "Running") | [.metadata.namespace, .metadata.name, .spec.containers[0].image] | @tsv'
jq --arg n "$NAME" '.users[] | select(.name == $n)' users.json
jq -r '.items[]?.id // empty' resp.json   # tolerate missing keys
jq -n '[inputs | .bytes] | add' logs.ndjson
```

## Pitfalls

- Without -r, strings are printed with quotes and escapes; scripts then compare wrong values.
- jq exits 0 even when a select matches nothing; use -e to get a non-zero exit when the last output is null/false.
- Large numbers above 2^53 lose precision in jq 1.6; jq 1.7 preserves literal precision when unchanged.
- Iterating null with [] errors; use []? or // empty.
