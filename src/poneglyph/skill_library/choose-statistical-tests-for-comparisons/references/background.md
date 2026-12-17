# Background: choosing statistical tests

## Notes
- Delacre, Lakens and Leys (2017, International Review of Social Psychology) argue Welch's t-test should be the default: it controls type I error when variances differ and loses little when they are equal. Zimmerman (2004) shows that choosing the test after a variance pre-test distorts error rates.
- The American Statistical Association statement on p-values (Wasserstein and Lazar, 2016): p-values do not measure the probability that the hypothesis is true or the size of an effect; conclusions should not be based only on whether p passes a threshold.
- Mann-Whitney U tests stochastic dominance P(X > Y) != 0.5; interpretation as a median test requires identical shapes (Hart 2001, BMJ; Divine et al. 2018, The American Statistician).
- Chi-square approximation: Cochran's rule (no expected count below 1 and no more than 20 % below 5); Fisher's exact test as the safe alternative for small tables.
- Holm (1979) step-down correction is uniformly more powerful than Bonferroni with the same family-wise error control.

## Result format
Test choice, justification by outcome type and design, assumption checks (plots, outliers), the reporting sentence, and limitations.

## Failure cases
- Very small samples (n < 10 per group): report descriptive statistics and CIs, consider exact or permutation tests, avoid strong claims.
- Clustered data (pupils in classes, patients in clinics): ordinary tests understate uncertainty; use mixed models or cluster-level analysis.
- Likert scales summed over many items can be treated as roughly continuous; single items are ordinal.

## Sources (checked 2026-12-17)
- Wasserstein and Lazar (2016), The ASA Statement on p-Values, The American Statistician.
- Delacre, Lakens and Leys (2017), Why psychologists should by default use Welch's t-test.
- Divine et al. (2018), The Wilcoxon-Mann-Whitney procedure fails as a test of medians.
- Holm (1979), A simple sequentially rejective multiple test procedure.
