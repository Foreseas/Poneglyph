---
name: write-github-issue-and-pr-templates
description: "use this when creating or improving .github/ISSUE_TEMPLATE forms and PULL_REQUEST_TEMPLATE.md in a repository: using structured YAML issue forms for bug reports and feature requests, keeping PR templates concise so developers actually fill them out, adding config.yml links (security/discussions), and avoiding bloated checklists. Not for writing a specific bug report or PR."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "collaboration, github, issue-templates, pr-templates, open-source, repo-setup"
  example-task: "Add structured YAML bug/feature issue forms and a concise pull request template under .github/."
---

# Write GitHub issue and PR templates

## Steps
1. **Use GitHub YAML Issue Forms** (`.github/ISSUE_TEMPLATE/bug_report.yml`, `feature_request.yml`) instead of plain Markdown when you need required fields and dropdowns.
2. **Bug report & feature request forms (keep to 5–6 fields each)**:
   - Set top-level YAML keys (`name`, `description`, `labels: ["bug", "triage"]`) outside `body:` (labels belong at top level, not inside form fields).
   - **Bug report (`bug_report.yml`)**: one-sentence summary (actual vs expected), minimal reproduction steps, version/environment, relevant logs (with a reminder to **redact tokens, passwords and PII**).
   - **Feature request (`feature_request.yml`)**: problem/use case, proposed behaviour, alternatives considered and impact.
3. **Add `.github/ISSUE_TEMPLATE/config.yml`**: set `blank_issues_enabled: false` (or `true` if low-friction is preferred) and add `contact_links` for **Security vulnerabilities** (pointing to `SECURITY.md` / private advisory) and **Q&A / Discussions** so support questions do not clog issues.
4. **Keep `.github/PULL_REQUEST_TEMPLATE.md` short (≤ 20 lines)**:
   - **What & Why** (2–3 sentences + `Closes #...`);
   - **How tested** (commands run, edge cases, screenshot for UI);
   - **Risk / Rollback / Breaking changes** (if any);
   - Tiny 3-item checklist (tests updated, docs updated if needed, no unrelated diffs).
5. **Respect contributors' time**: every mandatory checkbox you add increases the chance people tick it blindly or abandon the PR.

## Pitfalls
- Copying a 50-line enterprise PR template onto a 3-person repo so everyone deletes it.
- Missing a private security reporting link in `config.yml`, causing users to post vulnerabilities as public issues.

## Output
Ready-to-drop `.github/ISSUE_TEMPLATE/bug_report.yml`, `.github/ISSUE_TEMPLATE/feature_request.yml`, `config.yml`, and `.github/PULL_REQUEST_TEMPLATE.md`.

## Common failure cases
- YAML syntax error silently hides the template on GitHub: validate against GitHub's issue-form schema before merging.

See `references/background.md` for background notes, example prompt, and sources.
