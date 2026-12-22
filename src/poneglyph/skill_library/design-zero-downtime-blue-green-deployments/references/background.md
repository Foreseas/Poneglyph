# Design zero-downtime blue-green deployments: background

## Notes
Blue-green deployment only gives you instant rollback if shared state (DB, Redis, queues) stays compatible with the previous version during the rollback window.

## Result format
Blue-green release runbook: compatibility checklist, pre-cutover smoke checks, traffic-switch & rollback commands, metric watch thresholds and singleton-job guard.

## Failure cases
- Rollback fails because Green wrote a new cache/session format Blue cannot deserialize: version cache keys (`v2:user:123`) and make session/event decoders tolerate unknown fields.
- Background workers or cron jobs double-fire across Blue and Green: gate schedulers behind a single active-environment flag or distributed leader lock.

## Sources (checked 2026-12-20)
- Martin Fowler, Blue-Green Deployment (martinfowler.com/bliki/BlueGreenDeployment.html)
- AWS Whitepaper, Blue/Green Deployments on AWS (docs.aws.amazon.com)
