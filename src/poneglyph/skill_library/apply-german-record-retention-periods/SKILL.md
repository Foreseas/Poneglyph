---
name: apply-german-record-retention-periods
description: "use this when a business, freelancer or association in Germany asks how long invoices, receipts, bank statements, contracts, emails or ledgers must be kept, when old business records may be destroyed, or how to archive scans and e-invoices: the current 10/8/6-year periods under the tax code and commercial code, when a period starts, why the end can be pushed back, and what digital archiving must preserve. Not for retention or deletion of personal data under GDPR, and not for filing a tax return."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-17: 1 probe, with-skill 19/20 vs 19/20 without"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "admin, aufbewahrungsfristen, record-retention, buchungsbelege, gobd, e-rechnung, archivierung, belege-aufbewahren, bookkeeping"
  example-task: "A small online shop wants to shred all paper receipts, invoices and bank statements from before 2017 and asks which boxes it may throw away at the start of 2027."
---

# Apply German record retention periods

## When to use / not

Use for tax and commercial record keeping in Germany (sole traders, freelancers, companies, associations with business operations). Not for GDPR deletion duties of personal data, not for other countries. General information, not tax advice; borderline cases go to a tax adviser.

## Current periods (AO § 147 (3), HGB § 257 (4), as amended for documents whose period was still running on 1 Jan 2025)

| Records | Years |
| --- | --- |
| Books, ledgers, inventories, annual financial statements, management reports, opening balance sheet, plus the work instructions and organisational documents needed to understand them | 10 |
| Booking vouchers (Buchungsbelege): incoming and outgoing invoices, receipts, bank statements, payroll vouchers, customs documents | 8 (was 10 until 2024; banks, insurers and investment firms keep 10) |
| Business letters received and sent (copies), including emails that act as business letters, other tax-relevant documents (e.g. price lists, offers that led to a deal) | 6 |
| Delivery notes that are not booking vouchers | until the invoice is received or sent |

Many people and older guides still say "10 years for all invoices"; check the date of any source you rely on.

## How to compute the last year

1. The period starts at the **end of the calendar year** in which the document arose (invoice date, last entry in the ledger, statement drawn up), not on the document date.
2. Example: invoice dated 15 Mar 2018 -> period starts 31 Dec 2018 -> 8 years -> may be destroyed from 1 Jan 2027.
3. A ledger closed for 2016 with statements drawn up in 2017 counts from the end of 2017 (10 years -> keep through 2027).
4. **The period does not end** while the documents matter for a tax whose assessment period is still open: ongoing tax audit, appeal or court case, provisional or not-yet-final assessment, late returns, criminal tax investigations. Check open items before destroying.
5. Non-tax laws (for example product liability, warranty disputes, social insurance) may justify keeping longer; they never shorten the tax period.

## Digital archives (GoBD)

- Keep records in the form received: an e-invoice (XRechnung or the XML part of ZUGFeRD) is kept as the structured file; a PDF printout alone is not enough.
- Paper may be replaced by scans only with a documented, controlled scanning process (procedure documentation); originals with special evidentiary value (e.g. notarial deeds) stay on paper.
- Archived files must be unchangeable or changes logged, findable, readable for the whole period, and machine-evaluable for the tax office (data access in audits).
- Changing software: keep the old data readable or migrate it with evidence, including the audit trail.

## Output

A table: record type | rule (10/8/6) | start year end | earliest destruction date | blockers checked (audit, appeal, open assessment).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
