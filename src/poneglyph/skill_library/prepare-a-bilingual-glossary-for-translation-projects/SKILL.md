---
name: prepare-a-bilingual-glossary-for-translation-projects
description: "use this when building a structured source-and-target terminology glossary before translating product UI, manuals, or marketing docs so translators and reviewers use consistent terms everywhere. Not for enterprise TBX ontology engineering."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "writing, translation, localization, glossary, terminology"
  example-task: "Build a 50-term English-to-German UI and documentation glossary with Do-Not-Translate rules before hiring a translator."
---
# Prepare a bilingual glossary for translation projects

## When to use / not
- Launching a multi-page translation, app localization, or multi-translator documentation project where inconsistent terminology would confuse users.
- Large-scale ISO 30042 TBX enterprise terminology databases managed by dedicated computational linguists.

## Steps
1. Extract 30 to 100 high-frequency, domain-specific, or ambiguous terms from the source text: product feature names, UI labels, legal/compliance terms, and recurring verbs.
2. Create a clean UTF-8 spreadsheet with columns: `Source Term`, `Target Term`, `Part of Speech`, `Context / Definition`, `Do Not Translate (Y/N)`, `Forbidden / Avoid`, and `Notes / Gender`.
3. Explicitly mark brand names, code identifiers, placeholder tokens, and product tiers as `Do Not Translate (Y)` (NEVER put real API keys, secrets, or confidential sample data in a glossary).
4. Include short real usage sentences for ambiguous words (for example, 'Save' as a button verb vs. 'save' as a discount) and specify target-language formality (e.g., German `du` vs. `Sie`, French `tu` vs. `vous`).
5. Have a native domain reviewer approve the glossary BEFORE bulk translation starts—resolving terminology upfront avoids costly rework across dozens of translated pages.
6. Export cleanly to UTF-8 CSV or TBX/XLSX for CAT tools (Crowdin, Phrase, Trados, OmegaT) and version-date updates as new features ship.

## Pitfalls
- Translating a 10,000-word project first and creating the glossary afterward.
- Listing bare source words with no part of speech or context, leaving translators guessing between noun and verb meanings.
- Mixing formal and informal pronouns (`du` and `Sie`) across different screens of the same app.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
