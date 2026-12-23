# Transcribe voice memos into timestamped interview minutes: background

## Notes
Adding `[MM:SS]` timestamps at every speaker turn or topic shift lets readers jump straight back to the exact second of raw audio whenever a nuance is disputed.

## Result format
Markdown/DOCX minutes file containing: Metadata (Date, Participants, Consent), 5-bullet Summary, Action Items, and Speaker-Labeled `[MM:SS]` Transcript.

## Failure cases
- Two speakers talk over each other—mark `[crosstalk 18:05]` and transcribe each discernible clause on its own line.
- Strong background café noise degrades ASR accuracy—apply a quick 80 Hz high-pass filter and mild vocal EQ boost before re-running local transcription.
- Recording was cut off mid-session—immediately jot down missing points from memory labeled `[reconstructed from notes, not recorded]`.

## Sources (checked 2026-12-23)
- OpenAI Whisper Speech Recognition Documentation (Local CLI): https://github.com/openai/whisper
- Oral History Association Best Practices for Recording and Transcribing: https://oralhistory.org/best-practices/
- UK Data Service — Anonymisation for Text Data: https://ukdataservice.ac.uk/learning-hub/data-producer-support/preparing-data-for-sharing-and-reuse/anonymising-data-and-protecting-participants/anonymisationfortextdata/
