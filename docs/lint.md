# Skill linter

[Back to the README](../README.md)

`poneglyph lint` checks skills for structure problems and risky content and gives each skill a score from 0 to 100. It reads files only: nothing is executed, fetched or changed.

```sh
poneglyph lint                                    # every skill source in the index configuration
poneglyph lint path/to/my-skill                   # one skill folder (or its SKILL.md)
poneglyph lint path/to/skills --json              # a whole skills root, machine-readable
poneglyph lint path/to/skills --format sarif      # SARIF 2.1.0 report for code scanning
poneglyph lint path/to/skills --format github     # GitHub Actions workflow command annotations
poneglyph lint --strict                           # warnings fail too
poneglyph lint --min-score 90                     # fail if any skill scores below 90
poneglyph lint --summary-only                     # aggregate counts and average score only
poneglyph lint --rule broken-link                 # run only specific rule(s) (repeatable)
poneglyph lint --ignore-rule description-short    # skip specific rule(s) (repeatable)
poneglyph lint --category security                # run only rules in a category (repeatable: metadata, structure, security, variant, discovery)
poneglyph lint --discovery                        # rank each example-task with find; warn when the skill is not in the top 3
poneglyph lint --list-rules                       # print rule codes, severities, categories and descriptions
poneglyph lint --list-rules --category variant    # filter the rule catalog by --category / --rule / --ignore-rule
poneglyph lint --list-rules --json                # rule catalog as JSON
```

A skill is a folder with a `SKILL.md`. A path that contains `SKILL.md` is one skill; any other folder is treated as a root whose direct sub-folders are skills.

## Score and exit code

- Score: 100, minus 25 per error and 8 per warning, never below 0.
- Status per skill: `clean` (no findings), `warning` or `error`.
- Exit code: 0 when there are no errors, 1 when any skill has an error (or a warning with `--strict`, or any skill below `--min-score N`), 2 for bad arguments (missing path, no skills found, out-of-range `--min-score`, or unknown `--category` / `--rule` / `--ignore-rule` value).
- `--summary-only` omits per-skill lines in text output and returns `{"summary": {...}}` with `--json`.
- `--category CAT` (`metadata`, `structure`, `security`, `variant`, `discovery`), `--rule CODE` and `--ignore-rule CODE` are repeatable filters that compose cleanly across text, `--json`, `--format sarif`, `--format github`, `--summary-only`, and `--list-rules`; scores and statuses are recalculated from the kept findings.
- `--discovery` adds the [discovery check](#discovery-check).
- `--format github` emits percent-escaped GitHub Actions `::error` / `::warning` annotations (with `file`, optional `line`, and `title=<rule>`) and composes with `--strict`, `--min-score`, `--category`, `--rule`, and `--ignore-rule` (combining with `--list-rules`, `--summary-only`, or `--json` exits 2). The same shared annotation formatter also powers `poneglyph doctor --format github`, `poneglyph sources check --format github`, and `poneglyph update --check --format github`.
- `--list-rules` prints rule codes, severities, categories (`metadata`, `structure`, `security`, `variant`, `discovery`) and descriptions from `lint.RULES` without needing a target path (`{"rules": [{"code", "severity", "category", "description"}, ...]}` with `--json`), and accepts `--category CAT` / `--rule CODE` / `--ignore-rule CODE` filters. `--format sarif` exposes each rule's category under `properties.category`.
- `--json` prints `{"skills": [...], "summary": {...}}`. Each finding has `rule`, `severity`, `file`, `line` (or null) and `message`. Messages never repeat a secret; they show only its first characters and length. With exit code 2, `--json` prints `{"error": "..."}` on stdout instead.

## Rules

Structure checks:

| Rule | Severity | What it flags |
| --- | --- | --- |
| `frontmatter-missing` | error | SKILL.md has no closed `---` frontmatter block (or cannot be read) |
| `frontmatter-invalid` | error | the frontmatter does not parse into a mapping |
| `name-missing` | error | frontmatter has no `name` |
| `description-missing` | error | frontmatter has no `description` |
| `name-mismatch` | error | `name` differs from the folder name |
| `description-short` | warning | description shorter than 20 characters |
| `description-long` | error | description longer than 1024 characters |
| `body-empty` | error | nothing after the frontmatter |
| `size-file` | error | a file larger than 256 KiB |
| `size-package` | error | the folder is larger than 2 MiB |
| `size-files` | warning | more than 64 files in the folder |
| `size-long` | warning | SKILL.md body longer than 800 lines |
| `broken-link` | error | a relative Markdown link to a file that does not exist |
| `link-outside` | warning | a relative link that leaves the skill folder |
| `skill-unknown` | warning | the text sends the reader to a skill ("see `some-skill-name`", "use `some-skill-name`") that is neither beside this skill, among the linted ones nor in the bundled library. Only names of three words or more are checked |
| `resource-unmentioned` | warning | a supporting `.md`, `.txt` or `.rst` file that no other text of the skill names, by its path, its file name or its folder (`references/`). `metadata.resources` alone does not count, because it does not say when the file helps; license and readme files are left out |
| `table-cells` | warning | a table row with more cells than the header, mostly because of a pipe character inside code. Markdown does not show the extra cells; put a backslash before the pipe or use other words |
| `placeholder-left` | warning | placeholders of `poneglyph new` that were not replaced |
| `heading-duplicate` | warning | duplicate sibling Markdown heading under the same parent section |
| `heading-empty-section` | warning | Markdown heading with no body content or subheadings before the next section |
| `exclusion-unmarked` | warning | the last of several points under "When to use / not" does not start as a limit ("Not for ...", "Not when ...", "Never ...", "See a doctor ..."), so it reads like one more reason to use the skill |
| `variant-incomplete` | error | `metadata.variant-family` without `variant` or the other way round; `variant-default` without both ([variants](variants.md)) |
| `variant-invalid` | error | a variant value that is not a lowercase hyphenated slug, or `variant-default` that is not true or false |
| `variant-unknown` | warning | a variant family or variant the search vocabulary does not know, so a query cannot name it |
| `variant-default-conflict` | warning | several linted skills claim the default variant of the same family |
| `verified-without-evidence` | warning | `metadata.status` is `verified` (case-insensitive) but `metadata.verified-by` is missing or blank, or `metadata.sources-checked` is not a real `YYYY-MM-DD` date |
| `discovery-top3` | warning | only with `--discovery`: the skill's `example-task` does not find the skill among the first three ([discovery check](#discovery-check)) |

Security scan (all text files in the skill folder; binary files are skipped; links and code spans inside fenced blocks are ignored only for the link checks):

| Rule | Severity | What it flags |
| --- | --- | --- |
| `pipe-to-shell` | warning, error in scripts | `curl` or `wget` piped into `sh`, `bash`, `zsh` (optionally with `sudo`) |
| `rm-rf-root` | warning, error in scripts | `rm -rf` on `/`, `~` or `$HOME` |
| `secret-aws-key` | error | AWS access key id (`AKIA` or `ASIA` plus 16 characters); the key printed in AWS documentation is allowed |
| `secret-private-key` | error | a PEM private key header followed by key material (the header alone is fine) |
| `secret-generic` | error | `api_key`, `secret`, `token` or `password` assigned a literal of 24+ characters; placeholders (`your`, `example`, `${...}`, low-variety values) are ignored |
| `base64-blob` | warning | an unbroken base64-looking run of 400+ characters |
| `agent-injection` | warning | text such as "ignore all previous instructions" or "without telling the user" |
| `script-network` | warning | an executable script (known script extension or shebang) that calls `curl`, `wget`, `requests`, `urlopen`, `fetch(` and similar |

## Discovery check

`poneglyph lint --discovery` searches for each skill's `metadata.example-task` in the same way as `poneglyph find` and warns (`discovery-top3`)
when the skill is not among the first three results or the query has no match. The message names the rank (or `no match`) and the skills
above it. Skills without an `example-task` are skipped. `--rule discovery-top3` and `--category discovery` switch the check on too; without
any of these options it does not run, and findings and scores stay as they are. With explicit paths the skills under those paths are ranked, otherwise
the configured skill sources. The index is built once per run.

## Limits

Documentation may quote a dangerous command as a bad example, so the pattern rules are warnings in Markdown and errors only in script files. The list is deliberately small and conservative: a clean result is not a security audit, and a warning is a prompt to read the line, not proof of harm.
