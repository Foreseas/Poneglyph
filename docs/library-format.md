# The strict library format

[Back to the README](../README.md)

The bundled library (`src/poneglyph/skill_library/`) and
every root in `PONEGLYPH_SKILL_ROOT` use a strict, portable format, which the MCP
tools require and `poneglyph validate` checks:

- `SKILL.md` starts with `---` frontmatter closed by `---`;
- top-level keys: `name`, `description`, `license`, `compatibility`,
  `allowed-tools` and one `metadata:` mapping; keys match `[a-z][a-z0-9-]*` (hyphens, no
  underscores);
- metadata entries are indented by exactly two spaces;
- values are single-line scalars; unquoted values may not contain `": "` or `" #"`;
- `name` equals the folder name (lowercase hyphenated, max 64), `description` has
  1–1024 characters, `metadata.version` is numeric `major.minor.patch`, the body is not
  empty;
- `metadata.resources` lists every supporting file exactly once (the text links each
  document and says when it helps, which `poneglyph lint` checks);
- optional `metadata.variant-family`, `metadata.variant` and `metadata.variant-default` mark
  the variant a skill covers ([Variants](variants.md)).

See the [skill authoring guide](../src/poneglyph/skill_library/README.md).

## Scaffold a new package

`poneglyph new <id>` writes `<id>/SKILL.md` in the current directory (or under `--dir PATH`).
The id must be a lowercase hyphenated slug of 1..64 characters, the same rule as `name`.
The file is UTF-8 without a BOM and uses LF line endings. Frontmatter includes `name`,
a placeholder `description` (override with `--description TEXT`), `metadata.version`,
placeholder `tags` and `example-task`, and a short body. Replace the placeholders, then
run `poneglyph validate --root <dir>` and `poneglyph lint --strict <dir>/<id>`, which
reports placeholders that are left.
An existing package folder or `SKILL.md` is left unchanged unless `--force` is set;
`--force` rewrites only `SKILL.md` and never deletes other files.

## Optional review fields

These `metadata` keys describe how far a skill was checked. They are optional and never change the search order. Results show
them as one short label ("checked against sources on 2026-12-23", "tested on 1 question: 20/20 with it, 14/20 without"), and a skill
without such a check has none; [what each label means](search.md#how-well-was-a-skill-checked).

- `status`: review state, for example `unverified`, `partial` or `verified`.
- `verified-by` and `sources-checked`: who compared the text with its cited sources and on which date (`YYYY-MM-DD`). Use them only for a documented comparison with the cited sources; `status: verified` without both is flagged by the `verified-without-evidence` lint rule.
- `evaluation`: the result of a comparison test (for example a blind A/B run). It is not a source check. The label reads the scores in the form
  `with-skill 20/20 vs 14/20 without`; several questions are separated by commas.
- `basis`: what the text was written from.
- `not-checked`: what was not checked, such as examples that were not executed. `open` prints it after the label of a skill that was
  compared with its sources ("not covered: ...").
