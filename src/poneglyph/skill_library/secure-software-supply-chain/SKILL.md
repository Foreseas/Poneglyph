---
name: secure-software-supply-chain
description: "Protect build and dependency integrity end to end after or before a malicious-package incident: commit lockfiles and install from local hashes (npm ci, pip --require-hashes), review lockfile resolved URLs and registry signatures, prevent dependency confusion, treat install scripts as code execution, pin GitHub Actions to full commit SHAs, keep fork code and artifacts out of privileged workflows (pull_request_target, workflow_run), stop cache poisoning between low-trust and release jobs, isolate runners and deploy secrets, publish via OIDC trusted publishing, verify SLSA provenance and Sigstore identity, and state honestly what scanners, signatures and SBOMs do not detect (xz CVE-2024-3094)."
metadata:
  version: "1.0.4"
  tags: "software-supply-chain, supply-chain-security, secure-software-supply-chain, dependency-integrity, lockfile, lockfiles, hash-pinning, require-hashes, pip-hash, npm-integrity, dependency-confusion, namespace-confusion, namespace-squatting, typosquatting, install-scripts, postinstall, setup.py, SLSA, slsa-v1.0, slsa-build-l1, slsa-build-l2, slsa-build-l3, provenance, attestation, in-toto, Sigstore, cosign, keyless-signing, Fulcio, Rekor, transparency-log, npm-provenance, trusted-publishing, oidc-publish, pypi-trusted-publishers, github-actions-pinning, pin-actions-sha, mutable-tags, CVE-2025-30066, tj-actions, changed-files, pull_request_target, pwn-request, xz-utils, CVE-2024-3094, SBOM, software-bill-of-materials, package-registry, private-registry, --extra-index-url"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our CI uses pip --extra-index-url for a private index, pins GitHub Actions by @v4 tags, publishes to PyPI with a long-lived token, and a workflow uses pull_request_target with actions/checkout of the PR head to run tests against a private registry. Design hash-pinned lockfiles, sole-index or scoped resolution against dependency confusion, SHA-pinned actions, OIDC trusted publishing with provenance, pull_request vs privileged split to avoid pwn requests, and what SLSA/Sigstore verify vs what xz shows they cannot."
  resources: "references/supply-chain-integrity-tables.md, references/background.md"
  basis: "GitHub Actions secure-use and dependency-caching docs, npm package-lock.json and npm audit docs read 2026-12-12; earlier lab runs for the Python parts"
  status: "partial"
  verified-by: "compared GitHub's page on pull_request_target, the Security Lab article, npm's pages on trusted publishing and provenance, pip's secure installs page, the SLSA v1.0 levels, provenance and verification pages, both Fulcio pages, the tj-actions advisory and the xz page"
  sources-checked: "2026-12-25"
  not-checked: "certificate lifetime and Rekor timestamps, which the Fulcio pages do not state; PyPI's trusted publisher page; npm's lockfile and audit pages and GitHub's secure-use and caching pages since 2026-12-12; the dependency confusion article; the current SLSA 1.2 text; Renovate and Dependabot cooldown option names; pnpm and yarn lockfile formats; specific scanner detection rates"
---
# Secure software supply chain

Use when dependencies, build pipelines, package publishes or CI actions must produce trustworthy artifacts, or after a malicious-package incident (for example a compromised npm package). Inputs: ecosystems (npm, PyPI, containers), whether private and public registries mix, how installs are locked (lockfile, hashes, digests), how CI references third-party actions, which workflow triggers run with secrets, runner type, cache use, who can publish. Output: integrity contract, resolution policy, CI trust boundary, provenance policy, and an explicit list of what each control does not cover.

## Decision rules

- Integrity is local pins, not HTTPS: commit lockfiles, install from them (`npm ci`, `pip --require-hashes` all-or-nothing, image digests). A remote `#sha256=` fragment is not a local pin.
- A lockfile also records origin. Review lockfile diffs for `resolved` URLs: every one must be the configured registry or proxy over https; a changed host, plain http, or a new git or tarball source installs attacker code without a `package.json` change. Automate the check in CI; add `npm audit signatures` for registry signatures and provenance.
- Dependency confusion: never mix private and public indexes (`--extra-index-url` lets the higher public version win); use one controlled index or proxy, npm scopes, and claim internal names publicly.
- Install scripts are code execution: `--ignore-scripts` in CI where builds allow, wheels over sdists, ephemeral sandbox, review new maintainers. They do not cover payloads that run at import or runtime, so also limit secrets and egress for the running service.
- Release-age cooldown (Renovate `minimumReleaseAge`, Dependabot cooldown; check your tool's option name) and no auto-merge of dependency bumps without tests and review; new direct dependencies need review.
- Pin third-party Actions to full 40-character SHAs (tags move: CVE-2025-30066), with the version in a comment and Dependabot or Renovate proposing bumps.
- Privileged workflows: `pull_request_target`, `workflow_run` and `issue_comment` run default-branch code with secrets and a possibly writable token. For `pull_request_target` GitHub now adds three defaults: the event is blocked in public repositories, `actions/checkout` refuses fork heads, and the default-branch cache is read-only. Treat every opt-out (an allowing event policy, `allow-unsafe-pr-checkout: true`, a write-capable `cache-mode`) as a finding. The defaults do not cover private repositories, `git fetch`, `gh pr checkout` or downloaded artifacts, so still never check out or run fork code there, never execute a predecessor's artifact (parse it as data), never put `github.event.*` text into a shell step, set minimal `permissions:` per job. Untrusted PRs run under `pull_request` without secrets.
- Cache poisoning: low-trust runs must not write what a privileged job restores. Cache only the package download cache keyed by the lockfile hash, not `node_modules` or build output; low-trust jobs use restore-only; release jobs build without a cache or with one written only by pushes to the default branch.
- Runner isolation: GitHub-hosted or ephemeral self-hosted runners; never persistent self-hosted runners on public repositories; deploy secrets live only in a deploy job behind an environment (OIDC short-lived credentials), not in jobs that run dependency code; default token read-only.
- Publish with OIDC trusted publishing and provenance, not long-lived tokens. On npm let the workflow only stage a release (`npm stage publish`), so that a maintainer approves it with 2FA, and switch token publishing off; automatic provenance needs a public repository. Verify consumed artifacts by digest, SLSA builder identity and Sigstore identity plus issuer plus Rekor, not "a signature exists".
- Detection is a gate, not a guarantee: `npm audit` lists known vulnerabilities, malware feeds and behavioural scanners catch known and some novel packages, and a delayed, targeted or runtime-only payload can pass. Say "nothing known", never "safe"; keep the controls above that do not depend on detection.
- Signatures prove who signed, not that the maintainer is honest (xz CVE-2024-3094); an SBOM lists names, not byte integrity.

## Tests and checks that must exist

- CI fails when the lockfile and manifest disagree, a `resolved` host is not the configured registry, or `npm audit signatures` fails.
- A workflow lint (grep or a workflow linter) fails on `pull_request_target`/`workflow_run` jobs that check out PR code or execute artifacts, on `allow-unsafe-pr-checkout`, on `github.event.*` in `run:`, on unpinned third-party actions, and on a missing `permissions:` block. `--no-require-hashes` (pip 26.2 and later) in an install script fails it too.
- Release job inspection: no restore of a cache that a low-trust workflow can write; runner is ephemeral; deploy secrets absent from build jobs.
- Incident drill: a poisoned lockfile `resolved` URL in a test PR is rejected.

Done when each control above has a CI check or a documented owner, and the report states what it does not stop.

## Boundaries

Evidence, SLSA and Sigstore details, xz and SBOM limits: [background](references/background.md); [integrity tables](references/supply-chain-integrity-tables.md). Application review is review-code-for-security-flaws; token rotation is rotate-secrets-without-downtime; upload extraction is handle-untrusted-uploads-and-archives.
