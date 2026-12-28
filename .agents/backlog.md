# Backlog

Open work. Delete an item when it closes: the commit is its record.

---

## Later

- **Move this repo's primary to GitHub.** CI goes back to GitHub Actions, and GitLab becomes the warm
  copy. `repoUpsert` then sets it up. *Pull forward:* when the new `repoUpsert` is on `main` and the
  operator says go.

- **Re-evaluate the stack.** Plugin manager or oh-my-zsh, Powerlevel10k or an alternative, a
  Brewfile, gitleaks or git-secrets. The installer work that this waited for is done.
- **Update the oh-my-zsh plugins and theme.** `install` clones them once, and oh-my-zsh does not
  update custom plugins (upstream: https://github.com/ohmyzsh/ohmyzsh/issues/9512). From GitHub
  issue 4. *Pull forward:* with the stack item, because a plugin manager would solve it.
- **Install a Nerd Font.** The prompt needs one on a new machine, and the step must skip a font that
  is already there. From GitHub issue 2. *Pull forward:* with the stack item, or the next new
  machine.
- **Scan for secrets in the git setup.** The issue names git-secrets. gitleaks is the other
  candidate. From GitHub issue 1. *Pull forward:* with the stack item.
