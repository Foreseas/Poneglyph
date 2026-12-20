---
name: write-flashcards
description: "use this when you turn study material, lecture notes, a textbook chapter or exam topics into question-answer flashcards for spaced repetition apps like Anki: one fact per card, clear cues, cloze deletions, avoiding lists and ambiguous prompts, and import formats. Not for building a full study schedule."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "learning, flashcards, anki, spaced-repetition, study, memorization"
  example-task: "Turn a chapter about the human heart into 30 Anki flashcards."
---
# Write flashcards

## When to use / not
- Use to create cards from material the learner already understands.
- Not for planning study time (see plan-exam-study-schedules).

## Card rules
1. **Understand first, then memorise**: cards summarise learned material; do not card what is not understood.
2. **One fact per card** (minimum information principle). Split long answers.
3. **Precise prompt with one correct answer**: "Which valve separates the left atrium and left ventricle?" not "Heart valves?"
4. **Cloze deletions** for definitions and sentences: "The {{c1::mitral}} valve separates …".
5. **Avoid lists and sets**: break into ordered cloze cards or a mnemonic.
6. **Add context cues** when needed (subject tag, short hint) to prevent confusion between similar cards.
7. **Use images** for anatomy, maps, diagrams (image occlusion).
8. **Both directions** only where both are useful (term ↔ definition).
9. **Source tag** on each card for later checking.

## Import
- Anki imports plain text/CSV with one **note** per line (a single note can generate multiple cards, e.g. multiple cloze deletions or reversed cards): keep Basic notes (Front, Back, optional Tags) in separate import files from Cloze notes (Text with `{{c1::…}}`, Extra, optional Tags), using tab or semicolon delimiters and UTF-8 encoding.

## Pitfalls
- Cards with long answers get "partly right" and fail reviews.
- Memorising sentences verbatim instead of the idea.
- Too many new cards per day leads to review pile-ups; start with ~10–20.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
