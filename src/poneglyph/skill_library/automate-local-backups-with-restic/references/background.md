# Automate local backups with restic: background

## Notes
Content-defined chunk deduplication makes daily snapshots across large unchanged folders fast and space-efficient.

## Result format
Repo target (redacted), password backup confirmation, schedule/timer unit, retention policy, last check status and dated test-restore proof.

## Failure cases
- "repository is already locked" after an interrupted run: confirm no restic process is actually running on any host, then run restic unlock.
- Backup suddenly stalls or spikes in size: check newly mounted network shares, Docker overlay paths or huge unexcluded build/cache directories.

## Sources (checked 2026-12-22)
- Restic official manual and backup/restore/check guides (restic.readthedocs.io)
- 3-2-1 backup strategy best practices (cisa.gov)
- Primary guidance reference: https://restic.readthedocs.io/en/latest/060_forget.html?highlight=prune
