# Maintain negative eval fixtures: background

## Notes
In growing search and routing catalogs, negative eval sets naturally experience 'coverage drift'; disciplined 1:1 replacement preserves statistical rigor while forcing real false positives to be fixed properly.

## Result format
Failure triage table (query, matched item, Bucket A newly-covered vs Bucket B false-positive, replacement query or general ranking fix) + full before/after eval matrix.

## Failure cases
- A general ranking fix improves negative precision by 6 % but drops positive recall by 3 %: narrow the rule (e.g. apply higher score floor only when query length >= N tokens or weak partial-token match) and re-evaluate.
- Holdout negative set has too many newly covered items at once: review whether the catalog scope expanded intentionally, replace covered items 1:1 from an independent out-of-scope pool and note the new baseline version.

## Sources (checked 2026-12-20)
- Information Retrieval Evaluation Principles (Manning, Raghavan & Schütze, Introduction to Information Retrieval, nlp.stanford.edu/IR-book)
- Google Machine Learning Testing & Evaluation Guidelines (developers.google.com/machine-learning/testing-debugging)
