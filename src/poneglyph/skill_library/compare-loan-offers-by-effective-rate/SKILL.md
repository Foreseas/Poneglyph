---
name: compare-loan-offers-by-effective-rate
description: "use this when someone compares consumer credit or financing offers (personal loan, car financing, 0 % store financing, buy now pay later, overdraft versus instalment loan, mortgage offers) and wants to know which one really costs less: nominal versus effective annual rate, which costs the effective rate must include, optional insurance and fees, monthly payment and total cost calculations, early repayment and its fees, and the withdrawal right. General money basics, not regulated financial advice; not for household budgets (plan-a-household-budget)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-17: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "finance, loan, effective-interest-rate, apr, kreditangebot, effektiver-jahreszins, annuity, consumer-credit, ratenkredit"
  example-task: "Bank A offers 10,000 euros over 48 months at 5.9 % nominal with a 1.5 % processing fee, Bank B 6.4 % effective with optional payment protection insurance of 690 euros. Which is cheaper and what will I pay in total?"
---

# Compare loan offers by effective rate

## When to use / not

Use for comparing credit offers to private persons (EU consumer credit rules; numbers in examples are euros). Not for investment choice, not for budgeting.

## Key terms

- **Nominal rate (Sollzins)**: interest on the balance only.
- **Effective annual rate (effektiver Jahreszins, APR)**: total cost as a yearly percentage, required in ads and offers; includes interest, processing fees, broker fees, mandatory account fees, mandatory insurance. It **excludes** optional insurance and costs of breaching the contract. In Germany: PAngV § 16; EU: Consumer Credit Directive, annex formula.
- Compare offers only on the effective rate **and** the total amount payable for the same amount and term. A lower nominal rate with fees can be more expensive.
- Monthly compounding: effective ~ (1 + nominal/12)^12 - 1 when no fees (5.9 % nominal -> about 6.06 % effective).

## Monthly payment (annuity)

Payment = P * r / (1 - (1 + r)^-n), r = monthly rate, n = months. 10,000 at 5.9 % nominal over 48 months: r = 0.004917 -> about 234.39 per month, total interest about 1,251. A 1.5 % fee financed or paid upfront adds 150 and raises the effective rate to roughly 6.8 %.

## Watch for

| Item | What to check |
| --- | --- |
| Payment protection insurance (Restschuldversicherung) | If truly optional, it is not in the effective rate but adds total cost; it is often expensive; compare with term life insurance. If the loan is only granted with it, it must be included. |
| "0 % financing" | Effective 0 % only if no fees; check credit card or follow-up credit conditions after the promo period. |
| Buy now pay later | Late fees and reminder fees; fall under consumer credit rules increasingly (EU Directive 2023/2225 applies from 20 Nov 2026). |
| Overdraft (Dispo) | Often far above instalment loans; replace long-term overdraft with an instalment loan. |
| Variable vs fixed | Variable rates can rise; compare worst cases. |
| Advertised "from" rates | Representative example: at least two thirds of contracts get that rate or better; your rate depends on credit score. |

## Rights

- Withdrawal: 14 days after contract and full information (BGB § 495, § 355 for Germany); also covers linked purchase contracts.
- Early repayment of a consumer loan is always allowed; compensation for a fixed rate is capped at 1 % of the repaid amount (0.5 % if less than one year left) and never more than the interest saved (BGB § 502). Mortgages have different rules.

## Output

Table per offer: amount, term, nominal, effective, fees, monthly payment, total payable, optional extras; recommendation with reason.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
