# Reorganize by app

**Status:** design agreed on 2026-12-13, not started. The operator is also rethinking the repo as a
whole, so confirm the scope with them before step 10. Steps 8 and 9 hold for any layout.

## Why

The repo started as shell exports and aliases, and now carries settings for several apps. Adding
one app means editing three places, and app installers write their own lines into the tracked rc
files of a public repo.

**Scope:** the layout, and how files reach the home folder. The stack does not change (see
[decisions.md](../decisions.md)). Steps 1 to 7 are in [backlog.md](../backlog.md).

## Design

**1. One folder per app.**

```
config/
  zsh/  bash/  vim/  git/  homebrew/  editorconfig/
  shell_common/   # shared by zsh and bash, not an app
  shell_work/     # stays git-ignored
manifest.toml     # source, destination, method, optional os
```

**2. One manifest.** `install` and `uninstall` both read `manifest.toml` (`tomllib`, standard
library). Today each has its own list and they have drifted: `uninstall` misses `.editorconfig`.

**3. Two methods.**

| Method | Files | How |
|---|---|---|
| `source` | `.zshrc`, `.bashrc`, `.zshenv`, git | The home file is a real, untracked, machine-local file. The repo's file is loaded from it |
| `link` | `.vimrc`, `.editorconfig`, `.p10k.zsh`, `bin`, `.homebrew/brew.env` | Symlink, as today |

For the shells, `install` maintains one marked block in the home file:

```zsh
# >>> dotfiles >>>
export DOTFILES_DIR="$HOME/workspace/dotfiles"
source "$DOTFILES_DIR/config/zsh/zshrc.zsh"
# <<< dotfiles <<<
```

Git uses its own include: shared settings move from Python calls in `install` to a file in
`config/git/`, included from `~/.gitconfig`. Name, email, signing key and `commit.gpgsign` stay in
the local file, because signing without a key on the machine breaks every commit.

*Why source instead of link:* installers append to `~/.zshrc`. When that is a link, they edit a
public repo. When it is a local file, their lines land where they belong. The cost is that the home
file isn't versioned: a new machine gets only our block, and each app re-adds its own lines. The
operator accepts that. Stow and chezmoi were considered and not chosen: `install` also does plugins,
GPG and git, so either would be an extra tool, not a replacement.

## Rules for the `source` method

- **Never write through a link.** `~/.zshrc` is a link into the repo today, so opening it for
  writing edits the tracked file. Write a temporary file beside it, then rename it over the link.
- **Keep everything outside the markers** byte for byte. A home file that already exists as a real
  file gets the block inserted. It is never replaced.
- **Keep position on re-run.** Update the block where it stands. App "pre" blocks must stay above
  it and "post" blocks below it.
- **Unknown state stops.** If the home file links somewhere other than this repo, or only one marker
  is present, report it and change nothing.
- **Backups must not overwrite.** Today's `.backup` rename silently replaces an older backup.
- `uninstall` removes only the block or the include. Today it deletes the whole `~/.gitconfig`,
  which would now destroy local settings.

## Steps

8. **Container test, against today's installer first.** This gives a baseline before anything
   moves.
   - A Linux container with zsh, bash, git and Python 3.13, running as a non-root user. Pin the
     base image by digest, at least 14 days old.
   - Copy in only git-tracked files. Never mount the real home folder, and never copy
     `config/shell_work/`.
   - One command runs everything, and it exits non-zero on failure.
   - Feed the prompts through stdin for the baseline. Record what fails.
   - Confirm two things so far only read in the code. If confirmed, fix them in this part:
     - `install` fails on a link whose target has moved, because the old link still exists.
     - `env.sh` loads `shell_work` files inside a piped `while` loop. In bash that is a subshell,
       so their exports are lost.
   - Cover the `$MACHINE` order bug too. It is confirmed: see [backlog.md](../backlog.md).
9. **Make `install` and `uninstall` testable.** Add flags for the prompts (Powerlevel10k style, git
   email, overwrite answers). Resolve the repo from the script's own location, not the current
   folder: run from elsewhere, it creates dead links today.
10. **Manifest and methods**, with the rules above. No files move yet.
11. **Move files into app folders.** Update the paths in `test/shellcheck-run.sh`, CI and the README.
12. **Temporary home folder on macOS**, after the container passes. Set `HOME` to a scratch folder
    that holds a copy of the repo at `workspace/dotfiles`. This covers macOS's zsh, the macOS
    aliases and Homebrew reading `brew.env`. It is not isolation: a script can still write
    outside it. Unset `ZDOTDIR` and `XDG_CONFIG_HOME`.
13. **The operator's real machine, with the operator present.** Show the plan and get a yes first.
    - Until this runs, the live links point at the old paths. Don't merge or check out step 11's
      moves in `~/workspace/dotfiles` ahead of it, or every new shell breaks. Use a branch in a
      separate worktree.
    - Back up the current links, `~/.gitconfig`, and the uncommitted rc diff.
    - Create the local files, with the Kiro and Antigravity lines placed around our block in their
      required order.
    - Keep one working terminal open until new zsh and bash shells both start cleanly.
    - Write the rollback commands down before starting.
14. **CI.** Run the container test on every push. CI exists only on GitHub today, while GitLab is
    primary. Ask the operator where it should live.
15. **README:** bring it in line with what exists (the layout, the manifest and its two methods, how
    to add an app, where app-injected lines go, the scripts, `repoUpsert`).

**Out of scope:** a PowerShell profile. The repo has none today. The manifest's `os` field and the
`source` method leave room for it.

## What the container test covers

| Case | Expected |
|---|---|
| Fresh install | Home files created, with one block each |
| Migration from today's links | Each becomes a real file; the repo's files are unchanged |
| Second run | No change |
| App lines above and below the block | Survive a reinstall, in order |
| Existing real `~/.zshrc` | Content kept, block added |
| Link to a moved or missing target | Repaired |
| Link to a foreign target, or one marker missing | Reported, nothing changed |
| Uninstall | Only our block, include and links removed |
| Shell startup, zsh and bash, interactive and not | No errors; the expected aliases and `PATH` exist |

## Done when

- The container test passes, and runs in CI.
- On the operator's machine, the rc files are local files. A line appended to `~/.zshrc` leaves
  `git status` clean.
- Adding an app takes one folder and one manifest entry.
