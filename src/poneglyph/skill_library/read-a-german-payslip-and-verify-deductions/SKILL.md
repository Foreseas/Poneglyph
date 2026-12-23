---
name: read-a-german-payslip-and-verify-deductions
description: "use this when checking a monthly German employee payslip (Lohn-/Gehaltsabrechnung) to verify tax class (Steuerklasse), social security rates, net pay, and year-to-date totals against your employment contract. Not for US W-2/FICA pay stubs or self-employed invoices."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "finance, germany, payslip, payroll, taxes, social-security"
  example-task: "Your first payslip at a new job in Germany shows Steuerklasse VI and much lower net pay than expected; identify the error and have HR correct it."
---
# Read a German payslip (Entgeltabrechnung) and verify deductions

## When to use / not
- Use on your first payslip at a new job, after a salary change, marriage, or at the start of a new calendar year in Germany.
- Not for freelance invoices, Minijob employer-only flat levies without employee breakdown, or non-German payroll systems.

## Steps
1. Check the **header master data (Stammdaten)** first: verify **Steuer-ID**, **Steuerklasse (I–VI)** (note: Class VI is **correct** for a second/secondary employment under § 38b EStG, but an error if this is your sole/main job), **Konfession** (`-` if not a church member), **Kinderfreibeträge**, and **Krankenkasse** name/Zusatzbeitrag.
2. Verify **Gesamt-Brutto** (gross pay) against your employment contract: base salary, overtime, shift allowances, and any **geldwerter Vorteil** (taxable non-cash benefits like company car or job bike—these raise taxable gross and are deducted back out below net).
3. Audit **Steuerliche Abzüge**: **Lohnsteuer** (income tax), **Solidaritätszuschlag** (only above the exemption threshold), and **Kirchensteuer** (8 % in Bavaria/BW, 9 % elsewhere, only if a church member).
4. Audit **Sozialversicherungsabzüge** using the **current year's official statutory rates and Beitragsbemessungsgrenzen** for **KV** (health + half of your fund's Zusatzbeitrag), **RV** (pension), **AV** (unemployment), and **PV** (long-term care—check **Saxony's higher employee share** and the child-related discount/childless surcharge rules for employees aged 23+).
5. Check **Netto-Verdienst** vs. **Auszahlungsbetrag**: separate **pre-tax deferred salary** (*Entgeltumwandlung* for bAV, deducted from gross before tax/SV) from **post-net deductions** (e.g., VL savings, private transit-ticket co-pay, or offsetting *geldwerter Vorteil* lines) and verify your **IBAN**.
6. Archive every monthly payslip and especially the **December payslip / annual Lohnsteuerbescheinigung** permanently (useful for tax returns, rentals, and pension proof).

## Pitfalls
- Ignoring a wrong **Steuerklasse VI** (happens if HR missed ELStAM retrieval or a previous employer did not deregister you)—report to payroll immediately for retroactive correction.
- Paying the childless PV surcharge even though you have children because payroll never received birth certificates.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
