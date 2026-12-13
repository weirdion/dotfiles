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
2. **Fix the installer. Done.** The link rules and the shared list are in `setup_common.py` and
   `install`.
3. **Local rc files. Done.** `install` adds one line to `~/.zshrc`, `~/.zshenv` and `~/.bashrc`, and
   keeps the rest. The rules are in `source_from` in `install` and `write_lines` in `setup_common.py`.
   The repo can now be in any folder. `~/bin` is a local folder with a link to each script
   (`link_scripts` in `install`).
4. **The operator's machine, with the operator present.** Show the plan and get a yes first. Back up
   the links and the uncommitted rc lines, and write down the rollback commands. Keep one working
   terminal open until new zsh and bash shells start cleanly. The Kiro and Antigravity lines move to
   the local files.
   - `install` does not copy those lines, because it cannot tell them from the operator's own edits.
     Put them in the local files first, then remove them from the repo's files.
   - `~/bin` changes from a link to a local folder with a link to each script, the untracked ones
     included.

## Limits

- The container is Linux. It imitates macOS only by faking `uname`, so a change to macOS behavior
  also needs a run on a Mac: `python3 test/test_install.py` uses temporary home folders there.
- The full install downloads oh-my-zsh, its plugins and the theme at their latest version, as
  `install` does. An upstream change can break the test.

## Done when

- The Docker test passes with no `expectedFailure` left, and runs in CI.
- On the operator's machine, a line appended to `~/.zshrc` leaves `git status` clean.
