---
name: manage-academic-bibliographies-and-citation-managers
description: "use this when organizing sources, PDFs and automated citations for a thesis, journal paper or research report using Zotero, JabRef/BibTeX or EndNote: importing clean metadata via DOI/ISBN, fixing broken author/title/case fields before citing, choosing consistent citation styles (APA 7, Chicago, IEEE, Vancouver), managing clean BibTeX keys and preventing Word/LaTeX citation-field corruption. Not for literature screening strategy alone."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "research, citations, bibliography, zotero, academia, writing"
  example-task: "Set up a clean Zotero + Better BibTeX workflow for a 90-reference Master's thesis written in Word or LaTeX using APA 7th edition."
---
# Manage academic bibliographies and citation managers

## When to use / not
- Use for building a clean, error-free reference library and automated bibliography workflow for academic or technical writing.
- Not for conducting systematic literature search/screening protocols or reading-note synthesis alone.

## Steps
1. **Capture references via identifier (DOI / ISBN / PMID / arXiv ID) first**: avoid scraping messy web pages when a DOI exists — identifier import yields far cleaner journal, volume, issue and page metadata.
2. **Clean metadata IMMEDIATELY on import (never wait until submission night)**: verify author order (`Last, First`), institutional authors stored in single-field mode (`World Health Organization`, not `Organization, W. H.`), correct item type (journal article vs preprint vs conference paper), sentence-case titles (CSL/APA handles capitalization automatically; preserve proper nouns/acronyms in `{braces}` for BibTeX) and valid DOI/URL.
3. **Use ONE flat library + Collections/Tags instead of duplicate entries**: merge duplicates via your manager's Duplicate Items view immediately so you never cite two different records of the same paper (`Smith 2024a` / `Smith 2024b` bug).
4. **Standardize citation keys (LaTeX/Markdown/Pandoc)**: install Zotero Better BibTeX, verify the exact key-formula syntax for your installed Better BibTeX version (syntax changed across major releases), and pin stable readable keys with auto-export to a single `.bib` file.
5. **Protect live citation fields in Word/Google Docs**: NEVER edit an auto-generated reference list directly (the next refresh wipes manual edits — fix the underlying library record instead!), and keep your manager's supported document format (saving `.docx` through incompatible editors or wrong format modes can flatten citation field codes—check your specific citation plugin's LibreOffice/Word/Google Docs compatibility guide).
6. **Attach and rename PDFs consistently**: link or sync PDFs using a clean pattern (`Author_Year_ShortTitle.pdf`) and verify cloud storage/backup before the final submission month.
7. **Run a final bibliography proofread pass**: switch to the exact required CSL/journal style, verify every in-text citation appears in the reference list (and vice versa), check missing page numbers/DOIs and check preprints to see if a peer-reviewed journal version has since been published.

## Pitfalls
- Manually typing fixes into the generated Word bibliography the night before submission, only for a final refresh to revert every edit.
- Citing a 2022 arXiv preprint without checking whether it was published in a peer-reviewed venue in 2024.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
