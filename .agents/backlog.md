# Backlog

Open work. If it is not here and not in flight, it does not exist. Delete an item when it closes:
the commit and the session log are its record.

The installer work is in the
[safe-installs plan](initiatives/2026-12-13-safe-installs.md).

---

## Later

- **Re-evaluate the stack.** Plugin manager or oh-my-zsh, Powerlevel10k or an alternative, a
  Brewfile, gitleaks or git-secrets. *Parked:* it would mix tool changes into the installer work.
  *Pull forward:* the safe-installs plan is done.
- **Update the oh-my-zsh plugins and theme.** `install` clones them once, and oh-my-zsh does not
  update custom plugins (upstream: https://github.com/ohmyzsh/ohmyzsh/issues/9512). From GitHub
  issue 4. *Pull forward:* with the stack item, because a plugin manager would solve it.
- **Install a Nerd Font.** The prompt needs one on a new machine, and the step must skip a font that
  is already there. From GitHub issue 2. *Pull forward:* with the stack item, or the next new
  machine.
- **Scan for secrets in the git setup.** The issue names git-secrets. gitleaks is the other
  candidate. From GitHub issue 1. *Pull forward:* with the stack item.
