---
name: build-reproducible-nix-flakes-for-pinned-dev-shells
description: "use this when defining a `flake.nix` + `flake.lock` development shell (`nix develop`) so every contributor and CI runner gets identical pinned compiler, CLI, and linter versions across Linux and macOS. Not for full NixOS server configuration."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, nix, flakes, reproducibility, environments"
  example-task: "Create a `flake.nix` pinning Node 22, Go 1.23, and `golangci-lint` across x86_64-linux and aarch64-darwin with `direnv`."
---
# Build reproducible Nix flakes for pinned dev shells

## When to use / not
- Team members hit 'works on my machine' bugs from mismatched local toolchains and want deterministic, lockfile-pinned dev environments.
- Contributors cannot install Nix (e.g., locked-down corporate Windows laptops without WSL2—use Dev Containers instead).

## Steps
1. Enable flakes once in `~/.config/nix/nix.conf` (`experimental-features = nix-command flakes`), initialize `flake.nix` at the repo root, and declare a currently supported stable NixOS release branch such as `inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-25.11";` (rather than an EOL branch or unpinned channel).
2. Generate `devShells.<system>.default` across all team platforms (`x86_64-linux`, `aarch64-linux`, `aarch64-darwin`, `x86_64-darwin`) using a small helper loop or `flake-utils` / `flake-parts` and `pkgs.mkShell { packages = [ ... ]; }`.
3. Stage `flake.nix` in git BEFORE running `nix develop` (flakes only see git-tracked files in a git repository!), which generates `flake.lock` pinning exact commit hashes and SHA256 NAR hashes.
4. Commit BOTH `flake.nix` and `flake.lock` to git; update dependencies intentionally via `nix flake update` (or single input `nix flake update nixpkgs`) in reviewed PRs, and test cleanly with `nix develop --ignore-environment` or `nix flake check`.
5. Optionally pair with `.envrc` containing `use flake` (via `direnv` + `nix-direnv`): always review `.envrc` and `flake.nix` before running `direnv allow`, and verify the activated shell and tool versions on each target platform.

## Pitfalls
- Forgetting `git add flake.nix` before running `nix develop`, which throws `error: path '.../flake.nix' does not exist` because Nix flakes ignore untracked files in git repos.
- Hardcoding `system = "x86_64-linux"` so Apple Silicon (`aarch64-darwin`) teammates immediately fail to open the shell.
- Forgetting to commit `flake.lock` (or putting it in `.gitignore`), destroying the entire point of bit-for-bit reproducibility.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
