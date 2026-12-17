# Background: online experiment analysis

## Notes
- Kohavi, Tang and Xu, Trustworthy Online Controlled Experiments (Cambridge University Press, 2020): sample ratio mismatch as a key trust check, overall evaluation criterion, guardrail metrics, novelty effects, the rule of thumb n = 16 sigma^2 / delta^2 per variant for 80 % power and alpha 0.05.
- Optional stopping inflates type I error: with daily peeking over a month the false positive rate can exceed 20-30 % (Johari et al., KDD 2017 and Operations Research 2022, proposing always-valid p-values).
- Fabijan et al., "Diagnosing Sample Ratio Mismatch in Online Controlled Experiments" (KDD 2019): causes (redirects, bots, tracking loss, assignment bugs) and the chi-square check.
- Worked example from the skill: 9,800 users with 4.0 % vs 10,450 with 4.3 % gives a difference of 0.3 points; the standard error is about 0.28 points, so z is about 1.1 and p about 0.28: not significant, and far below the planned sample. Also check the split (9,800 vs 10,450 on a 50/50 plan is an SRM with p well below 0.001).

## Result format
Decision, metric table with confidence intervals, trust checks (SRM, duration, peeking), and what to do next.

## Failure cases
- No pre-registered plan: treat the result as exploratory and rerun with a plan.
- Tiny traffic: the required sample is unreachable; test bigger changes or use qualitative research.
- Metric defined per session while randomised per user: analyse per user or use the delta method for ratio metrics.

## Sources (checked 2026-12-17)
- Kohavi, Tang, Xu (2020), Trustworthy Online Controlled Experiments.
- Fabijan et al. (2019), KDD paper on sample ratio mismatch.
- Johari, Koomen, Pekelis, Walsh: always-valid inference for online experiments.
