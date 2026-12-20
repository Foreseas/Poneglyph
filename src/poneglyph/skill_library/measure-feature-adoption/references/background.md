# Measure feature adoption: background

## Notes
Analytics events need a schema and an owner, or they decay. In the EU, analytics that stores or reads information on the user's device generally needs consent unless strictly necessary (ePrivacy rules); server-side aggregate counts reduce privacy impact.

## Result format
Metric definitions with formulas, a tracking-plan table, a funnel and cohort view description, and an interpretation with caveats.

## Failure cases
- Events missing for past periods: start measuring now; avoid back-filling guesses.
- Bots or internal users inflating numbers: filter them.
- Small numbers: report counts, not only rates.

## Sources (checked 2026-12-17)
- Amplitude / Mixpanel documentation on tracking plans and event naming (amplitude.com/docs, docs.mixpanel.com)
- EDPB guidelines on consent and ePrivacy (edpb.europa.eu)
