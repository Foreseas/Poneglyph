---
name: transcribe-voice-memos-into-timestamped-interview-minutes
description: "use this when converting recorded interviews or voice memos into accurate, speaker-labeled, timestamped notes with consent and privacy hygiene. Not for certified courtroom verbatim transcripts."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "productivity, transcription, interviews, audio, notes"
  example-task: "Turn a 40-minute user-research voice memo into clean speaker-labeled minutes with `[MM:SS]` quote anchors."
---
# Transcribe voice memos into timestamped interview minutes

## When to use / not
- You recorded a research interview, oral history, or brainstorming memo and need searchable, verifiable written minutes.
- You require legally certified verbatim court reporting or have not obtained participant recording consent.

## Steps
1. Confirm recording consent AND permitted transcription/sharing scope (who may read transcripts, whether cloud STT is prohibited) before processing, and store raw audio in an access-controlled folder.
2. Run a verified local/offline or approved privacy-compliant STT engine (confirm built-in OS dictation or cloud tools are actually offline and do not upload audio before use) to produce a timestamped draft.
3. Listen back at 1.25x–1.5x speed while correcting proper nouns, numbers, domain jargon, and speaker labels (`[04:12] Speaker A:`), marking unclear words honestly as `[inaudible 12:40]` instead of guessing.
4. Extract a top-of-document executive summary with key themes, verbatim quotes tagged `[MM:SS]`, and follow-up actions.
5. Check retention rules for deleting raw audio after sign-off, and before external sharing scrub not just direct names but also indirect identifiers (job titles, rare dates/locations, identifiable quotes, and document/file metadata).

## Pitfalls
- Uploading confidential medical, legal, or proprietary recordings to consumer cloud transcription tools that retain data for model training.
- Trusting raw AI speech-to-text output on numbers, negations ('not' dropped), and technical acronyms without human audio spot-checking.
- Transcribing every 'um' and 'uh' verbatim when clean-read minutes are far clearer and faster to review.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
