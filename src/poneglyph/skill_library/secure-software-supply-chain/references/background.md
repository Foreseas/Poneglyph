# Background, evidence and failure modes

Use when **dependencies, build pipelines, package publishes, or CI actions**
must produce trustworthy artifacts and refuse substituted or tampered inputs.
Inputs are the package ecosystems (npm, PyPI, containers, language
toolchains), whether private and public registries mix, how installs are
locked (lockfile, hashes, image digests), how CI references third-party
actions and workflows, how releases are signed and attested, and who can
publish. Produce: an **integrity contract** (lock + hash/digest verify), a
**resolution policy** that blocks dependency confusion and typosquat
installs, a **CI trust boundary** (SHA-pinned actions, no pwn-request
execution under secrets), a **provenance/signing verify policy** (SLSA
level expectations, Sigstore identity+issuer+Rekor), and an explicit list
of **what signatures and SBOMs do not cover** (malicious maintainer,
incomplete SBOM, install-time script execution).

**Cross-skill ownership.** Walking application entry points for XSS, SQLi,
authz bugs, and noting "missing lockfiles" as a review checklist item is
`review-code-for-security-flaws` / `security-hunt-reasoning` — those skills
do not own registry resolution, provenance verification, or CI action
pinning. Rotating registry tokens and signing keys with overlap is
`rotate-secrets-without-downtime`. Deserialization of untrusted payloads is
`prevent-insecure-deserialization`. Handling uploaded archives is
`handle-untrusted-uploads-and-archives`. Prompt-injection provenance for
LLM agents is `contain-prompt-injection-in-agents` (different meaning of
"provenance"). **This skill owns build and dependency supply-chain
integrity:** lock/hash pinning, confusion and typosquat controls,
install-script risk, SLSA provenance levels, Sigstore/cosign and
in-toto-style attestations, OIDC trusted publishing, Actions SHA pinning,
`pull_request_target` pwn requests, and the limits of signatures and SBOMs.

## Knowledge that changes decisions

- **Integrity is local hashes and digests, not "HTTPS to the registry."**
  Transport TLS stops on-path rewrite of the connection; it does not bind
  the bytes you intended last week to the bytes installed today. pip's
  hash-checking mode embeds `--hash=sha256:…` per requirement and, with
  `--require-hashes`, is **all-or-nothing**: every direct and transitive
  requirement must be pinned with `==` (or URL/path) and carry a local
  hash, or the install fails. Since pip 26.2 the flag `--no-require-hashes`
  switches this rule off (pip then checks only the hashes that are given), so
  search install scripts for it. A remote
  `#sha256=` fragment from the index
  is **not** a local pin and does not satisfy `--require-hashes` (pip
  secure installs). npm lockfiles store per-package `integrity`
  (SRI). Without local pins, a registry compromise, CDN glitch, or
  substituted artifact of the same version string installs silently (lab
  hash-pin). Prefer `--only-binary :all:` when you need to avoid
  executing sdist build code during install.

- **Dependency confusion is multi-index resolution, not "we have a
  private registry."** Birsan (2021) showed that when a private package
  name is also claimed on a public index, resolvers that merge indexes
  and pick the **highest version** will prefer an attacker's
  `9000.0.0`. pip's `--extra-index-url` keeps PyPI (or the primary index)
  in play and compares versions across sources — the classic footgun.
  `--index-url` pointing at a **single** controlled proxy/allowlist, or
  ecosystem **scopes** (`@org/pkg` on npm mapped only to the private
  registry), remove the race. Claiming placeholder packages or org
  scopes on the public registry for every internal name is defense in
  depth; an unscoped private name is **not** protected merely because
  some other `@org` scope exists (lab confusion + scope).

- **Typosquatting is a different substitution class.** Attackers publish
  lookalike names (`requets` vs `requests`) so a human or generated
  manifest typo installs malware. Distance heuristics and allowlists
  catch many cases; they do not replace lock+hash for names you already
  chose. Combine: only install names present in a reviewed lockfile, and
  fail CI on new direct dependencies without review.

- **Install scripts are remote code execution at install time.** npm
  `preinstall`/`postinstall`, Python `setup.py`/build backends, and
  similar hooks run with the installing user's privileges. Hash pins
  ensure you got the artifact you named; they do not make a malicious
  maintainer's `postinstall` safe. Mitigations: ignore scripts in CI
  where feasible (`npm ci --ignore-scripts`), prefer wheels/binaries over
  sdists, run installs in ephemeral sandboxes, and treat new maintainers
  on critical packages as trust changes (lab install scripts).

- **SLSA Build levels measure provenance trustworthiness, not "we
  scanned CVE lists."** SLSA v1.0 Build track: **L1** provenance exists
  (easy to forge); **L2** provenance is **signed by a hosted build
  platform** and consumers verify the signature (stops post-build
  tampering by outsiders who lack the builder key); **L3** the platform
  is **hardened** so tenants cannot influence each other or reach the
  signing material (stops many during-build forgeries). The v1.0 pages
  quoted here are marked retired; version 1.2 is current. Verification
  must check that the provenance **subject digest matches the artifact**,
  the `builder.id` is in your trust roots, the source repository is the
  expected one, and unexpected `externalParameters` are rejected (SLSA
  verifying artifacts; lab levels). in-toto layouts generalize multi-step attestation; SLSA
  provenance is the common Build-track predicate.

- **Sigstore keyless signing binds an OIDC identity to an ephemeral key,
  witnessed by Rekor.** Cosign/Fulcio flow: client proves an OIDC token
  (e.g. GitHub Actions), Fulcio issues a **short-lived** certificate
  binding that identity to an ephemeral public key, client signs, client
  uploads to **Rekor**; the Signed Entry Timestamp proves the signature
  occurred while the certificate was valid even after the cert expires.
  Verify **artifact digest + certificate identity + OIDC issuer + Rekor
  inclusion**, not merely "a signature exists" (Sigstore Fulcio docs; lab
  verify). Long-lived release keys remain a theft target; keyless CI
  identities shrink standing credentials.

- **Trusted publishing replaces long-lived upload tokens with OIDC.**
  npm and PyPI can bind a package to an exact GitHub repo + workflow
  file (+ optional environment). The registry exchanges a short-lived
  OIDC token for publish rights and can attach **provenance
  attestations**. A stolen classic token publishes from anywhere; an
  OIDC mismatch on repo or workflow file fails (lab OIDC). Prefer
  trusted publishing for public packages; rotate remaining tokens with
  `rotate-secrets-without-downtime`. npm details as of October 2026: only
  cloud-hosted runners; a new publisher must publish once within 2 days or it
  expires; publishers created since 3 September 2026 may only run `npm stage
  publish` until you also allow `npm publish`, and a maintainer releases a
  staged version with 2FA; provenance is added only for public packages from
  public repositories.

- **Pin CI actions to full 40-character commit SHAs; tags are mutable.**
  In CVE-2025-30066, tags on `tj-actions/changed-files` (used by tens of
  thousands of repos) were **retargeted** to a malicious commit that
  dumped runner secrets into logs. A workflow `uses: …@v45` followed the
  retarget; a workflow pinned to the previously reviewed SHA did not
  (lab tag vs SHA). Comment the human version next to the SHA; use
  Dependabot/Renovate to propose SHA bumps as reviewed PRs. Immutable
  GitHub releases help packaged distributions but do not replace SHA
  pins in workflow YAML.

- **`pull_request_target` plus executing fork code is a pwn request.**
  `pull_request_target` runs the workflow from the **base** default
  branch with **secrets** and a write-capable `GITHUB_TOKEN`. That is
  safe only while untrusted PR code is never executed. Checking out
  `github.event.pull_request.head.sha` (or the fork repository) and then
  running `npm install`, `make test`, or any build of that tree grants
  attackers your secrets — the "pwn request" pattern (GitHub docs;
  Security Lab). Prefer `pull_request` for untrusted CI; split privileged
  work to `workflow_run` that treats prior artifacts as **data**, never
  as code to execute. Labeling/triage under `pull_request_target` without
  executing the PR tree is the legitimate use (lab pwn). GitHub's defaults
  now help: an event policy blocks `pull_request_target` in public
  repositories, and `actions/checkout` refuses fork heads unless
  `allow-unsafe-pr-checkout: true` is set. They do not cover private
  repositories, `git fetch`, `gh pr checkout` or downloaded artifacts.

- **Lockfiles pin bytes and also record where they came from.** An npm
  `package-lock.json` entry has `resolved` (a tarball URL for registry
  packages, a git URL with commit SHA for git dependencies, a link target)
  and `integrity` (npm package-lock-json docs). `npm ci` installs what the
  lockfile says, so a pull request that edits one `resolved` to an
  attacker-controlled host, a git URL or a plain-http URL, together with
  a matching `integrity`, installs attacker code without touching
  `package.json`. Review lockfile diffs for `resolved` hosts: every URL must
  point at the registry or proxy you configured, over https, with no new git
  or tarball sources; automate it (a CI step that parses the lockfile and
  fails on any other host, or a lockfile linter) and run `npm audit
  signatures`, which verifies registry signatures and provenance
  attestations of downloaded packages (npm audit docs).

- **Privileged workflow triggers share the default-branch cache and
  secrets.** `pull_request_target` and `workflow_run` run with base-branch
  code, a possibly write-capable token and secrets; GitHub's secure-use guide
  notes these workflows "share the same cache of the main branch with other
  privileged workflow triggers". For `pull_request_target` that access is
  read-only by now: such a run can restore entries but not write them, unless
  the workflow declares a write-capable `cache-mode`. Rules: never check out
  or run fork code in
  them; never run an artifact from a `workflow_run` predecessor, parse it as
  data; never interpolate `github.event.*` strings (PR title, branch name)
  into a shell step; give the job `permissions:` with the minimum scopes.

- **Cache poisoning crosses trust levels through the cache key.** A run can
  restore caches of its own branch and of the default branch; a run on the
  default branch scope (including `pull_request_target`) can be fed by
  whichever workflow last wrote that key (GitHub dependency-caching docs,
  "Restrictions for accessing a cache"). If code from a low-trust run can
  write a cache that a release or deploy job later restores, it can plant
  files (`node_modules`, a toolchain) that execute in the privileged job.
  Controls: cache only the package-manager download cache keyed by the
  lockfile hash (the install still verifies integrity), never
  `node_modules` or build output for release jobs; use restore-only
  (`actions/cache/restore`) in low-trust workflows so they cannot write the
  default-branch scope; build release artifacts in a job with no cache or
  a cache written only by a push to the default branch; do not feed
  `restore-keys` prefixes broad enough to hit a foreign key.

- **Runner isolation decides how long a compromise lasts.** GitHub-hosted
  runners are ephemeral clean VMs; self-hosted runners "can be persistently
  compromised by untrusted code" and should "almost never" be used for
  public repositories (GitHub secure-use guide). Use ephemeral (one job per
  runner) runners, keep deploy credentials out of build jobs (separate
  deploy job with an environment and required reviewers, OIDC short-lived
  cloud credentials), set the default `GITHUB_TOKEN` to read-only, and
  restrict outbound network from the build where you can.

- **Scanners are a gate with known blind spots, not a guarantee.**
  `npm audit` reports known vulnerabilities from advisories, not a package
  published malicious an hour ago. Malware feeds and behavioural scanners
  catch known and some novel malicious packages, but a payload that is
  delayed, targeted at your CI, or only runs at import time can pass, and a
  clean scan says "nothing known", not "safe". Pair a scanner with controls
  that do not rely on detection: a release-age cooldown, no install scripts,
  review of new dependencies, least privilege and egress limits for the
  running service.

- **A valid signature proves who signed, not that the signer is honest —
  and an SBOM lists names, not byte integrity.** xz-utils CVE-2024-3094:
  a co-maintainer shipped signed release tarballs whose malicious
  `build-to-host.m4` was **absent from the public git tree**. OpenPGP
  verify succeeded; the content was still backdoored (Tukaani advisory;
  lab xz-class). The payload itself sat in git as test files, harmless
  without that trigger. Pair signatures with **reproducible builds**,
  VCS-vs-tarball bit comparison, and SLSA provenance from a builder you
  trust. SBOMs (CycloneDX/SPDX) inventory components for vulnerability
  correlation; without accompanying digests and verify steps they do
  **not** detect a substituted tarball of the same version (lab SBOM).

## Method

1. **Inventory resolution paths** — every ecosystem's indexes, proxies,
   scopes, and whether CI uses `--extra-index-url` or mixed registries.
2. **Lock and hash** — commit lockfiles; generate local hashes; enforce
   `--require-hashes` / lockfile integrity in CI and production installs;
   pin container base images by digest.
3. **Close confusion gaps** — sole controlled index or scoped private
   packages; claim public placeholders for internal names; ban unscoped
   private names that exist only on the private index.
4. **Treat installs as code execution** — ignore scripts where possible;
   sandbox; review new maintainers and postinstall-bearing packages.
5. **Harden CI references** — SHA-pin third-party Actions; forbid mutable
   tags on critical paths; separate `pull_request` (untrusted) from
   privileged jobs; never execute PR head under `pull_request_target`.
6. **Publish with OIDC** — configure trusted publishers; enable
   provenance attestations; retire long-lived upload tokens.
7. **Verify provenance on consume** — set expected SLSA Build level,
   `builder.id`, source repo, and Sigstore identity+issuer; reject
   subject digest mismatches.
8. **State non-goals** — signatures ≠ honest maintainer; SBOM ≠ integrity;
   add reproducible-build or source-vs-tarball checks for high-risk
   critical path packages.

## Failure modes

"Lab" names the author's own local tests; the test files are not part of this
library.

- **Manifest without lockfile / unhashed install** — version floats or
  same-version substitution installs attacker bytes (lab hash-pin).
- **`--extra-index-url` for private packages** — higher public version
  wins; dependency confusion (lab).
- **Unscoped internal names unclaimed on public indexes** — squat window
  for Birsan-class attacks.
- **Trusting tag-pinned Actions** — tag retarget runs malware in every
  consumer CI (CVE-2025-30066; lab).
- **`pull_request_target` + checkout PR head + build/test** — fork PR
  steals secrets (pwn request; lab).
- **Verifying "a signature exists" without identity/issuer/builder
  policy** — attacker-signed or wrong-identity artifacts pass.
- **Assuming SLSA L1 provenance stops tampering** — L1 is documentation;
  forgery is trivial without L2+ verify.
- **Long-lived PyPI/npm tokens in CI secrets** — token theft publishes
  malware as you; OIDC binding would have blocked foreign workflows.
- **Believing OpenPGP/cosign verify stops xz-class maintainers** —
  signature is valid; tarball diverges from git (lab xz).
- **SBOM-only compliance** — inventory without digest verify misses
  substituted artifacts (lab SBOM).
- **Running install scripts on unreviewed packages as root in CI** —
  postinstall becomes the payload.
- **Pinning Actions by short SHA or branch name** — not immutable;
  branches move like tags.

## Application rules

- Prefer **secure-software-supply-chain** when the bug is *substituted
  dependencies, mutable CI action refs, confused private/public
  resolution, missing provenance verify, pwn-request CI, or over-trust
  of signatures/SBOMs*.
- Prefer **review-code-for-security-flaws** when the bug is *application
  entry-point vulnerabilities* and supply chain is only one checklist
  line among many.
- Prefer **rotate-secrets-without-downtime** when the bug is *rolling
  registry or signing credentials with overlap*, not what those
  credentials attest.
- Prefer **handle-untrusted-uploads-and-archives** when the bug is
  *user-uploaded zip/tar extraction*, not package-registry installs.
- Prefer **prevent-insecure-deserialization** when the bug is *decoding
  untrusted objects in-process*, not fetching packages.

## References

Resolution modes, SLSA level matrix, Sigstore verify tuple, Actions pin
vs tag, pwn-request shapes, xz/SBOM limits, and ownership map:
`references/supply-chain-integrity-tables.md`.

## Sources

- SLSA v1.0 — Security levels (Build L1/L2/L3) —
  https://slsa.dev/spec/v1.0/levels
- SLSA v1.0 — Verifying artifacts —
  https://slsa.dev/spec/v1.0/verifying-artifacts
- SLSA v1.0 — Provenance predicate —
  https://slsa.dev/spec/v1.0/provenance
- pip — Secure installs (`--require-hashes`, all-or-nothing, local vs remote hashes) —
  https://pip.pypa.io/en/stable/topics/secure-installs/
- Alex Birsan — Dependency Confusion (2021) —
  https://medium.com/@alex.birsan/dependency-confusion-4a5d60fec610
- Sigstore — Fulcio certificate issuing overview (OIDC, ephemeral cert, CT) —
  https://docs.sigstore.dev/certificate_authority/certificate-issuing-overview/
- Sigstore — OIDC usage in Fulcio —
  https://docs.sigstore.dev/certificate_authority/oidc-in-fulcio/
- npm Docs — Generating provenance statements —
  https://docs.npmjs.com/generating-provenance-statements/
- npm Docs — Trusted publishers —
  https://docs.npmjs.com/trusted-publishers/
- GitHub Advisory — CVE-2025-30066 / GHSA-mrrh-fwg8-r2c3 (tj-actions/changed-files) —
  https://github.com/advisories/GHSA-mrrh-fwg8-r2c3
- GitHub Docs — Securely using pull_request_target —
  https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target
- GitHub Security Lab — Keeping GitHub Actions secure (pwn requests / patterns) —
  https://securitylab.github.com/resources/github-actions-new-patterns-and-mitigations/
- Tukaani — XZ Utils backdoor (CVE-2024-3094) —
  https://www.tukaani.org/xz-backdoor/
- CVE Record — CVE-2025-30066 —
  https://www.cve.org/CVERecord?id=CVE-2025-30066
