# Backlog

Open work. If it is not here and not in flight, it does not exist. Delete an item when it closes:
the commit and the session log are its record.

Step numbers match the [reorganization plan](initiatives/2026-12-13-reorganize-by-app.md), which
holds steps 8 to 15.

---

## Next: hygiene and fixes

- **Step 2: `setopt monitor` in `.zshenv`.** Every non-interactive zsh prints
  `can't change option: monitor`, because `.zshenv` runs where job control is not available. Move the
  interactive-only options (`monitor`, `notify`, `long_list_jobs`, and any others in the file) to
  `.zshrc`. Done when `zsh -c 'echo ok'` prints only `ok`.
- **Step 3: `repoUpsert` can leave a repo pushing to one forge.** If a remote has no explicit
  `pushurl`, `git remote get-url --push --all` returns the fetch URL. `get_push_urls` reads that as
  "already set", so only the other forge is added. Read `git config --get-all remote.<r>.pushurl`
  instead. Test with local bare remotes: no pushurl, already configured, and a second run.
  In the same change, consider the order: this repo's `origin` lists GitHub before GitLab, so a
  push reaches the mirror before the primary. If GitLab then refuses it, the mirror is ahead.
- **Step 6: commit the untracked `bin/` scripts**, each after a check for home paths and secrets,
  and list them in the README.
  - `ariaGet` and `convertToWebP` fail `black --check`, so CI would fail.
  - `packageCheck` has a home path in its shebang. It needs `requests` and `beautifulsoup4`, which
    are not in `pyproject.toml` on `main` (see the newest stash). The README already lists it.
  - `stitchVideos` starts with `#!/bin/bash`, so `test/shellcheck-run.sh` skips it.
  - `removeFirstXSeconds` always removes 60 seconds, with no argument for it, and deletes the
    original file.
- **Step 7: three stashes** (Dec 2023 GPG installer, Jan 2025 rc and p10k tweaks, Apr 2025 poetry
  dependencies for `packageCheck`). Show the operator what each does and whether it still applies,
  then commit or drop it as they decide.

## Gaps to fix during the reorganization

- **`$MACHINE` is read before it is set** (step 8). `shell_common/env.sh` tests it before it sources
  `exports.sh`. A first zsh on macOS gets the Linux aliases. Nested shells inherit the variable,
  which hides the bug. Confirmed in a clean zsh on macOS. It is a small fix and can go earlier.
- **`uninstall` does not match the README** (step 10). It deletes `~/.gitconfig`, never restores the
  `.backup` files, and leaves the `.editorconfig` link.
- **`install` overwrites `~/.gnupg/gpg.conf` and `gpg-agent.conf` without a backup** (step 10).
- **`black` checks only `bin/`** (step 14). `install`, `uninstall` and `test/` are not checked.
  `pyproject.toml` requires Python 3.13 but sets `black` to target `py39`.

## Later

- **Re-evaluate the stack.** Plugin manager or oh-my-zsh, Powerlevel10k or an alternative, a
  Brewfile, gitleaks or git-secrets. *Parked:* it would mix tool changes into the reorganization.
  *Pull forward:* the reorganization is done, or the operator widens its scope.
- **Update the oh-my-zsh plugins and theme.** `install` clones them once, and oh-my-zsh does not
  update custom plugins (upstream: https://github.com/ohmyzsh/ohmyzsh/issues/9512). From GitHub
  issue 4. *Pull forward:* with the stack item, because a plugin manager would solve it.
- **Install a Nerd Font.** The prompt needs one on a new machine, and the step must skip a font that
  is already there. From GitHub issue 2. *Pull forward:* with the stack item, or the next new
  machine.
- **Scan for secrets in the git setup.** The issue names git-secrets. gitleaks is the other
  candidate. From GitHub issue 1. *Pull forward:* with the stack item.
