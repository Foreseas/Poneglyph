---
name: check-schengen-stay-limits-and-entry-rules
description: "use this when a traveller without EU citizenship plans a visa-free or short-stay visa trip to the Schengen area, or several trips in a row, and asks how long they may stay, how to count the 90 days in any 180-day period, what passport validity is needed, and what the Entry/Exit System and the ETIAS travel authorisation mean for them; also for hosts or employers inviting such visitors. Not for long-stay visas, work permits or residence permits, and not for flight delay compensation (claim-eu-flight-delay-compensation)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "European Commission Schengen area, short-stay calculator and its user manual, EES and ETIAS pages, visa Q&A; Your Europe travel documents for non-EU nationals; official Travel Europe EES and ETIAS pages. Sources opened 2026-12-30; see references/background.md."
  evaluation: "blind paired evaluation 2026-12-17: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples were not executed beyond recalculating the dates; the retained warning that overstaying can lead to penalties was not checked against national rules; the recommendation to enter and leave on the same passport for dual nationals is retained as a precaution; EES and ETIAS status can change after 2026-12-30"
  resources: "references/background.md"
  tags: "travel-rules, schengen, 90-180-rule, short-stay, entry-exit-system, ees, etias, passport-validity, einreise-schengen"
  example-task: "A Canadian spent 10-30 March and 1 May-15 June in France and Spain and wants to come back to Italy from 20 August for six weeks. Is that allowed?"
---
# Check Schengen stay limits and entry rules

## When to use / not

- Use for short stays (tourism, visits, business meetings) of non-EU/EEA/Swiss nationals.
- Not for long-stay (national) visas, work or study permits, residence permits, or flight delay compensation (claim-eu-flight-delay-compensation).
- Never rely on this summary without confirming current rules on the official EU site before travel.

## Area

29 Schengen countries: 25 EU countries and 4 non-EU countries (Iceland, Liechtenstein, Norway, Switzerland). Bulgaria and Romania joined on 1 January 2025. Cyprus and Ireland are EU members but not part of the Schengen area; time there does not count toward the Schengen 90 days, and they apply their own visa rules.

## The 90/180 rule

- Maximum **90 days within any 180-day period**, for the whole area together (not per country).
- For each day of the planned stay, consider the 180-day period ending on and including that day and count all days spent in the area. **The entry date is the first day of stay and the exit date is the last day of stay.**
- Leaving does not reset the count; earlier days drop out only when they leave the moving window.
- Use the [European Commission short-stay calculator](https://home-affairs.ec.europa.eu/policies/schengen/border-crossing/short-stay-calculator_en). Do not enter periods spent under an EU residence permit or long-stay (D-type) visa. The calculator is only a helping tool; border authorities make the decision.
- Example method: list all stays with dates, then check the whole planned trip with the calculator or day by day.
- Visa holders: also respect the visa's validity, the duration of stay and the number of entries printed on the visa sticker. If the visa authorises fewer than 90 days, the Commission says not to use its calculator.
- Certain older bilateral visa-waiver agreements may allow visa-free nationals of some countries to stay longer in a single Schengen state, if that state applies the agreement. Confirm with that state before relying on it.
- A visa or travel authorisation does not guarantee entry. The EES records entries and exits and enables automatic detection of overstayers. Do not overstay: overstaying can lead to penalties under national rules.

## Documents

- Passport **issued within the previous 10 years** on the day of entry and **valid for at least 3 months after the intended departure**. Children and minors need their own passport.
- Border officials may ask for supporting documents, such as an invitation letter, proof of lodging, return ticket, or proof of sufficient means for the stay and return.

## Entry/Exit System (EES)

A progressive start began on 12 October 2025; fully operational since **10 April 2026**. It records name, travel document data, facial image, fingerprints, and date and place of entry and exit, and replaces passport stamping. Nationals of EU countries, Iceland, Liechtenstein, Norway and Switzerland are not registered, nor are holders of residence permits or long-stay visas issued by a country operating the EES; other exemptions exist.

## ETIAS

Online travel authorisation for visa-exempt travellers to 30 European countries. The fee is EUR 20 (some travellers are exempt); it is valid for three years or until the passport expires, whichever comes first. As of 30 December 2026 the official site states ETIAS is **not yet in operation**; the EU will announce the start date several months ahead. Use only the official [ETIAS website](https://travel-europe.europa.eu/etias_en) or app; intermediaries may charge additional fees and some unofficial sites misuse personal data.

## Output

Table of past and planned stays, days counted in the critical 180-day window, latest allowed exit date, document check, and links to the official calculator and EES/ETIAS pages.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
