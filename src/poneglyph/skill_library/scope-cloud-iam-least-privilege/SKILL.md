---
name: scope-cloud-iam-least-privilege
description: "Use this when writing or reviewing AWS IAM policies (similar ideas apply to GCP and Azure) for apps, CI or people. Covers action and resource scoping, condition keys, the evaluation order with explicit deny, permission boundaries and SCPs, wildcard traps like iam:PassRole, and using access analyzer data to trim policies."
metadata:
  version: "1.0.1"
  tags: "iam, least-privilege, aws-iam, iam-policy, passrole, scp, access-analyzer"
  example-task: "Our Lambda has AdministratorAccess. Write a least-privilege policy: it reads one S3 prefix, writes one DynamoDB table, and sends to one SQS queue."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Scope cloud iam least privilege

## Decision table

| Situation | Do |
| --- | --- |
| App role | list exact actions on exact ARNs; prefixes via arn:aws:s3:::bucket/prefix/* |
| Role needs to pass roles to services | iam:PassRole on specific role ARNs with iam:PassedToService condition |
| Unknown needed actions | run with CloudTrail, then IAM Access Analyzer policy generation, then trim; add data-event actions (e.g. S3 objects) and iam:PassRole by hand, generation omits them |
| Org-wide guardrails | SCPs deny risky actions (leaving org, disabling CloudTrail); SCPs never grant |

## Commands and code

```json
{"Version":"2012-10-17","Statement":[
 {"Effect":"Allow","Action":["s3:GetObject"],"Resource":"arn:aws:s3:::reports/in/*"},
 {"Effect":"Allow","Action":["s3:ListBucket"],"Resource":"arn:aws:s3:::reports","Condition":{"StringLike":{"s3:prefix":["in/*"]}}},
 {"Effect":"Allow","Action":["dynamodb:PutItem","dynamodb:UpdateItem"],"Resource":"arn:aws:dynamodb:eu-central-1:111122223333:table/Orders"},
 {"Effect":"Allow","Action":"sqs:SendMessage","Resource":"arn:aws:sqs:eu-central-1:111122223333:jobs"}]}
```

## Pitfalls

- s3:ListBucket applies to the bucket ARN, GetObject to object ARNs; mixing them up silently denies.
- iam:PassRole with Resource * lets the holder escalate to any role; scope it.
- KMS-encrypted resources also need kms:Decrypt/GenerateDataKey on the key, plus the key policy must allow the role.
- An explicit Deny anywhere (SCP, boundary, resource policy) wins over every Allow.
- NotAction with Allow grants everything else including future services; avoid.
