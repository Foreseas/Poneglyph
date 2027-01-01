# Skill package contract, v1

This contract is for agent integrations and skill authors. The consuming LLM
selects and loads skills from the person's task; the person does not navigate
the catalog or need to know its skill IDs. MCP is the primary agent interface.
CLI and Markdown access support hosts, diagnostics, and package maintenance.

Each immediate child directory is a skill named by its stable, lowercase,
hyphenated ID. It contains `SKILL.md` and any resources it needs. The skill browser
works with any LLM host that can consume MCP, CLI JSON, or Markdown.

```text
skill-root/
  prevent-database-race-conditions/
    SKILL.md
    references/
      race-tables.md
```

## Entry point

```markdown
---
name: prevent-database-race-conditions
description: Choose the narrowest database mechanism that closes a concurrent-write anomaly.
metadata:
  version: "1.0.0"
  tags: "concurrency, debugging"
  requires: "code-reading"
  example-task: "Two checkouts both purchase the last item."
  resources: "references/race-tables.md"
---

# Prevent database race conditions

Include the inputs, expected outcome, essential knowledge, method, examples,
limitations, and observable completion criteria needed for this task.

Read [race tables](references/race-tables.md) for the anomaly-to-fix matrix.
```

Required fields are `name`, `description`, and `metadata.version`. Names must match
their directory and have at most 64 characters. Descriptions contain 1..1024
characters. Versions use numeric `major.minor.patch`. Optional top-level fields
are `license`, `compatibility`, and `allowed-tools`; the last is descriptive only
and never an execution permission. Poneglyph-specific fields stay in `metadata`.

The dependency-free v1 parser supports single-line plain or quoted scalar values
and one flat `metadata` mapping indented with exactly two spaces. Double-quoted
values use JSON string escaping; single-quoted values escape an apostrophe by
doubling it. Quote values containing a colon followed by a space or an inline
comment marker. Full YAML, folded/multiline values, arrays, anchors, and nested
mappings are not supported. This is a documented authoring subset, not a general
importer for all third-party skill formats.

`tags`, `requires`, and `resources` are comma-separated strings; omit them or use
`""` when empty. List the skill's own topic or abbreviation as the first tag (for
example `ssrf`, `xss`, or `jwt`), not a generic tag such as `frontend`: search
gives a bonus to a match in the id or the first tag, so reordering tags changes
the ranking. `example-task` is one representative natural-language request.
Requirements are capability labels assessed by the calling host, not tool names
that Poneglyph assumes exist. For example, `code-reading` can be satisfied by files
already supplied in context or by a suitable repository tool. A host without the
required capability should obtain the missing input or choose another approach.

Every supporting file must be declared once in `metadata.resources` using its
exact package-relative POSIX path. Missing and undeclared files are errors. Link
resources from the skill body and explain when they help. Core instructions must
be usable without opening every reference. Scripts and
binary assets can be packaged as resources, but Poneglyph only returns their data.
Text resources use UTF-8; binary resources are returned as base64 in JSON.

When a skill has a section `## When to use / not`, its last point says what the skill is not for, and says so in its first words: "Not for
...", "Not when ...", "Never ...". "You are pricing software subscriptions." after "You are pricing handmade goods." reads like a second reason to
use the skill. `poneglyph lint` reports such a point as `exclusion-unmarked`.

## Being found

The search knows a skill by its id, title, tags and description. A new skill needs no entry in a word list: agents search with English key words and choose by the
description, so say there what the skill is for, in the words someone would use. Give the skill a topic through its tags (`poneglyph categories --topics`). Then check it:
`poneglyph find "<key words for the task>"`. When to add a search phrase all the same: [Changing the search](../../../docs/development.md#changing-the-search).

## Discovery and loading

`skill_list` and `skill_search` return metadata only. Search weights names, tags,
descriptions, example tasks, and core text, and a match in the id or the first tag
earns a bonus; supporting resource contents are not searched. `skill_open(id, fingerprint)` returns `SKILL.md` content and a resource
inventory. `skill_open(id, fingerprint, resource)` returns only the selected
resource content. CLI equivalents use `skills list`, `skills search`, and
`skills open`; `--format markdown` emits the raw UTF-8 entry point or text resource.

A SHA-256 package fingerprint covers every relative filename and exact file byte.
Pass it from discovery to every open call to detect package changes, including
reference changes without a version bump. Omitting it opens the current package.
Each request captures a fresh catalog; there is no persistent index to rebuild.
Pagination uses `offset` and `next_offset`; if `catalog_fingerprint` changes between
pages, restart browsing to avoid missing or repeating entries.

## Custom roots and validation

By default the browser loads bundled skills plus roots from
`PONEGLYPH_SKILL_ROOT`, separated by the OS path separator (`;` on Windows, `:` on
Unix). Each root contains skill folders. Repeated identical roots are deduplicated;
duplicate skill IDs across different roots are errors rather than silent overrides.
CLI `--root ROOT` replaces the default roots and may be repeated:

```sh
python -m poneglyph skills validate --root /path/to/my-skills
python -m poneglyph skills list --root /path/to/my-skills
```

MCP uses the environment configured for its server process. The browser never
installs skills into a client's native skill directory. Other hosts can consume
the same Markdown or JSON and decide how to apply it.

Validation checks metadata, identity, declared resource existence, regular files,
and package bounds. Links/reparse points are rejected. Limits are 256 KiB per file,
2 MiB and 64 files per package, 128 filesystem entries per package, and 5,000 skills
per catalog. Invalid configured packages return an error; callers can continue
their task without skill retrieval. Validation does not prove instruction quality,
check links and references in the text, or attest that bundled scripts are safe.
`poneglyph lint` finds dead links, pointers to skills that do not exist and supporting files that
no text names.

## Authoring and maintenance

Choose a concrete task with a recognizable input and outcome. Include durable
knowledge that changes decisions, then the method that applies it. Move optional
depth into referenced files. Write representative discovery queries, check that
they select the skill, and exercise realistic tasks to judge usefulness. Structural
validation and retrieval tests alone do not prove better LLM outcomes.

Keep IDs stable and bump versions for published changes. Review the method,
knowledge, resource inventory, and requirements together. This first version serves
one current version per ID; it has no remote registry, dependency resolver, or
automatic updates. To retire a skill, remove its package from the served root and
update any consumers; old open requests then fail explicitly.

`poneglyph list` prints all skills of the bundled collection, `poneglyph categories --topics` its topics.
An agent can combine complementary skills for one task while loading each skill's
optional references only when needed.
