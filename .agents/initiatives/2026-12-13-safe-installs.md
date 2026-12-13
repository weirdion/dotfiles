# Safe installs and local rc files

**Status:** approved on 2026-12-13, in progress. It replaces the "reorganize by app" plan. The
reason is in [decisions.md](../decisions.md).

## Why

App installers append their lines to `~/.zshrc`. That file is a link into this public repo, so the
lines land in tracked files, and some of them hardcode a home path. The installer also has bugs that
damage or lose files, and nothing tests it.

## Steps

1. **Docker test. Done, except for its first run in CI.** `test/install-docker.sh` runs `test/test_install.py` in a disposable Linux
   container, locally and in CI. It covers a new machine and a machine that was set up by today's
   installer. A known bug is marked `expectedFailure`. When the bug is fixed the test reports an
   unexpected success and the run fails, so the mark must go in the same change.
2. **Fix the installer.**
   - One list of links that both `install` and `uninstall` use.
   - Find the repo from the script's own location, not the current folder.
   - Repair a link that points to a missing target. If a link points somewhere else that exists,
     report it and change nothing.
   - Never overwrite an older backup. Back up the GPG files too.
   - `uninstall` restores the backups. It leaves a `~/.gitconfig` that has other settings.
   - Fix the `$MACHINE` order and the `shell_work` subshell in `shell_common/env.sh`.
   - Do not start the GPG agent when there is no `~/.gnupg`: each new shell prints a `gpgconf` error.
3. **Local rc files.** `~/.zshrc`, `~/.zshenv` and `~/.bashrc` become small local files that source
   the repo's file.
   - If the source line is missing, add it. If it is there, change nothing.
   - Keep every other line in the file, in order. Lines that an app marks as "pre" stay above ours.
   - Never write through a link. Write a temporary file beside it, then rename it over the link.
   - Decide here whether `~/.p10k.zsh` stays a link: `p10k configure` writes to it.
   - Check whether the `~/bin` link is still needed. The repo's `bin/` is already on `PATH`.
4. **The operator's machine, with the operator present.** Show the plan and get a yes first. Back up
   the links and the uncommitted rc lines, and write down the rollback commands. Keep one working
   terminal open until new zsh and bash shells start cleanly. The Kiro and Antigravity lines move to
   the local files.

## Limits

- The container is Linux. It imitates macOS only by faking `uname`, so a change to macOS behavior
  also needs a run on a Mac: `python3 test/test_install.py` uses temporary home folders there.
- The full install downloads oh-my-zsh, its plugins and the theme at their latest version, as
  `install` does. An upstream change can break the test.

## Done when

- The Docker test passes with no `expectedFailure` left, and runs in CI.
- On the operator's machine, a line appended to `~/.zshrc` leaves `git status` clean.
