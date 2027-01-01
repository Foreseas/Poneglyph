# Changelog

## Unreleased

### Added

- `poneglyph lint` finds four more kinds of defect: pointers to skills that do not exist (`skill-unknown`), supporting documents that no
  text names (`resource-unmentioned`), table rows with more cells than the header (`table-cells`) and placeholders of `poneglyph new` that
  were not replaced (`placeholder-left`). A new skill therefore passes `lint --strict` only once its placeholders are gone. A test makes sure
  that lint finds nothing in the bundled library.
- Two skills about the knowledge behind good 3D assets, text only: `make-good-roblox-3d-assets` (brief, references, outline before
  forms before detail, calm colour with or without textures, triangles where they show, pivots and collision, a check from the
  player's distance, and a table from "it looks like a toy" to its cause) and `write-asset-skills-from-3d-references` (how an agent
  learns a kind of asset from reference models and turns it into a skill: measure, rebuild one by overlay, test the draft on
  held-out references and a far-away brief, test blind). Both were read and used by fresh agents before release, a market stall
  was built in Blender with and without the first, and the gaps they reported were filled; the revised texts were not tested
  again and nothing was imported into Studio. The library now has 1,321 skills.
- Three skills for 3D assets for Roblox, the first in the library that ship scripts and pictures next to their text:
  `model-roblox-characters` (a figure with sculpted body and face, simulated clothes, modelled hair, baked textures and an R15 rig),
  `model-roblox-set-pieces` (large scenery and props with shared meshes and collision boxes) and `measure-3d-model-references`
  (compare an own model with a reference by overlay, with tables of outline, depth and colour). Each carries its Python toolkit
  (numpy, Pillow) and a check and export through Blender with the settings Roblox Studio documents. Every example was built from a
  fresh copy of the skill folder and taken through Blender 5.3; the import into Studio itself was not run. The three example figures
  differ in build, face, skin, hair and clothes on purpose, and the skill says to start every figure from its brief. Search phrases
  in English and German. `.gitattributes` marks `*.jpg` as binary.
- `poneglyph new <id>` scaffolds a skill package with a valid `SKILL.md` (placeholder description, tags and example-task). `--dir`, `--description` and `--force` are supported. Invalid ids and existing packages without `--force` are refused.
- `poneglyph lint --discovery` runs each linted skill's `example-task` through the same ranking path as `poneglyph find` and warns (`discovery-top3`) when the skill is not in the top 3, or when the query produces no match. The check is opt-in. `--rule discovery-top3` or `--category discovery` also enables it.

### Changed

- The MCP server keeps the loaded catalog between calls and loads it again when a skill file changes. Later calls take under half a second
  instead of more than one.
- Skills are read with several threads. The first load of a library that the computer has never read took about 4 seconds instead of about
  25 on a Windows computer; once the files are cached, the gain is small.
- `skill_open` names similar skills when an id does not exist, and a query without Latin letters is told to use English key words.
- The web UI fits narrow windows, has a dark mode that follows the system, and its copy button gives a command that also works for an
  installed copy.
- With `--json`, wrong arguments give a JSON error too. Typos in commands get a suggestion, `sources add`, `remove` and `list` accept
  `--json` before or after the subcommand, and `categories` and `tags` name an unknown source or category.
- The README's list of links is in one piece again; the discovery check is described in `docs/lint.md`. The guide for skill authors no
  longer asks for search phrases for every new skill.
- The browser skill package splits the list of skill names into further catalog files when one file would pass 60 KiB. `catalog/names.md` stays the entry point and names every other part. Each skill name is listed once, grouped by topic. The 60 KiB catalog-file cap and the 100-file package cap stay the same.

- **The search understands questions better.** On held-out questions over the whole library the right skill is now first for
  80.8 % (before: 60.0 %), for whole German sentences 73.8 % (42.5 %), for short queries as an agent writes them 94.0 % (82.0 %).
  Questions without a matching skill get a clear "no" for 91.8 % (83.5 %). Most of these questions were written by the author of
  this change; see `docs/search-v2-proof.md` for what the numbers do and do not show. What changed:
  - every bundled skill has English and German search phrases in everyday words (`synonyms-en.json`, `synonyms-de.json`,
    `synonyms-symptoms.json` for health problems) and 2,169 more word pairs (`glossary-library.json`);
  - German verb forms and split-off prefixes ("stürzt ... ab"), English nouns and verbs ("preparation", "prepare"), British and
    American spellings, and closed compounds ("sign-up", "signup") find each other;
  - about 1,500 everyday words no longer count against a skill that does not contain them;
  - the no-match gate is one formula, the match strength from 0 to 1, fitted by `tools/calibrate_match.py` to practice questions. It
    replaces the hand-set score limits; tests of those limits were replaced by tests of the match strength.
- Translations are looked up at search time. The index no longer stores generated expansion words (index schema 5; an older index is
  rebuilt by itself).
- `search` prints the command to open a skill only when the first hit is clear, and names the check label of every hit. Hints name the
  installed program with its full path when it is not on `PATH`.
- **Poneglyph searches, the agent chooses.** Everything an agent reads (the skill file of `tools/install.py`, the MCP instructions and tool
  descriptions, the files written by `poneglyph setup`) now describes the same three steps: search with 2 to 6 English key words, choose from a short list by
  the description, read the skill that fits or go on without one. Until now agents were told to use `skill_search`, whose answer
  has 5,600 to 7,300 tokens; the list of `skill_find` has 400 to 800. What sessions with a real agent showed is in `docs/what-was-tested.md`.
- The README is much shorter. Details about installing are in `docs/install.md`, tests with agents in `docs/what-was-tested.md`.
- The description in the skill file names coding tasks first, so that agents consider it there, and on Windows the file shows a path that
  works in Git Bash.
- `poneglyph open` prints a skill without the metadata at the top of its file, on average 30 % of what an agent had to read before; `--raw` prints
  the file as it is. The web page of a skill shows its description instead, and the package for the Gemini app has 84 files instead of 96
  (100 are allowed).
- The installer builds the index during installation, so the first search of an agent is not slower than the next. It prints what only
  the user should change: for Claude Code the two permission rules that allow `find` and `open` without asking, and for Codex one line for
  `AGENTS.md`, because Codex shows its model the names of skills without their descriptions. It never changes a configuration file or a permission itself.
- The word lists are no longer a duty: a new skill needs no search phrases. They help questions in German; with English key words, the right
  skill is in the list almost as often without them (`docs/search-v2-proof.md`).
- A hit of a variant that the query names moves ahead of all others when it reached 35 % of the best score; before, its score was doubled.
- The query guide and the web UI list the topics of the library instead of a single category with all skills.
- 152 skills: the point that says what a skill is not for now says so ("Not for ...", "Not when ..."). Before, "You are pricing software
  subscriptions." stood below "You are pricing handmade goods." as if it were a second reason to use the skill.
- The ten skills that the search returns most often for the practice questions were compared with the sources they cite: nine in full,
  `security-hunt-reasoning` in part, because much of it is its own method. Corrected on the way:
  - `evolve-api-contracts`: `oasdiff breaking` fails a build only with `--fail-on ERR`; whether an added or a removed field needs a default
    depends on the compatibility direction;
  - `rotate-secrets-without-downtime`: wait one JWKS cache lifetime before signing with a new key; after suspected misuse of a key-encryption
    key the payloads need new data keys, not a re-wrap; what alternating users cost; instant updates need Vault Enterprise and do not
    replace the refresh interval;
  - `design-saga-compensation`: how often Step Functions Express runs a workflow, by invocation type; the isolation countermeasures come from
    Frank and Zahle (1998), not from the saga paper of 1987;
  - `security-hunt-reasoning`: CWE Top 25 of 2026 instead of 2025;
  - `store-and-verify-passwords`: publication month of NIST SP 800-63B-4; `design-idempotency-keys`: how long Shopify keeps `@idempotent` keys.

- Three security skills were compared with their sources, corrected and extended, and are now marked as checked:
  - `secure-websocket-connections`: the Node example ended the whole server process when a client sent one message over the size limit; it now
    handles errors, and was run on ws 8.18.1 and 8.23.1. New: how nine frameworks check the Origin header, a ticket flow, close codes and
    reconnecting with jitter;
  - `prevent-nosql-injection`: a Mongoose `String` field does not stop operators such as `$ne`; which Mongoose versions closed gaps in `sanitizeFilter`;
  - `prevent-ldap-injection`: JNDI filter arguments, fixed lists for attribute names, no filter on the password, two traps in ldap3.
- Twenty more skills, those that the search returns most often after the first ten, were compared with the sources they cite and are now
  marked as checked. Wrong advice that is corrected now:
  - `secure-passkey-webauthn-authentication`: a signature counter points to a cloned key as soon as one of the two values is not 0 and the
    reported one is not greater than the stored one. Before, the skill raised the alarm only when both were not 0;
  - `prevent-server-side-template-injection`: `SAFER_RESOLVER` of FreeMarker is not safe for templates that users write; the skill recommended
    it. New: which versions of Twig, Handlebars, LiquidJS and FreeMarker close known gaps, and that Nunjucks has no sandbox;
  - `design-change-data-capture`: Debezium skips TRUNCATE by default, so copies keep the old rows; PostgreSQL rejects UPDATE and DELETE on a
    published table without a primary key;
  - `secure-password-reset-and-account-recovery`: in the Rails example, the block belonged to the wrong call;
  - `contain-prompt-injection-in-agents`: delimiters around untrusted text let 0 to 28 % of the static attacks through, not about 1 %;
  - `prevent-cross-site-request-forgery`: a request without origin headers is not proven to be harmless; Firefox and Safari have no Lax default;
  - `polish-web-interfaces`: a border needs a contrast of 3:1 only when nothing else shows where the control is.
- Outdated statements in the same skills, now as of December 2026:
  - `deliver-and-verify-webhooks`: Stripe keeps an old secret for up to 7 days, not 24 hours; `v2a` replaces `v1a` in Standard Webhooks;
  - `prevent-sql-injection`: mysql2 before 3.25.0 is open to injection even through bound values when MySQL runs with `NO_BACKSLASH_ESCAPES`;
  - `harden-graphql-apis`: the releases of graphql-js and graphql-core that limit the work of validation, and the new name of the token limit;
  - `secure-oauth-authorization-flows`: the MCP specification of July 2026 requires clients to check `iss`;
  - `prevent-host-header-attacks`: renamed settings in Spring Boot 4.2 and .NET 10, and when Spring Boot trusts forwarded headers by itself;
  - `tune-sql-indexes-and-query-plans`: `pg_upgrade` to PostgreSQL 18 loses extended statistics, to 19 it keeps them;
  - `secure-software-supply-chain`: lockfiles for GitHub workflows, which GitHub now recommends over pinned commits; what GitHub blocks by default
    for `pull_request_target` and for caches; npm 12 runs no install scripts of dependencies without approval; waiting times for new releases in
    npm, pip and Dependabot; `npm stage publish`; Rekor v2 no longer supplies signed times;
  - `enforce-object-level-authorization`: which PostgreSQL releases fix the row security gaps of November 2026;
  - `review-code-for-security-flaws` and `prevent-os-command-injection`: OWASP Top 10 of 2025 and CWE Top 25 of 2026.
- `prevent-cross-site-scripting`, `prevent-timing-side-channels` and `write-crash-safe-files` are more precise in a few places.
- 22 skills named test files of their author that were never part of the library (`labs/...`). They now say that these files are not included.
- `export-csv-safely` and `prevent-csv-formula-injection-when-exporting-user-generated-data`: the check for formulas looks at the first visible
  character. Before, `   =1+2` with leading spaces passed. New: XlsxWriter also writes formulas from strings, and LibreOffice evaluates them
  when it converts a CSV file on a server.
- `polish-web-interfaces`: fix widths and states before editing, work in at most three rounds, and name what was not checked.
- The descriptions and tags of all these skills are unchanged, and the totals of all held-out question sets are the same as before.
- Browser skill package for Claude: `verified` skills whose files no longer fit into the limit of 100 files are listed with their address.
  Before, the build stopped. Small skills are included first.
- Browser skill package for Gemini: when the skills no longer fit into 100 files, the files grow in steps of 5 % instead of 25 % and stay below 100 KiB.
- Search evaluation: a skill for the same task as the expected one counts as right. 48 questions left the sets of questions without a skill, because
  a skill for them exists by now; four practice questions that a held-out set contained as well were removed. Of 81 everyday practice questions
  without a skill, 84.0 % now get no hit (before: 90.1 %); the additional hits are marked as weak.
- One recorded MCP call has other scores with the same skills in the same order.
- Browser skill package: the Gemini package built by `tools/build_browser_skill.py --target gemini`
  is now self-contained. It holds the full text of every included library skill and of its
  reference files in topic files under `skills/`, plus an overview `index.md` and index parts
  that name the file and heading of each skill and show its status. The generated parts no
  longer list raw URLs or tell the reader to fetch skill texts. Skill texts are copied
  unchanged. Skills left out on purpose are listed with a reason in `GEMINI_OMITTED` and named
  in the package; the list is empty at the moment. The Gemini
  app rejected the earlier package in its security scan in a test on 2026-12-24, without a
  reason. The self-contained package was uploaded once on the same day; the app could not save it
  and gave no reason. The cause is unknown. The package does not work in the Gemini app at the
  moment.

### Fixed

- Security: the web UI only answers requests addressed to this computer, so a website can no longer read skills and notes through DNS
  rebinding. `serve` explains a port that is in use or invalid, and on Windows two servers can no longer share one port.
- `uninstall`, updates and `setup` of an installation made with `PONEGLYPH_HOME` work on that installation, also when the variable is no
  longer set. On Windows, `uninstall` could remove the installation in the usual folder instead.
- The installer and `uninstall` name a file or folder they cannot change and say what to do, instead of ending with a Python traceback.
  Running the command again finishes the job.
- The web search shows the true number of results with links to further pages, instead of stopping at 50.
- The `find` list no longer loses a skill's "Not for ..." part when it contains a dot (such as "X.509") or starts with "Not when". When
  `skill_find` finds nothing, its advice no longer speaks of "closest skills".
- Mechanical defects in 62 skills: 57 pointers to skills that do not exist, 10 tables that no text pointed to, 5 table rows that were cut
  off, 9 code examples that mixed languages, and a background file that contained a copy of itself.
- `poneglyph lint` misjudged links after or inside a code block that shows another code block, links to files with parentheses in the name,
  and links with spaces or a title in single quotes.
- `make-good-roblox-3d-assets` made assets duller than no skill at all: in five blind pairs its first version lost on
  colour (one tone for everything, metal that turned dark). Version 1.1.0 plans light and dark before colour, asks for one
  focal point and a clear main colour, paints metal when there are no textures, and covers things that are held, sat in,
  opened or climbed. In eight new blind pairs all four judges had it ahead; the numbers are in its background file.
- The browser package for Gemini could not be built since the three skills with scripts and pictures were added: it bundles
  every file of a skill as text and stopped at the first picture. Those three skills are now left out of that package and
  named there with the reason.
- After a normal `pip install` the MCP tools answered every call with an error since the same three skills were added: pip
  compiles their scripts, and the strict catalog took the `__pycache__` files for undeclared skill files. The catalog now
  ignores Python cache files.
- `measure-3d-model-references` no longer answers questions about 3D printers: the bare word "3d" left its tags and search
  phrases. The question set for searches without a skill is back above its floor.
- `tests/test_terminal.py` failed on Windows, where `os.fsdecode` raises for an undecodable byte; the test now builds the
  same string on every platform.
- An MCP server registered from an installation of `tools/install.py` keeps working after an update. Before, the entry that `poneglyph setup`
  wrote or `--print-config` printed named the folder of one version, which the next update removes. Run `poneglyph setup` once to replace an old entry.
- `poneglyph setup` and `tools/install.py` can be used one after the other in any order. Before, each refused to continue when it found the skill
  file of the other. A file that you changed is still left alone.
- An update no longer breaks Poneglyph in agent sessions that are open at that moment. The replaced version stays for a week (at most three of
  them), because a running MCP server reads its skills from it. Before, every call in such a session failed with "cannot read skill root" until the
  agent was started again.
- The MCP tools say that they only read (`annotations`, such as `readOnlyHint`). Without this, Codex CLI asks before each call, and `codex exec`,
  which cannot ask, refused `skill_find` (seen with 0.179.0; with it, the same request works). `poneglyph tools export --format mcp` has them too.
- The installer works when its program folder already holds other files, such as data of an older tool. Before, it stopped. It never changes or
  removes them: `poneglyph uninstall` deletes only what the installer put there, where it used to delete the whole folder.
- On Windows, the installer no longer ends with an error when an agent runs it and a path contains a letter that the code page of the system does
  not have, for example the home folder of "Łukasz" on a German or English system.
- `poneglyph uninstall` works when the home folder is reached through a symbolic link
  (macOS `/var` -> `/private/var`): it no longer stops with "the install manifest names a
  different program folder".
- On Windows, the installer uses long path names, so a home or temporary folder given as an
  8.3 short name (for example `RUNNER~1`) no longer makes the install fail with "the installed
  program does not start".
- On Windows, the installer no longer reports "the installed program does not start"
  when the program folder path contains spaces.
- On Windows, setup no longer reports "USERPROFILE and HOMEDRIVE/HOMEPATH resolve to
  different homes" when both name the same folder, one with an 8.3 short name
  (for example `RUNNER~1`) and one with the long name.
- On Python 3.10, `setup --status` reports a Codex `config.toml` with an unclosed table
  header as an invalid configuration instead of "not configured".
- On Windows, `poneglyph uninstall` no longer fails with "Access is denied" for the
  `python.exe` of its own virtual environment: the launcher runs the removal with the Python
  outside the program folder and returns the exit code of the removal.
- On Windows, the launcher stores the path of its Python relative to its own folder, so a
  user name with umlauts does not depend on the code page of the console.
- The skill file `poneglyph/SKILL.md` written by `tools/install.py` now quotes its `description`,
  which contains `: `, so the frontmatter is valid YAML. An update replaces the earlier unquoted file
  written by this installer; a file edited by the user stays as it is.

### Added

- New command `poneglyph find "<key words>"` and new MCP tool `skill_find`: a short list of up to eight skills with one or two sentences and the
  check label of each, made for an agent that chooses. It says when nothing matches well and shows the closest skills all the same.
- `poneglyph open` names the check label and the further files of a skill, and `open NAME --file references/...` prints one of them.
- The installer says when an agent's configuration starts another copy of Poneglyph as MCP server, and `setup --status` shows it (`this_copy`). Only
  `poneglyph setup` changes such an entry.
- Check labels: results and opened skills say how a skill was checked (compared with its sources, tested with or without a gain). A skill
  for which neither was done has no label.
- 67 groups of skills that cover the same task (`overlaps.json`, 142 skills). None was removed or merged; they no longer weaken each other's
  match strength.
- `categories --topics`: 29 topics for the whole library, also as filter for `search`, `find`, `list` and in the web UI.
- Eight skills for making Roblox games, with search phrases in English and German and the topic `game-development`.
- 36 more Roblox skills: what makes a game good (core loop, first minutes, economy, quests, updates, numbers, publishing), eleven
  genres from simulator to survival, and the systems behind them (enemies, trading, input, camera, animation, sound, light, physics,
  teleports, data across servers, moderation, translation, testing, generated maps, working with an AI agent). They are based on the
  Roblox Creator Docs and on open-source games, which each skill names. The code samples were not run in Roblox Studio.
- `lessons-from-a-roblox-co-op-shooter`: 20 real bugs and improvements from one finished Roblox game, with cause, fix, proof and rule.
- 29 more Roblox skills. Building blocks: player and character lifecycle, loading screens, streaming, zones and triggers, dialogue
  and NPC shops, placement, pets, levels and skill trees, loot, status effects, health and damage, minimaps, codes and group
  rewards, rewarded ads and subscriptions, settings menus, Rojo project setup, exploit audit, working in teams. Eleven more genres:
  RPG, roleplay, story, farming, fishing, mining, sports, dress-up, 2D and top-down, puzzle and escape, turn-based and card games.
  API names were looked up in the Roblox Creator Docs of December 2026; the Luau samples parse (StyLua) but were not run in Studio.
- Seven skills from reading the source of five open-source Roblox games on GitHub (Zombie Strike, Miner's Haven, Vesteria, Slither,
  Traitor): `read-roblox-game-source-code` (how to find out how an unknown project is built), `learn-from-open-source-roblox-games`
  (comparison and which game to open for which question) and one `lessons-from-roblox-...` case study per game with file paths and
  the commit that was read. The games were read, not run; large files were sampled.
- These 36 skills have search phrases in English and German. They were reviewed so that they help with the person's own game and
  are not copied as a design: sample names and tuning values are marked as placeholders, optional features are worded as options,
  and each case study says at the top and in its description that it is a study of another team's game and when each pattern fits.
- Two skills with search phrases in English and German: `prevent-crlf-and-header-injection` (header injection, response splitting and forged log
  lines; compared with its sources) and `record-findings-as-evidence` (reports that separate evidence from guesses; its own method, not tested).
- Lint rule `exclusion-unmarked` for a point under "When to use / not" that does not say that it is an exclusion.
- Nine new question sets (740 questions, 21 of them moved from the older sets), a quality gate over all sets in CI (job "search quality"), and `--find` and `--totals` for
  `tools/eval_search.py`.

- Browser skill package: `tools/build_browser_skill.py` builds `poneglyph-skill.zip` for AI chats
  without commands. It writes one layout for Claude (top folder `poneglyph/`) and one for the
  Gemini app (`SKILL.md` at the ZIP root), both with the same content: instructions, a catalog of
  all library skills by topic with full raw URLs, the full text of the `verified` skills, and the
  license. Topics come from a fixed topic table; a skill can be in two topics, and a list of all
  skill names by topic helps when the topic is unclear. The build is reproducible and checks the
  upload limits. The Gemini app rejected the package in its security scan in a test on 2026-12-24,
  without a reason, so the Gemini upload does not work at the moment. The Claude upload is untested.

- One-sentence setup: `tools/install.py` installs Poneglyph in its own folder with its own virtual
  environment, without pip, pipx, uv or git, and writes one skill file `poneglyph/SKILL.md` into the
  skill folder of each detected agent (`~/.agents`, `~/.claude`, `~/.grok`, `~/.cursor`,
  `~/.gemini`; `~/.codex` counts as `~/.agents`). It can run from a checkout, a ZIP or
  `curl ... | python3`, accepts `--ref` and `--agent`, and changes no configuration file. An existing
  `poneglyph/SKILL.md` that it did not write stops it before anything changes. Running it again updates
  the program; a failed update leaves the previous version working. New command `poneglyph uninstall`
  (or the installer with `--uninstall`) removes only the listed files and what the installer put into the program folder.
- The README starts with the one-sentence setup; pipx and uv are under "Other ways to install".

- Lint rule `verified-without-evidence` (warning, metadata): a skill with `status: verified` needs `verified-by` and a
  `sources-checked` date in `YYYY-MM-DD` form. The optional review fields are described in `docs/library-format.md`.
- MIT license.
- Query guide for searches with no match or only weak matches: CLI text block, `"guidance"` object in
  `--json`, `/api/search` and, as an additive last field, the MCP `skill_search`.
- Weak matches are marked: a returned hit with a scaled score below 500 gets " (weak match)" in the CLI
  and `"low_confidence": true/false` in `--json`, the web UI and `/api/search`. The MCP
  `skill_search` adds the same field per hit; its other fields, their order and the ranking are unchanged.
- No-match gate for the skill search: queries without a matching skill print "No matching skill found"
  (CLI, web UI, `/api/search`) instead of coincidental hits. `tools/eval_search.py --negatives` measures it;
  `tests/fixtures/search_eval/devset-negatives.jsonl` holds 59 queries without a matching skill.
- German search terms for every bundled skill that had none (`data/synonyms-de.json`, loaded with the other
  `synonyms*.json` files). German top-1 on a 90-query probe set rose from about 57% to 87%; the holdout and
  the negatives holdout did not regress.
- The MCP `skill_search` asks the no-match gate when none of the plain ranker's hits is strong: if the
  CLI's gate finds no answer either, the result is an empty `skills` list with the existing `match_hint`
  and `guidance` fields, never an error. A strong hit of the plain ranker is kept as before. Tool names,
  parameters, field names and types are unchanged.
  A query or context that points at a variant family of the catalog (docs/variants.md) keeps its hits.
- The gate no longer rejects queries that spell several id words together ("cross site scriptng"), whose
  topic word is backed by a common word of the entry's id ("cache invalidierung"), or that pair one curated
  synonym with common German verbs or a language name ("Datenwettlauf erkennen Go").
- `search` and `list` print a note on stderr when `--category` or `--in` names a category, tag or source that
  does not exist, instead of an unexplained empty result. Output on stdout, including `--json`, is unchanged.

### Changed

- MCP `skill_search` no longer trusts a strong hit of the plain ranker that only shares part of the query or
  matches it in the body alone: unless the query is the hit's id, matches a hyphenated term or matches every
  query term with one of them in id, tags or description, the no-match gate decides, and an off-topic query
  gets an empty list. A variant family signal keeps the hits only when one of the leading hits belongs to that
  family. Tool names, parameters, fields and types are unchanged.
- A query that spells an entry's exact key or unique id ranks that entry first in both the CLI and MCP search,
  ahead of its variant family default and of a conflicting context.
- The index and the local source list are written owner-only (files 0600, a new state directory 0700) through
  an atomic replace, since they hold copies of indexed notes.
- `lock` and `lock --check` exit 2 instead of reporting success when a source cannot be hashed completely:
  an unreadable file or folder, or a skill folder over the 5000-file limit. The previous lockfile is kept.
- No-match gate: words of a skill's example task no longer count as naming the skill, and a typo repair counts
  only in the id, title, tags or synonyms. One-word queries that are one of a skill's id, title, tag or synonym
  words (`ssrf`, `retry`, `postgres`) are answered instead of rejected, and a one-word first tag ranks its
  skill first. Negatives holdout 55.6% -> 62.2% rejected, short keyword set 86.7% -> 100% top-1; holdout and
  devset top-1/top-3 unchanged.
- MCP `skill_search` builds its rankers once per catalog content and process instead of on every call
  (about 4x faster per query on the bundled library).
- MCP `skill_search`: when the plain word ranker finds no strong match, the query is ranked again with the
  ranker of the CLI and web UI (German and English folding, glossary, per-skill synonyms, no-match gate), so German
  queries such as "Sitzungsprotokoll schreiben" find their skill. Queries with a strong match keep their result
  unchanged. Tool names, parameters and the result envelope and field types are unchanged.
- README rewritten for new users: what Poneglyph is, install with a virtual environment and pip,
  first search and open, MCP setup for any host with `setup --print-config`, and troubleshooting.
- `setup` without a detected client now points to `setup --print-config` for other MCP hosts.
- The command line stops quietly when its reader closes the pipe early (`| head`) instead of
  printing a BrokenPipeError.
- New `tests/test_fresh_install.py`: clone, virtual environment, pip install, search, open and an MCP
  handshake with the official client SDK; runs in CI or with `PONEGLYPH_FRESH_INSTALL=1`.

- CLI output names entries by their full key `<source>/<id>`: the search result lines, the hint
  "Read one with: poneglyph open ...", `list`, and the closest list of the query guide.
- `open` no longer picks one entry silently when a bare id names entries in several sources. It lists
  all candidates on stderr (`<source>/<id>` and path) and exits with code 2; with `--json` it prints
  `{"error", "ambiguous": true, "candidates"}` on stdout. A bare id that names one entry still opens it,
  and a full key or a file path is unchanged. The web UI and `/api/entry/<id>` answer an ambiguous id
  with HTTP 409 and the candidates. The MCP `skill_open` is unchanged.

- Files in one source that share an id no longer overwrite each other in the index: their keys get a
  `~<digest>` suffix from the relative path (index schema 3, rebuilt automatically), and the plain
  `<source>/<id>` is ambiguous. Keys of all other entries are unchanged.
- `open` resolves names strictly: a name with `/` or `\` is a key or a path, never a slug of another id;
  a path suffix that names several files is ambiguous. If an entry's file cannot be read, `open` exits
  with code 2 (web: HTTP 503) instead of printing the indexed copy; `changed_since_index` compares the
  raw file bytes, so a file that is not valid UTF-8 is no longer reported as changed.
- A search whose leading hit is only a coincidental overlap still returns a qualifying hit below it.
- `--json` errors of the index commands are a JSON object on stdout; invalid source configuration
  (for example `"patterns": "*.md"` or an invalid glob) is reported with code 2 instead of a traceback.
- `update --json` has a new field `written`; sources from `PONEGLYPH_EXTRA_SOURCES` are never written to
  the index file.
- The index scan is repeated once when a file changes during it, and a stored index with the wrong
  shape is rebuilt. Linked folders below a source directory are skipped. `sources add/remove` take a
  file lock, so concurrent calls no longer lose an entry. Status-flag patterns are matched one by one,
  so inline flags or repeated group names in a lexicon file no longer break flag detection.
- MCP transport: an input line with invalid UTF-8 gets a parse error instead of ending the server, and
  a request id with a lone surrogate is echoed as a JSON escape. All other MCP output is unchanged.
- `tools/eval_search.py` stops with the line number of an invalid query instead of counting it as a
  correct rejection; `tools/delivery_test.py` checks that the exact key is findable when another source
  shares the bare id.

- `poneglyph search` exits with 0 when nothing matches (it was 1). The MCP `skill_search` is unchanged.
- The default source list holds only the bundled library. Sources of one machine go into the user
  config (`sources.json` in `PONEGLYPH_CONFIG_DIR`, `$XDG_CONFIG_HOME/poneglyph` or `~/.config/poneglyph`);
  extra synonym, glossary and status-flag files can be placed in its `lexicon/` folder.
- The generated word lists are now `synonyms-extra.json` and `glossary-extra.json`.
- The checked-in eval sets are public fixtures (`holdout-public.jsonl`, `devset-public.jsonl`) that only
  reference bundled skills.
- English-only repository: documentation, comments and test descriptions.

## 0.2.6

Search v2 for the skill index. The MCP contract and `skill_search` ranking are unchanged.

### Added

- `poneglyph.fleet_search`: German/English folding, light DE+EN stemmer, typo matching (OSA
  distance 1-2 against the index vocabulary), German compound splitting, synonym and glossary
  expansion built at `update` time from `src/poneglyph/data/*.json` (hand-written plus filtered generated lists).
- Real skills rank above guides and notes; unreviewed drafts and superseded notes rank lower.
- `tools/eval_search.py` (Top-1/Top-3 on a JSONL set) and `tools/delivery_test.py` (search and
  open for every real skill in fresh processes, sha256 against disk).

### Changed

- Sources can skip earlier note revisions (`name-rN.md` is skipped when `name.md` exists; source option `drop_revisions`).
- `open --raw` into a pipe prints the file byte for byte (no trailing newline change).
- Index schema 2 (adds `synonyms`, `expansions`, `draft`, `superseded`, the lexicon fingerprint and
  the body vocabulary); older index files are rebuilt automatically.

## 0.2.5

Rewrite of the engine as a shared skill browser for AI agents.
The MCP contract (`skill_list`, `skill_search`, `skill_open`) is unchanged.

### Added

- Skill index over configurable sources (`src/poneglyph/sources.default.json`,
  `poneglyph sources add/remove`, `--source`, `PONEGLYPH_EXTRA_SOURCES`), stored in
  `var/index.json` and rebuilt automatically when source files change.
- New commands: `search`, `list`, `open`, `categories`, `update [--pull]`, `sources`,
  `serve` (loopback-only web UI), `validate`, `mcp`.
- Tolerant frontmatter reader for Markdown files (nested mappings, lists, block scalars).
- `bin/poneglyph` and `bin/poneglyph-mcp`: stable, install-free entry points.
- MCP compatibility golden test against the 0.2.3 engine.

### Changed

- The strict catalog moved to `poneglyph.library` (`poneglyph.skills` re-exports it);
  ranking moved to `poneglyph.search` and is shared by the catalog and the skill index.

### Kept for compatibility

- `skills list/search/open/validate/index`, `tools export --format openai|anthropic|mcp|openapi` and the
  modules `poneglyph.service`, `poneglyph.skill_index`, `poneglyph.tool_export` and `poneglyph.skills`
  (thin re-exports of `poneglyph.library` where the code moved). The 0.2.4 search speed-ups
  (lazy compound phrase texts, memoised stemmer) are carried over into `poneglyph.search`.

## 0.2.4

### Changed

- Searches without a hyphenated compound term are several times faster: the
  phrase texts that compounds such as `one-way-hash` are matched against are now
  built only when a query contains one, and the stemmer memoises its results. Results, scores, order,
  and `matched_terms` are unchanged.
- The sdist now includes `CHANGELOG.md`.

## 0.2.3

### Added

- `python -m poneglyph tools export --format openai|anthropic|mcp|openapi` prints
  `skill_list`, `skill_search`, and `skill_open` as OpenAI function-calling tools,
  Anthropic tools, an MCP `tools/list` result, or a documentation-only OpenAPI 3.1
  document. All formats are generated from the MCP tool definitions.
- `python -m poneglyph skills index --json` prints a read-only, deterministic index
  of the catalog: `schema_version`, and per skill `id`, `version`, `fingerprint`,
  `bytes`, `est_tokens` (bytes / 4, rounded up), `tags`, `requires`, `resources`
  (`path`, `bytes`, `sha256`), and `sections` (`## ` headings).
- `python -m poneglyph setup --print-config [CLIENT]` prints the MCP registration
  that setup would create for `generic`, `kiro`, `claude`, `codex`, `opencode`,
  `agy`, or all of them, and writes nothing.
- README section "Integrations" on binding any AI host or CLI through stdio MCP,
  CLI JSON, or exported schemas.

### Changed

- New `poneglyph.service.SkillService` holds argument validation and dispatch for
  listing, searching, and opening skills. The MCP tools and the CLI are now thin
  adapters over it. MCP tool names, input schemas, payloads, error texts, and the
  stdio protocol are unchanged.
- README: a hyphenated query word that contains an ignored word counts as its own
  term for the coverage tiebreak and the multi-word body-only cutoff (documents
  existing behaviour).
