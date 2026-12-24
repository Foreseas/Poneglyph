# MCP contract

[Back to the README](../README.md)

## Use it from an AI agent (MCP)

Poneglyph includes an MCP server that speaks stdio. Print the configuration for your
machine:

```sh
poneglyph setup --print-config
```

The `generic` entry contains a block you can paste into any MCP host that starts local
stdio servers, in the common `mcpServers` format:

```json
{
  "mcpServers": {
    "poneglyph": {
      "command": "/path/to/.venv/bin/python",
      "args": ["-I", "/path/to/site-packages/poneglyph/_mcp_bootstrap.py"]
    }
  }
}
```

Use the exact paths that `--print-config` prints; `poneglyph-mcp` (installed next to
`poneglyph`) and `python -m poneglyph.mcp` start the same server. The agent then has three tools:

- `skill_search` with a `query`: ranked skills with `id`, `description` and `fingerprint`;
- `skill_open` with an `id` (and optionally the `fingerprint`): the full skill text;
- `skill_list`: the whole catalog, page by page.

For Kiro CLI, Claude Code, Codex, OpenCode and Antigravity (`agy`), `poneglyph setup` registers
the server itself (`setup --dry-run` shows what it would change). The full tool contract is in
[Contract](#contract) below.

## Integrations

- MCP hosts: stdio server `python -m poneglyph.mcp` (or `poneglyph-mcp`, or `bin/poneglyph-mcp` in a checkout).
  `poneglyph setup` registers it with Kiro CLI, Claude Code, Codex, OpenCode and
  Antigravity (`agy`); `setup --print-config` prints the registration without writing.
- Other runtimes: `poneglyph tools export --format openai` (or `anthropic`, `mcp`, `openapi`); `poneglyph skills index --json` prints a read-only catalog index.
- The MCP tools serve the strict catalog only (bundled library plus
  `PONEGLYPH_SKILL_ROOT`), exactly as in 0.2; the index of other sources is a CLI and web UI
  feature and is not exposed over MCP.

## Contract

Host integrations should target this interface. It is pinned by
`tests/test_mcp_contract.py`.

**Versioning.** Removing or renaming a tool, argument, or result field, tightening
an accepted value, or changing what a field means is a breaking change: it is
announced to consumers before it lands and ships only with the next minor version
(for example `0.3.0` after `0.2.x`). Additive changes, such as a new tool, a new
optional argument, or a new result field, ship in a patch version. Consumers should
ignore tools and result fields they do not know; a pin such as `>=0.2.0,<0.3.0`
then stays compatible.

**Handshake.** `initialize` requires `protocolVersion` (non-empty string),
`capabilities` (object), and `clientInfo` with non-empty string `name` and
`version`; otherwise it fails with JSON-RPC error `-32602`. It answers with
`protocolVersion` `2024-11-05` (also when the client requests another version),
`serverInfo` `{"name": "poneglyph", "version": <package version>}`, `capabilities`
`{"tools": {"listChanged": false}}`, and agent `instructions`. `ping`,
`tools/list`, and `tools/call` are supported.

**Tools.** Version 0.2 provides the three tools below. Unknown arguments are
rejected (`additionalProperties: false`), and so is `null` for any argument; omit
optional arguments instead.
Hosts and `poneglyph setup` require these three tools (each with an
`inputSchema`) and tolerate additional ones, so an additive tool does not
break existing integrations.

| Tool | Arguments | Required |
| --- | --- | --- |
| `skill_list` | `tags` (array of at most 20 strings, each 1–100 chars), `limit` (1–100, default 20), `offset` (0–5000, default 0) | none |
| `skill_search` | `query` (1–1000 chars, containing at least one word or number), plus `tags`, `limit`, `offset`, and the optional `context` (at most 4000 chars, added after 0.2.3; see [Variants](variants.md)) | `query` |
| `skill_open` | `id` (lowercase hyphenated skill name, max 64 chars), `fingerprint` (64 lowercase hex), `resource` (exact path from the skill's `resources`; `SKILL.md` is not a resource) | `id` |

`tags` keeps only skills that carry every given tag (case-insensitive).

**Results.** Every successful call returns one `text` content item containing JSON,
with `isError: false`.

- `skill_list` / `skill_search`: `skills`, `total`, `offset`, `next_offset`
  (`null` on the last page), `catalog_fingerprint`, `open_tool`, `hint`. Each skill
  has `id`, `name`, `description`, `version`, `tags`, `requires`, `example_task`
  (string or `null`), `fingerprint`. `skill_list` is sorted by `id`; search hits
  add `score` and `matched_terms` and are sorted by `score` (descending); equal
  scores are ordered by how many distinct query terms appear in the id, tags or
  description, then by `id`. A hyphenated query word that contains an ignored
  word (such as `one-way-hash`) also counts as its own term, both for this
  tiebreak and for the multi-word body-only cutoff.
- `skill_search` only, added after 0.2.3 (additive, nothing above changes):
  each hit has `match_quality`: `"weak"` when `low_confidence` is true, else `"strong"`. A hit always matched at least one query term, so `match_quality` is never `"none"` on a hit; no match at all is an empty `skills` list.
  The result has `confident` (boolean: at least one hit in the whole result is strong) and, only when `confident` is false, `match_hint` (`hint` keeps its old meaning): "No matching skill for this query; answer without one." when there is no hit, or a warning that only weak matches were found.
  Both fields use the same weak-match rule as `low_confidence`, so hits, order and scores are unchanged. These fields come after `hint` and before `guidance`.
  Only when a skill with variant metadata is involved: hits with a variant carry `variant`, the result ends with `variants`, and hits of a named variant can move up ([Variants](variants.md)). Catalogs without variant metadata return exactly the fields and order above.
- `skill_search` only, added after 0.2.6 (additive, nothing above changes): `answer` is the decision of
  [`poneglyph find`](search.md#find-one-decision) for the query. `outcome` is `"open"` (one clear skill), `"choose"` (up to three) or `"none"`,
  `next` says in one sentence what to do, and `skills` lists the skills it is about, each with `id`, `description` and `check` (how well it
  was checked). It comes from the multilingual ranker of the command line and may name another skill than the first hit in `skills`. It stands after
  `confident` and `match_hint` and is missing only when the query contains no usable word for that ranker. A host that uses only
  `answer` can pass `limit` 1 to keep the reply short.
- `skill_open` without `resource`: the skill fields plus `content` (the full
  `SKILL.md`), `encoding` (`utf-8`), `metadata`, `compatibility` (string or
  `null`), `resources` (each `path`, `bytes`, `sha256`), and `usage`.
- `skill_open` with `resource`: the skill fields plus `resource`, `content`, and
  `encoding` (`utf-8`, or `base64` for files that are not valid UTF-8).

**Tool descriptions.** The descriptions tell the agent when to call each tool: `skill_search` before answering a task that could have a matching skill, `skill_open` after a search or list found a match, `skill_list` to browse when a search finds nothing. Descriptions are free text and may be reworded in a patch version; names and input schemas are fixed.

**Errors.**

- Tool errors: caller mistakes (missing, unknown, or `null` arguments, invalid
  values, unknown skill, unlisted resource) and a stale fingerprint (`skill changed
  since discovery; search or list again`) return `isError: true` with a plain-text
  message in the text item, not JSON.
- The catalog is loaded on every tool call. If loading fails (for example an
  invalid skill under `PONEGLYPH_SKILL_ROOT`), every tool call returns
  `isError: true` with the load error until the catalog is fixed; `initialize`
  and `tools/list` still work.
- JSON-RPC errors: an unknown tool name, a missing or empty `name`, or
  `arguments` that is not an object fail with `-32602`, as do non-object `params`.
  Unknown methods fail with `-32601`, invalid requests with `-32600`, and
  unparseable JSON with `-32700`.

**Anchor skills.** `design-websites`, `build-responsive-layouts`, and
`polish-web-interfaces` are always bundled.
