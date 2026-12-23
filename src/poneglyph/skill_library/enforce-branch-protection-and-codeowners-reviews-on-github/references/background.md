# Enforce branch protection and CODEOWNERS reviews on GitHub: background

## Notes
On GitHub Free for private repositories, CODEOWNERS and Rulesets may require Team/Enterprise plans (public repos get full rulesets and CODEOWNERS free).

## Result format
Validated `.github/CODEOWNERS` (team-based, last-match-wins verified), active GitHub Ruleset on `main` (PR + CODEOWNERS + stale-dismiss + CI checks + no force-push), verified on a test PR.

## Failure cases
- CODEOWNERS file silently does not request reviews—check that the assigned GitHub Team has Write access to the repository and no syntax error appears in the GitHub UI banner on `.github/CODEOWNERS`.
- Required status check stays stuck 'Expected'—distinguish a workflow never triggered due to `paths:` filtering (stays 'Expected' forever) from a job skipped by an `if:` condition (which GitHub reports as 'Skipped'/passing for branch protection); align your aggregator job accordingly.
- Release automation bot needs to push version tags or changelog commits—grant the dedicated GitHub App (NOT a shared human PAT) a scoped bypass rule limited strictly to its bot identity.

## Sources
- GitHub Docs — About Rulesets (Branch and Tag Protection): https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets
- GitHub Docs — About Code Owners (`.github/CODEOWNERS`): https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners
- GitHub Docs — Control Jobs with Conditions (Skipped Jobs & Required Checks): https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-jobs-with-conditions
