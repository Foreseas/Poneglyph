# Supply-chain integrity decision tables and counterexamples

Companion to `secure-software-supply-chain`. Numbers and rules follow the SLSA
Build levels, pip hash-checking mode, Birsan dependency confusion,
Sigstore Fulcio/Rekor keyless verify, npm/PyPI trusted publishing, GitHub
Actions SHA pinning (CVE-2025-30066), `pull_request_target` pwn requests,
and xz-utils CVE-2024-3094. "Lab n" maps to the author's own checks (40/40);
the test file is not part of this library.

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Lockfiles, local hash pins, multi-index confusion, scopes, typosquat gates, install-script risk, SLSA Build verify, Sigstore identity+Rekor, OIDC trusted publishing, Actions SHA pins, pwn-request CI, signature/SBOM limits | **this skill** |
| App entry-point review checklist (may mention missing lockfiles) | `review-code-for-security-flaws` |
| Hunt prioritization / threat modeling breadth | `security-hunt-reasoning` |
| Overlapping rotation of registry or signing credentials | `rotate-secrets-without-downtime` |
| User upload zip/tar extraction | `handle-untrusted-uploads-and-archives` |
| In-process deserialization gadgets | `prevent-insecure-deserialization` |
| LLM tool/content provenance labels | `contain-prompt-injection-in-agents` |

## Integrity controls

| Control | Stops | Does not stop |
| --- | --- | --- |
| TLS to registry | On-path network rewrite | Compromised registry, same-version substitute, confused index |
| Lockfile versions only | Accidental major bumps | Same-version content swap without integrity field |
| Local `--hash` / lock `integrity` + require-hashes | Tampered bytes for pinned name/version (lab hash-pin) | Malicious but correctly hashed maintainer payload; unlisted deps if hashes not required |
| Image digest pin | Tag float on registries | Build that produced that digest if builder is hostile |

pip: hashes are all-or-nothing under `--require-hashes`; index URL
fragments do not count as local pins (pip secure installs).

## Dependency resolution modes

| Mode | Behaviour | Confusion risk |
| --- | --- | --- |
| `--extra-index-url` + public | Merge indexes; highest version wins | **High** — public `9000.0.0` beats private `1.0.0` (lab) |
| Sole `--index-url` / proxy allowlist | Only configured index | Low if proxy cannot pull arbitrary public names unchecked; high if it mixes both sides and takes the higher version |
| npm scope `@org/*` → private registry | Scoped names never hit public | Low for scoped names; **unscoped** still exposed (lab) |
| Public placeholder / claimed scope | Attacker cannot register the name | Complements resolver policy; empty package should error if pulled |

## SLSA Build track (same levels in v1.0 and v1.2)

| Level | Requirement focus | Typical residual risk |
| --- | --- | --- |
| L0 | None | Anything |
| L1 | Provenance exists | Trivial forge; documentation only |
| L2 | Hosted builder signs provenance; consumer verifies | During-build tenant/insider without L3 hardening |
| L3 | Hardened isolation; signing key unreachable to build steps | Compromise of the build platform itself |

Verify: signature/trust root → subject digest matches artifact →
`predicateType` → `builder.id` level → expected `externalParameters`
(SLSA verifying artifacts; lab levels).

## Sigstore keyless verify tuple

| Check | Fail means |
| --- | --- |
| Artifact digest matches signed subject | Wrong or substituted artifact |
| Signature cryptographically valid | Corrupt or forged bundle |
| Certificate SAN / identity == expected workflow or email | Wrong principal signed |
| OIDC issuer == expected (e.g. `token.actions.githubusercontent.com`) | Wrong identity provider |
| Rekor inclusion plus a signed time (v1: signed entry timestamp; v2: timestamp authority) | No witness that cert was live at sign time (lab, v1) |

The certificates are short-lived; the signed time is what makes later verify
possible (Sigstore, Timestamps).

## GitHub Actions reference pinning

| Reference | Mutable? | CVE-2025-30066 outcome |
| --- | --- | --- |
| `@v45` / `@v45.0.7` tag | Yes — tags retargetable | Followed malicious commit (lab) |
| Full 40-char commit SHA of reviewed good version | No, but actions that it calls by tag still move | Still ran clean content (lab) |
| Workflow lockfile `actions.lock` (`gh actions-lock`) | No, also for indirect actions; not for reusable workflows | Runs the recorded commit (GitHub documentation, not tested) |
| Branch name | Yes | Same class as tags |

Prefer the lockfile. Otherwise pin SHA and keep tag in a comment. Bump via
reviewed automation.

## pull_request_target shapes

| Shape | Secrets? | Executes PR code? | Verdict |
| --- | --- | --- | --- |
| `pull_request` on fork, build/test | No (default) | Yes | Normal untrusted CI |
| `pull_request_target`, label/comment only, checkout base | Yes | No | Intended use |
| `pull_request_target`, checkout `head.sha`, `npm test` / `make` | Yes | Yes | **Pwn request** (lab) |
| `workflow_run` executing uploaded fork artifacts as code | Yes | Yes | Pwn-equivalent |

GitHub's defaults for `pull_request_target` and what switches them off:

| Default | Opt-out to look for | Not covered |
| --- | --- | --- |
| Event blocked in public repositories by an event policy | a policy that allows the event | private and internal repositories |
| `actions/checkout` refuses fork pull request heads | `allow-unsafe-pr-checkout: true` | `git fetch`, `gh pr checkout`, other repositories, artifacts |
| Default-branch cache is read-only, also for `workflow_run` and `issue_comment` | `cache-mode: write` or `write-only` | trusted triggers such as `push` that run untrusted code |

## Signature and SBOM limits

| Evidence | Proves | Counterexample |
| --- | --- | --- |
| OpenPGP/cosign signature by expected key/identity | Who signed these bytes | xz CVE-2024-3094: trusted co-maintainer signed backdoored tarball ≠ git (lab) |
| SBOM component list | Names/versions claimed in inventory | Same version, different bytes — no digest bind (lab) |
| SBOM + digests + verify policy | Inventory **and** integrity when enforced | Still not honesty of upstream authors |
| Reproducible build / VCS-vs-tarball compare | Release matches reviewed source tree | Malicious code **in** git still passes — needs review |

## Trusted publishing (OIDC)

| Token path | Binding | Theft impact |
| --- | --- | --- |
| Long-lived PyPI/npm token in secrets | Whoever holds the string | Publish as the package from anywhere (lab legacy) |
| OIDC trusted publisher (repo + workflow [+ env]) | Exact CI identity | Foreign repo/workflow rejected (lab) |

Prefer OIDC; generate provenance attestations on publish where the
ecosystem supports them.

## Method checklist (non-imperative summary)

| Stage | Decision artifact |
| --- | --- |
| Resolve | Sole index or scopes; no confused private names |
| Install | Lock + local hashes; scripts considered RCE |
| CI | SHA-pinned actions; no pwn-request execution |
| Publish | OIDC trusted publisher + provenance |
| Consume | SLSA level + Sigstore identity policy |
| Critical path | Reproducible / source-vs-tarball beyond signatures |

## Node and GitHub Actions hardening checks

| Control | Check | Fails when |
|---|---|---|
| Lockfile sources | parse `package-lock.json`; every `resolved` host is the configured registry or proxy (or `registry.npmjs.org`, which npm maps to it), https, no new git or tarball URL | a PR changes a `resolved` host or adds a git source |
| Install mode | `npm ci` (never `npm install`) with `--ignore-scripts` where builds allow, or npm 12 with a reviewed `allowScripts` list and `strict-allow-scripts=true`; `npm audit signatures` | lockfile and manifest disagree, a script is not approved, signature or provenance check fails |
| Release age | npm `min-release-age`, pip `--uploaded-prior-to`, Dependabot `cooldown`, Renovate `minimumReleaseAge` | a version younger than the limit is installed without a recorded exception |
| Privileged triggers | grep workflows for `pull_request_target` and `workflow_run` | checkout of PR head, execution of downloaded artifacts, `${{ github.event.* }}` inside `run:` |
| Token scope | top-level `permissions: contents: read`, widen per job | default read-write token |
| Cache | release job has no cache or a push-only cache; low-trust jobs use `cache-mode: read` or `actions/cache/restore` | `node_modules` cached across untrusted runs, release restores a PR-written key |
| Runners | GitHub-hosted or ephemeral self-hosted | persistent self-hosted runner on a public repository |
| Secrets | deploy credentials only in a deploy job behind an environment, OIDC where possible | secrets exposed to jobs that run dependency code |
| Detection | scanner or audit as a gate plus cooldown and review | scanner treated as the only control |
