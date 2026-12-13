# Backlog

Open work. If it is not here and not in flight, it does not exist. Delete an item when it closes:
the commit and the session log are its record.

The installer work, with its known bugs, is in the
[safe-installs plan](initiatives/2026-12-13-safe-installs.md).

---

## Next: hygiene and fixes

- **`setopt monitor` in `.zshenv`.** Every non-interactive zsh prints
  `can't change option: monitor`, because `.zshenv` runs where job control is not available. Move the
  interactive-only options (`monitor`, `notify`, `long_list_jobs`, and any others in the file) to
  `.zshrc`. Done when `zsh -c 'echo ok'` prints only `ok`, and its test has no
  `expectedFailure` mark.
- **`repoUpsert` can leave a repo pushing to one forge.** If a remote has no explicit
  `pushurl`, `git remote get-url --push --all` returns the fetch URL. `get_push_urls` reads that as
  "already set", so only the other forge is added. On a new
  remote that fetches from GitLab, GitHub becomes the only push target. Read
  `git config --get-all remote.<r>.pushurl` instead. Test with local bare remotes: no pushurl,
  already configured, and a second run.
  In the same change, consider the order: this repo's `origin` lists GitHub before GitLab, so a
  push reaches the mirror before the primary. If GitLab then refuses it, the mirror is ahead.
- **Commit the untracked `bin/` scripts**, each after a check for home paths and secrets,
  and list them in the README.
  - `ariaGet` and `convertToWebP` fail `black --check`, so CI would fail.
  - `packageCheck` has a home path in its shebang. It needs `requests` and `beautifulsoup4`, which
    are not in `pyproject.toml` on `main` (see the newest stash). The README already lists it.
  - `stitchVideos` starts with `#!/bin/bash`, so `test/shellcheck-run.sh` skips it.
  - `removeFirstXSeconds` always removes 60 seconds, with no argument for it, and deletes the
    original file.
- **Three stashes** (Dec 2023 GPG installer, Jan 2025 rc and p10k tweaks, Apr 2025 poetry
  dependencies for `packageCheck`). Show the operator what each does and whether it still applies,
  then commit or drop it as they decide.
- **`black` checks only `bin/`.** `install`, `uninstall` and `test/` are not checked. `pyproject.toml`
  requires Python 3.13 but sets `black` to target `py39`.
- **README:** bring it in line with what exists, after the safe-installs work: the scripts,
  `repoUpsert`, the tests, and where app lines go.
- **CI exists only on GitHub,** while GitLab is primary. The operator decides where it should live.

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
