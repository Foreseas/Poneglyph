---
name: reduce-subscription-churn
description: "use this when a subscription business wants to understand and lower cancellations: measuring churn rate correctly, separating voluntary from involuntary churn, cancellation surveys, failed-payment recovery, save offers and win-back. Not for consumers who want to cancel their own contracts."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "marketing, churn, retention, subscription, saas, customer-success"
  example-task: "Our monthly churn went from 4 % to 6 %; build an analysis and action plan."
---
# Reduce subscription churn

## When to use / not
- Use on the seller side of a subscription.
- Not for cancelling as a consumer (see cancel-consumer-contracts).

## Steps
1. **Measure correctly**: customer churn = customers lost from the **opening cohort** during the period ÷ active customers at the start of the period (exclude mid-period signups from the denominator, and define clearly how pauses and reactivations are classified). Track revenue churn separately (net revenue retention includes expansion).
2. **Split by type**: separate voluntary churn (customer chose to cancel) from involuntary churn (failed payments/expired cards) — involuntary churn is typically a substantial share and the cheapest to fix.
3. **Segment**: by plan, acquisition channel, signup cohort, usage level. Look for the segment that moved.
4. **Find the reason**: short cancellation survey (one question, fixed options + free text), plus usage data before cancel.
5. **Fix involuntary churn**: smart payment retries, card updater services, pre-expiry reminders, in-app banner on failed payment.
6. **Fix voluntary churn by reason**: not used → onboarding and activation; too expensive → downgrade or pause option; missing feature → roadmap note and follow-up; switched to competitor → interview.
7. **Cancellation flow**: offer pause/downgrade once, then let people cancel easily.
8. **Win-back**: contact former customers when the missing feature ships.

## Pitfalls
- Dark patterns in the cancel flow are illegal in several jurisdictions (e.g. Germany's online cancel button, US FTC rules) and backfire.
- Averages hide cohorts: always compare by signup month.
- Do not count paused accounts as retained revenue.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
