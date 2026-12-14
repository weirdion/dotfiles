# Backlog

Open work. If it is not here and not in flight, it does not exist. Delete an item when it closes:
the commit and the session log are its record.

The installer work is in the
[safe-installs plan](initiatives/2026-12-13-safe-installs.md).

---

## Next: hygiene and fixes

- **A push that GitLab refuses still reaches GitHub.** Git pushes to every push URL, also after one
  fails, in any order. So the mirror can get ahead of the primary. A push mirror on GitLab would
  prevent it, because then only GitLab writes to GitHub. The operator decides whether that is worth
  a GitHub credential stored on GitLab.
- **README:** bring it in line with what exists, after the safe-installs work: the scripts,
  `repoUpsert`, the tests, and where app lines go.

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
