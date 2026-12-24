---
name: set-up-a-client-onboarding-questionnaire-and-kickoff-pack
description: "use this when onboarding a new freelance, agency, or consulting client after contract signature so access, assets, communication channels, and approval rules are captured on day one. Not for enterprise KYC/AML financial compliance."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; reviewed against cited NIST identity & onboarding standards on 2026-12-23"
  resources: "references/background.md"
  tags: "business, client-onboarding, freelancing, consulting, operations"
  example-task: "Create a 10-question onboarding intake form and 1-page kickoff pack for a newly signed web-design client."
---
# Set up a client onboarding questionnaire and kickoff pack

## When to use / not
- A client has signed the agreement and paid the deposit, and you want a smooth transition into active project execution.
- Not for regulated banking/legal Know-Your-Customer (KYC) or anti-money-laundering identity verification.

## Steps
1. Trigger onboarding only after both the signed agreement and initial deposit/PO have cleared.
2. Send a concise intake questionnaire (max 8–12 questions) collecting: single primary point of contact, final approver, brand/technical assets, required systems and least-privilege roles (NEVER ask for passwords or credentials in a form—provision individual accounts), and key blackout dates.
3. Share a 1-page Kickoff Pack stating working hours, primary communication channel (email vs. Slack), expected response times, revision rounds, and billing milestones.
4. Provision a clean shared folder with numbered subfolders (01-Contracts, 02-Client-Assets, 03-Work-In-Progress, 04-Final-Deliverables), scope permissions per folder (e.g., restrict contract/billing folders to approvers), and confirm client access.
5. Hold a 30-minute kickoff call to walk through the milestone calendar, confirm the first deliverable date, and verify every required login actually works.
6. Send a short post-kickoff recap confirming agreed dates and listing any missing client assets with explicit due dates so delays stay visible.

## Pitfalls
- Sending a 40-question intake form that overwhelms the client and stalls the project for two weeks.
- Accepting sensitive passwords over plain email instead of role-based invites or a shared password vault.
- Starting work without naming one final decision-maker, leading to conflicting late-stage feedback.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
