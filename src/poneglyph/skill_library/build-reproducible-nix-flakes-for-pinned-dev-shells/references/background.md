# Build reproducible Nix flakes for pinned dev shells: background

## Notes
Keep `flake.nix` focused on pinned system/CLI tools (compilers, `jq`, `protobuf`, `postgresql` client) while letting language lockfiles (`Cargo.lock`, `go.sum`, `uv.lock`) manage language packages cleanly.

## Result format
Git-tracked `flake.nix` + `flake.lock` supporting Linux/macOS architectures, passing `nix flake check`, and opening cleanly via `nix develop` / `direnv`.

## Failure cases
- macOS build needs an unfree tool (e.g., Terraform) and fails with `has an unfree license`—import nixpkgs explicitly with `config.allowUnfree = true;` only when policy permits.
- `nix develop` rebuilds huge packages from source—ensure you pin a currently supported `nixos-<release>` (e.g., `nixos-25.11`) or `nixpkgs-unstable` branch covered by `cache.nixos.org` instead of arbitrary uncached commits.
- CI build is slow downloading Nix store from scratch—enable `cachix/install-nix-action` + `magic-nix-cache-action` or a private Cachix binary cache.

## Sources (checked 2026-12-23)
- Nix Reference Manual Flakes (`flake.nix`, `flake.lock`, `nix develop`): https://nix.dev/manual/nix/latest/command-ref/new-cli/nix3-flake
- nix.dev Declarative Shell Environments with `mkShell`: https://nix.dev/tutorials/first-steps/declarative-shell
- nix-direnv Fast Cached Flake Integration: https://github.com/nix-community/nix-direnv
