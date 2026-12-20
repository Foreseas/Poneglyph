# Gate recurring agent runs: background

## Notes
Most recurring checks find nothing most of the time; a deterministic pre-check usually removes the majority of model calls. Back-off protects rate limits shared with other jobs.

## Result format
Gate script outline, state format, status-file format, back-off rule, and watchdog rule (max age per schedule).

## Failure cases
- Source has no stable IDs: hash a normalised version of the content.
- Gate crashes: treat as error, not as no-change.
- Clock skew: compare times in UTC.

## Sources (checked 2026-12-17)
- Google SRE Workbook, monitoring and alerting chapters (sre.google/workbook)
- AWS Builders' Library, timeouts, retries and backoff with jitter (aws.amazon.com/builders-library)
- General operational and practitioner experience
