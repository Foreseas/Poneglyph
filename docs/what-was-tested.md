# What was tested

[Back to the README](../README.md)

How well the search finds the right skill is described in [Search quality](search-v2-proof.md).

## Does it make an agent better?

That is not proven yet.

- **Whole tasks:** in a blind A/B test with 38 software-engineering tasks, the agent with the skill browser won 22, lost 13 and tied 3
  against the same agent without it (mean score 18.1 vs. 17.7 out of 20). With no real difference, a result this uneven comes up about
  one time in six (sign test, p = 0.18). On the 8 tasks without a matching skill it opened none and was not worse. The test is older
  than the search with `find`, and its raw data are not in this repository.
- **Single skills:** 247 skills have a blind test with one question each. The answer with the skill was better for 117 and equal for 130
  (mean score 20.0 vs. 19.2 out of 20). Most questions were too easy to show a difference: for 205 of them the agent had 19 or 20 points
  without the skill. No skill did worse, so weak versions were probably not kept, and the real gain may be smaller.

## Installation and agents

Tested on Linux (Debian) with Python 3.13: installation from the checkout, from a ZIP and from the
downloaded script, update, interrupted update and removal. Also tested there: Grok CLI set up Poneglyph
from the sentence above, and new Grok CLI sessions then searched and
opened skills for ordinary tasks without being told to.

Claude Code 2.1.357, Codex CLI 0.180.0 and Gemini CLI 0.74.1 were checked on Linux, without login,
in a separate home folder with the skill file written by the installer:

- Claude Code lists `poneglyph` among its skills and slash commands in the init event of
  `claude -p "hi" --output-format stream-json --verbose`.
- Codex CLI lists `poneglyph` under "Available skills" in `codex debug prompt-input`.
- Gemini CLI lists `poneglyph` in `gemini skills list`.

With the skill file removed, none of the three lists it. With the earlier skill file whose header was
not valid YAML, all three still list it. Whether a session uses the skill was not tested for Claude Code
and Gemini CLI, because that needs a login.

The text of the skill file was rewritten around `poneglyph find` afterwards; the file format did not change.
On 2026-12-25 Codex CLI 0.179.0 (model gpt-6.3-astra) worked with the new file on Windows. The tasks did not mention Poneglyph:

- **It searches by itself.** In all six tasks with a suitable skill, three about code and three from everyday life, it searched with a
  few English key words and read a skill that fits. For a poem it searched twice, saw nothing suitable and wrote it without a skill; for
  the translation of one sentence it did not search. Ten tasks with an earlier wording of the file went the same way (seven of seven).
- **The agent chooses, not the ranking.** In three of the six tasks, the skill it read was not the first in the list.
- **It chooses well.** In two more sessions it had to name the skill for 100 practice questions, or none, using only `poneglyph find`. For all
  70 with a suitable skill it named a right one (68 times the expected skill, twice another one for the same task), and for 29 of the 30
  others none. For "roblox leaderboard script" it named the skill for Luau scripts, which is newer than the question set.

What this does not show: it was one agent with one model, and the global `AGENTS.md` on that machine has a paragraph about Poneglyph. Since
version 0.176.0, [Codex CLI shows the model only the names of skills, not their descriptions](https://learn.chatgpt.com/docs/build-skills#skill-descriptions-in-codex-cli).
Without such a paragraph, Codex may not notice what the skill is for; that was not tested. This is why the installer prints a line to add.

On GitHub's Windows, macOS and Ubuntu machines with Python 3.12, a CI job installs from the checkout into
a separate home folder whose path contains an umlaut, spaces and `&`, searches, opens a skill, installs
again and uninstalls, then checks that the home folder is the same as before. No AI agent runs in that job.

Cursor was not tested.
