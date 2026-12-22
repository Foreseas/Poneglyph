# Use git worktrees for parallel branches: background

## Notes
Worktrees share one .git object store, so they are cheaper and faster than a second clone.

## Result format
Worktree list with path, branch and purpose; removal confirmed.

## Failure cases
- "branch is already checked out": use another branch name or --detach.
- Submodules missing in new worktree: run git submodule update --init there.

## Sources (checked 2026-12-21)
- git-worktree documentation (git-scm.com/docs/git-worktree)
- Pro Git book, Git Tools (git-scm.com/book)
