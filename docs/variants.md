# Variants

[Back to the README](../README.md)

Many tasks come in variants: a UI can be minimal or glassmorphism, a text formal or casual, a
post can be meant for LinkedIn or a newsletter, code can be functional or object-oriented, a
form can be built in React or Vue. When a request implies a variant, search prefers the skill
for that variant over a generic one, and it says which variants exist.

## Marking a skill's variant

Three optional keys in the `metadata:` mapping (single-line values, like every other key):

| Key | Value | Meaning |
| --- | --- | --- |
| `variant-family` | slug, e.g. `ui-visual-style` | the task the variants belong to |
| `variant` | slug, e.g. `glassmorphism` | the variant this skill covers |
| `variant-default` | `"true"` or `"false"` | the variant to use when a request names none (at most one per family) |

```yaml
metadata:
  version: "1.0.0"
  variant-family: "ui-visual-style"
  variant: "glassmorphism"
  tags: "ui-design, glassmorphism, frosted-glass"
```

`variant-family` and `variant` go together. Skills without these keys stay valid and are
ranked exactly as before. `poneglyph lint` checks the keys (see [Lint](lint.md#rules)): both
set, lowercase hyphenated slugs, `variant-default` true or false, a family and variant the
search vocabulary knows (a warning, so `lint --strict` fails on it), and at most one default
per family among the linted skills.

## Families and variants

The vocabulary lives in `src/poneglyph/data/variants.json`. Each variant has strong phrases
(always name it), weak phrases (only count together with a cue word of the family, such as
"landing page" or "tone"), "not" phrases that cancel it (such as "bug report" for the report
variant) and aliases (other variant names in skill metadata that mean the same). English and
German phrases are listed; matching ignores case, accents and punctuation.

| Family | Variants (aliases) |
| --- | --- |
| `ui-visual-style` | `minimal-swiss` (`minimal`), `brutalism`, `glassmorphism`, `neumorphism`, `material` (`material-3`, `material-design`), `editorial`, `dashboard-data-dense` (`dashboard`), `playful` (`playful-illustrative`), `luxury`, `retro` |
| `writing-tone` | `formal`, `casual`, `marketing`, `technical` |
| `marketing-channel` | `linkedin`, `x`, `newsletter`, `landing-page`, `cold-outreach` |
| `data-output` | `report`, `dashboard`, `executive-summary`, `meeting-minutes`, `research-brief` |
| `code-paradigm` | `functional`, `oop` |
| `framework` | `react`, `vue`, `angular`, `svelte`, `django`, `flask`, `fastapi`, `express`, `spring`, `rails`, `aspnetcore` |

A new family or variant is one entry in that file plus a test.

## How ranking uses it

Search ranks as usual, then:

1. It looks for variant signals in the query and, when the query names none, in the optional
   context (framework names, file names, the target channel or style).
2. A hit of a named variant moves ahead of all other hits (if it already reached 35% of the best
   hit), and hits of other variants of that family score half. In the CLI search, a hit of a
   named variant also passes the no-match gate.
3. When a family is implied (a cue word with one of its skills among the first hits, or the
   first hit has a variant) but no variant is named, the default variant moves to the top of
   that family's hits.
4. Each involved family is described in the result: the selected variant, the pick, the
   default and the alternatives.

A catalog without variant metadata returns exactly what it returned before.

## Results

`skill_search` (MCP) takes an optional `context` string (at most 4000 characters). The CLI
takes `--context TEXT` and `--context-file FILE` (the file name and the start of the file,
e.g. `package.json`), both repeatable, on `poneglyph search` and `poneglyph skills search`.

`find` and `skill_find` have no such option: their short list shows the skills of all variants side by side, and the agent
chooses by the description.

When a skill with a variant is involved, results of `search` and `skill_search` gain two additive fields:

- on each hit with a variant: `variant`: `{"family", "name", "default"}`;
- on the result: `variants`, a list with one entry per involved family:

```json
{
  "family": "ui-visual-style",
  "selected": "glassmorphism",
  "requested": ["glassmorphism"],
  "pick": {"id": "design-glassmorphism-interfaces", "variant": "glassmorphism"},
  "default": {"id": "design-minimal-swiss-interfaces", "variant": "minimal-swiss"},
  "alternatives": [{"id": "design-brutalist-interfaces", "variant": "brutalism"}],
  "source": "query"
}
```

`selected` is the named variant (vocabulary name) or `null`; `requested` lists every named
variant, also those no skill covers; `pick` is the skill to open for this family; `default`
is `null` when no skill is marked default; `source` is `query`, `context` or `results`
(the family was implied by the first hit). In the CLI, ids are full keys (`library/...`).
The text output adds one line per family:

```text
Variant (ui-visual-style): glassmorphism, from the query. Alternatives: brutalism (library/design-brutalist-interfaces), ...
```
