---
name: manage-dotfiles-across-machines
description: "use this when syncing shell, editor, Git and terminal dotfiles cleanly across Linux/macOS workstations: choosing between a symlink manager (GNU Stow, chezmoi) or a bare Git repo, separating machine-specific secrets and OS overrides from shared config, keeping an idempotent bootstrap script, and testing on a fresh environment. Not for server configuration management (Ansible/Terraform)."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "operations, dotfiles, linux, macos, shell-config, developer-environment"
  example-task: "Keep zsh, git and Neovim dotfiles synced across a Linux workstation and a macOS laptop without leaking secrets."
---

# Manage dotfiles across machines

## Steps
1. **Pick one simple mechanism**:
   - **GNU Stow** (symlink tree: `stow zsh git nvim` from `~/dotfiles` → `~`) — minimal, zero runtime dependency;
   - **chezmoi** — best when you need templating per OS/machine (work vs personal email, Linux vs macOS paths) and password-manager secret injection;
   - **Bare Git repo** (`git --git-dir=$HOME/.cfg --work-tree=$HOME`) — no symlinks, pure Git.
2. **Never commit secrets**: keep API keys, SSH private keys, `.netrc` and tokens out of the repo; source an untracked `~/.config/shell/local.sh` or inject via a password manager CLI at apply time.
3. **Follow XDG Base Directory paths** where tools support them (`~/.config/<app>`) so `$HOME` stays tidy.
4. **Split shared vs machine-local config**: e.g. `~/.gitconfig` includes `~/.gitconfig.local` via `[include] path = ~/.gitconfig.local` for per-machine name/email/signing key.
5. **Write an idempotent bootstrap script** that checks OS/package manager, installs core CLI tools, backs up existing files before linking, and can be re-run safely.
6. **Test on a clean container or VM** (`docker run --rm -it ubuntu:24.04 bash`) before relying on it for a new laptop.

## Pitfalls
- Hardcoding `/Users/alex/...` or Homebrew Intel paths (`/usr/local`) that break on Linux or Apple Silicon (`/opt/homebrew`).
- Committing large plugin directories or caches instead of letting the plugin manager install them.

## Output
Repo folder layout, chosen tool commands, secret-separation pattern and an idempotent bootstrap checklist.

## Common failure cases
- Symlink conflicts on existing ~/.bashrc: move existing files to ~/.dotfiles-backup-<date>/ automatically before linking.
- Work vs personal Git identity: use Git includeIf "gitdir:~/work/" to switch email/key automatically.

See `references/background.md` for background notes, example prompt, and sources.
