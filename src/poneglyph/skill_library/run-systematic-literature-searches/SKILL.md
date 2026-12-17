---
name: run-systematic-literature-searches
description: "use this when a student, researcher, analyst or journalist must find and screen the published evidence on a question in a way others can repeat (systematic or scoping review, structured literature search, evidence summary for a thesis or report): framing the question, building Boolean search strings with synonyms and subject headings, choosing databases and grey literature, documenting the search, deduplication, two-stage screening, the PRISMA 2020 flow diagram and checklist, and checking for retracted papers. Not for formatting citations (format-apa-7-references) and not for a quick web answer."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-17: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "research, literature-search, systematic-review, scoping-review, prisma, boolean-search, literaturrecherche, evidence-synthesis, mesh"
  example-task: "For a master's thesis on whether standing desks reduce back pain in office workers, plan a literature search that the examiners will accept as systematic."
---

# Run systematic literature searches

## When to use / not

Use when a search must be transparent and repeatable. Not for citation formatting (format-apa-7-references), not for quick fact checks.

## Steps

1. **Frame the question** with a structure: PICO (population, intervention, comparison, outcome) for effects, PEO or SPIDER for qualitative questions, PCC for scoping reviews. Write inclusion and exclusion criteria (study types, years, languages, setting) **before** searching.
2. **Protocol**: for a full systematic review register it (PROSPERO for health topics, OSF Registries otherwise). For a thesis, at least a dated written protocol.
3. **Search string per concept**: OR inside a concept (synonyms, spelling variants, truncation such as ergonom*), AND between concepts. Combine free text with the database's controlled vocabulary (MeSH in PubMed/MEDLINE, Emtree in Embase, thesaurus terms in PsycINFO, ERIC). Use phrase quotes and field tags (title/abstract). Avoid NOT unless tested; it silently removes relevant records.
4. **Sources**: at least two to three bibliographic databases suited to the field (e.g. PubMed/MEDLINE, Embase, CINAHL, PsycINFO, Web of Science or Scopus, ERIC, IEEE Xplore), plus trial registries, theses and grey literature, and citation chasing (backward and forward) from included studies. Google Scholar alone is not reproducible (result caps, ranking changes).
5. **Document**: the exact string per database, platform, date run, filters and hit counts. Report following PRISMA-S.
6. **Deduplicate** in a reference manager or screening tool (Zotero, EndNote, Rayyan, Covidence) and record the number removed.
7. **Screen in two stages**: title/abstract, then full text, ideally by two people independently with disagreements resolved; record reasons for full-text exclusion.
8. **Check retractions and corrections** of included papers (Retraction Watch database, publisher notices, Crossref metadata).
9. Assess risk of bias with a tool fitting the design (e.g. RoB 2 for randomised trials, ROBINS-I for non-randomised studies).

## PRISMA 2020 flow diagram counts

Identification: records from databases and registers, from other methods; duplicates and other removals. Screening: records screened, excluded; reports sought, not retrieved; reports assessed for eligibility, excluded with reasons. Included: studies and reports in the review. The 2020 checklist has 27 items (with sub-items) and an abstract checklist.

## Output

Question and criteria, one search string per database, source list, documentation table (database | platform | date | string | hits), screening plan, PRISMA diagram skeleton.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
