# Background: duration estimates

## Notes
- PERT three-point estimate: mean (O + 4M + P)/6, sigma (P - O)/6, from the 1959 PERT method (Malcolm et al., Operations Research) and as described in the PMI PMBOK Guide.
- Kahneman and Tversky: planning fallacy; Flyvbjerg: reference class forecasting (adopted in UK and Danish infrastructure guidance) uses the distribution of outcomes of similar past projects.
- Goldratt, Critical Chain (1997): remove safety from individual tasks, aggregate it into project and feeding buffers; buffer consumption as a progress signal.
- Brooks, The Mythical Man-Month (1975): adding manpower to a late software project makes it later; the effect generalises to work needing onboarding and coordination.
- Merge bias: when parallel paths join, the expected finish is later than the expected finish of each path (Monte Carlo schedule analysis).

## Result format
Table plus a short summary: P50 date, P85 date, top three risks, the buffer and its use rule.

## Failure cases
- No historical data: use expert three-point estimates, and record actuals this time to build a reference class.
- Very novel work: widen P, plan an early exploration step and re-estimate after it.
- Fixed deadline that the estimate cannot meet: show scope options (cut, phase, add resources early) instead of shrinking estimates.

## Sources (checked 2026-12-17)
- PMI, A Guide to the Project Management Body of Knowledge (PERT, critical path method).
- Flyvbjerg (2006), From Nobel Prize to project management: getting risks right, Project Management Journal.
- Goldratt (1997), Critical Chain.
- Brooks (1975), The Mythical Man-Month.
