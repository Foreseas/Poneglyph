# Background: Manage dotfiles across machines

## Example prompt
Organise ~/.zshrc, ~/.gitconfig and ~/.config/nvim in a Git repo so a new laptop is ready in 10 minutes.

## Notes
Keeping dotfiles modular (one folder per tool) lets you adopt individual configs on servers without dragging desktop settings along.

## Sources
- GNU Stow manual (gnu.org/software/stow/manual)
- chezmoi documentation (chezmoi.io)
- Git documentation, conditional includes `includeIf` (git-scm.com/docs/git-config)
