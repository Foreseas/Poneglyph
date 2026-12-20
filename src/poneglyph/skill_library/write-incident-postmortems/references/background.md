# Write incident postmortems: background

## Notes
Blameless postmortem culture, as described in Google's SRE book, assumes people acted with the best information they had. Near misses are cheap lessons.

## Result format
A postmortem document in the template, with a timeline table and an action item table (item | type | owner | due | ticket).

## Failure cases
- Facts unclear: mark as 'unknown' and add an investigation item.
- Sensitive security details: publish a redacted version.
- Customer-facing summary needed: write a separate short public version.

## Sources (checked 2026-12-17)
- Google SRE Book, Postmortem Culture: Learning from Failure (sre.google/sre-book/postmortem-culture)
- Atlassian Incident Handbook, postmortems (atlassian.com/incident-management/handbook/postmortems)
