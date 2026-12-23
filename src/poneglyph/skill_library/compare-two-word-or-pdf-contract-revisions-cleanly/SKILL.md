---
name: compare-two-word-or-pdf-contract-revisions-cleanly
description: "use this when a counterparty sends back a revised contract, proposal, or policy document without Track Changes enabled and you need to detect every silent wording, number, or footnote edit before signing. Not legal advice."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "office, contracts, word, pdf, redlining, proofreading"
  example-task: "Compare your original vendor MSA .docx against the counterparty's returned .docx where Track Changes was turned off, and produce a clean redline summary."
---
# Compare two Word or PDF contract revisions cleanly

## When to use / not
- Use before signing or approving any returned contract, lease, SOW, or policy draft — especially when the other side did not use Track Changes.
- Not a substitute for qualified legal counsel on complex liability, IP, or regulatory clauses.

## Steps
1. **Keep both files immutable** with clear names (`v1-ours.docx`, `v2-theirs.docx`) and work only on a generated comparison document.
2. **Run native structural comparison for Word/Writer:** in Microsoft Word use *Review -> Compare -> Compare two versions of a document* (check Headers/Footers, Footnotes, Tables, and Fields); in LibreOffice Writer use *Edit -> Track Changes -> Compare Document*.
3. **For PDFs, pair visual comparison with text/OCR diff:** run `diff-pdf --output-diff=diff.pdf old.pdf new.pdf` (or Acrobat Compare Files) alongside a text/OCR diff (`pdftotext` + `diff -u`)—text extraction alone cannot compare layout—and manually verify material fields (prices, dates, signatures, tables, and footnotes).
4. **Inspect high-risk fields explicitly:** manually cross-check dollar/euro amounts, payment terms, auto-renewal windows, notice periods, liability caps, jurisdiction, and defined terms.
5. **Export a clean summary of material diffs** (clause number, original text, revised text, impact) and escalate any substantive legal or liability changes to a qualified attorney before signing.

## Pitfalls
- Trusting a counterparty's email summary ('only fixed two typos') without running an automated diff.
- Comparing scanned image PDFs with text-only diff tools without running OCR first — silent edits inside raster pages will be missed.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
