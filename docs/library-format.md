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
- `metadata.resources` lists every supporting file exactly once;
- optional `metadata.variant-family`, `metadata.variant` and `metadata.variant-default` mark
  the variant a skill covers ([Variants](variants.md)).

See the [skill authoring guide](../src/poneglyph/skill_library/README.md).
