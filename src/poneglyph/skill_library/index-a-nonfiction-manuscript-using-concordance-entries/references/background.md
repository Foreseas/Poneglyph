# Index a nonfiction manuscript using concordance entries: background

## Notes
As an editorial rule of thumb, a back-of-book index often runs ~3–5% of total book pages and prioritizes how readers look up problems rather than echoing chapter titles. In LibreOffice Writer, a concordance file (`.sdi`) uses semicolon-delimited lines such as `Search term;Alternative entry;1st key;2nd key;Match case;Word only` (e.g., `TLS handshake;TLS;Security;;0;1`) as a first pass before manual editing.

## Result format
Alphabetized 2-level index in locked-proof pagination with verified `See` / `See also` cross-references and long locator strings broken into subentries (editorial guideline: typically split beyond ~5–7 locators).

## Failure cases
- Last-minute edit shifts pagination by 2 pages in Chapter 6—re-run page-number markers via InDesign/Word/LaTeX `makeindex` tags rather than manually shifting printed numbers.
- Same concept appears under two terms ('car' and 'automobile')—pick the reader's most common term as main entry and point the other with `See`.
- eBook reflowable EPUB edition—link index entries to anchor IDs or section headings instead of fixed print page numbers.

## Sources (checked 2026-12-23)
- American Society for Indexing (ASI) Best Practices for Indexing: https://www.asindexing.org/best-indexing-practices/
- Chicago Manual of Style Online — Indexes Q&A (17th ed., Ch. 16 / 18th ed., Ch. 15): https://www.chicagomanualofstyle.org/qanda/data/faq/topics/Indexes.html
- LibreOffice Writer Creating Alphabetical Indexes and Concordance Files: https://help.libreoffice.org/latest/en-US/text/swriter/guide/indices_index.html
