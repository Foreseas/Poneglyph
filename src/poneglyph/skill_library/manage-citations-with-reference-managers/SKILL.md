---
name: manage-citations-with-reference-managers
description: "use this when a student or researcher wants to collect sources and cite them automatically with a reference manager such as Zotero: capturing items from browser and DOI, cleaning metadata, organising collections, inserting citations in Word, LibreOffice or Google Docs, choosing a citation style and exporting BibTeX. Not for literature search strategy."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "research, reference-manager, zotero, citations, bibliography, bibtex"
  example-task: "Set up Zotero for a master's thesis in Word with APA style and shared group library."
---
# Manage citations with reference managers

## Steps
1. **Install** the desktop app and the browser connector; create an account if you want sync or groups.
2. **Capture**: save from journal pages with the connector, add by DOI/ISBN/arXiv ID ("magic wand"), drag in PDFs to retrieve metadata.
3. **Clean metadata**: check authors, title case, year, journal, pages, DOI; wrong metadata = wrong citations.
4. **Organise**: collections per project or chapter, tags for themes; notes and PDF annotations stay with the item.
5. **Cite while writing**: word-processor plugin inserts citations and builds the bibliography; refresh after edits.
6. **Style**: pick a CSL style (APA 7, Chicago, IEEE, Harvard variants, journal-specific); change style any time for the whole document.
7. **LaTeX**: export BibTeX/BibLaTeX; an add-on such as Better BibTeX keeps stable citation keys and auto-export.
8. **Back up and share**: sync is not a backup and exports do not preserve word-processor citation links — close Zotero completely and back up the full Zotero data directory (`zotero.sqlite` + `storage/`) plus any linked attachment folders to a versioned backup; use group libraries for team sharing.

## Pitfalls
- Converting citations to plain text before the final version — they stop updating.
- Duplicates from multiple imports; merge them.
- Copying references from search results without checking (see format-apa-7-references for APA details).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
