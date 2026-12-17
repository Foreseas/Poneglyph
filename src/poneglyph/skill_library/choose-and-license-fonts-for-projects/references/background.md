# Background: fonts and licences

## Notes
- SIL Open Font License 1.1 and the OFL-FAQ (scripts.sil.org / openfontlicense.org): fonts may be used, studied, modified and redistributed freely, embedded in documents and bundled with software, including commercially; the fonts themselves may not be sold on their own; Reserved Font Names may not be used by modified versions.
- OpenType specification, OS/2 table, fsType field (Microsoft Typography): bit values 0 installable, 2 restricted licence embedding, 4 preview and print, 8 editable, bit 8 no subsetting, bit 9 bitmap embedding only.
- Google Fonts FAQ: fonts are open source (OFL, Apache, UFL) and may be used commercially, including in print, logos, apps and self-hosted.
- LG München I, judgment of 20 January 2022, 3 O 17493/20: dynamic embedding of Google Fonts transmitted the visitor's IP address to Google without a legal basis; EUR 100 damages.
- Microsoft font redistribution FAQ: fonts supplied with Windows or Office may be embedded in documents per their embedding permissions, but redistribution of the font files is not allowed.
- Adobe Fonts licensing page: personal and commercial use while subscribed; fonts cannot be shared or sent to others (e.g. printers) as files; web projects use Adobe's hosting.
- Readability ranges: 45-75 characters per line (Bringhurst, The Elements of Typographic Style).

## Result format
Table: use case | licence needed | allowed with current licence (yes/no/check EULA) | action. Then the type recommendation.

## Failure cases
- EULA not available (font from an old project): treat as unlicensed for new uses; find the foundry and buy or replace with an open font.
- Client wants the source files: deliver outlined artwork or tell them which licence to buy; do not hand over font files.
- Restricted embedding font in a document template: choose another font or export with text converted to outlines (loses searchability and accessibility).

## Sources (checked 2026-12-17)
- SIL Open Font License 1.1 and OFL-FAQ.
- Microsoft Typography, OpenType OS/2 table specification (fsType).
- Google Fonts FAQ; Adobe Fonts licensing help.
- LG München I, 3 O 17493/20.
