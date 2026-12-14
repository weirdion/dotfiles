# Session log

Live state, newest first. Read the top first and write the top last. If a later session proves an
entry wrong, mark it superseded and keep it.

---

## 2026-12-13 (later): `install` is safe to repeat

- A second run asks nothing and changes nothing, unless a git setting differs from the repo.
- Plans and working notes go in `.agents/local/`, which is not committed.
- **Next:** the stack (backlog).

## 2026-12-13 (later): README, and an accidental uninstall

- The README describes every script, the local rc files and the development setup.
- The agent ran `uninstall -h` on the operator's machine to check the README. `uninstall` ignored
  its arguments, so it removed the setup. `install --zsh --symlinks` and the git include put it back.
  `uninstall` now rejects options, has `-h`, and asks before it removes anything, with tests.
- The operator declined a GitLab push mirror: pushing to GitLab first, by hand, is enough.

## 2026-12-13 (later): Convert scripts

- All four `convertTo*` scripts keep the original unless `-rm` is given, and never replace another file.
  `convertToWebm` has no `-rm`. `test/test_convert.py` covers this. `convertToMkv` uses Opus, because
  the Homebrew ffmpeg has no libvorbis.
- The operator dropped the other untracked scripts and the last stash.

## 2026-12-13 (later): CI moved to GitLab

- The pipeline runs on GitLab for every branch, with uv instead of Poetry. The GitHub workflow is
  removed. Merge requests are off in the GitLab project, so there is none for this work.
- The `repoUpsert` fix is on `main` on both forges. GitHub issues 1, 2 and 4 are closed, and two of the
  three stashes are dropped.

## 2026-12-13 (later): Merged, `repoUpsert` fixed

- The safe-installs work is on `main` on both forges, and CI passed there.
- `repoUpsert` read the fetch URL as a push URL, so a new project pushed only to GitHub. Fixed on
  the branch `fix/repo-upsert`, with tests that use fake forges. CI runs them.
- **Corrected:** the backlog said that a push to GitLab first would keep GitHub from getting ahead.
  A test showed that git goes on to GitHub after GitLab refuses. The backlog has the real options.
- **Waiting for the operator:** approval to push this branch, and to close GitHub issues 1, 2 and 4.

## 2026-12-13 (later): Reviewed before the first push

- The review read every commit as a stranger would: no secrets, home paths or private names. It found
  two bugs, now fixed and tested. The key lookup matched a part of an email, so it could pick a key
  for another address. `uninstall` crashed when `~/.oh-my-zsh` is a link. 36 tests.
- The branch `refresh/part-a` goes to both forges. CI runs only for a pull request or `main`.
- **Not yet verified:** the CI step on GitHub.
- **Waiting for the operator:** how to run CI and merge, and approval to close GitHub issues 1, 2
  and 4.
- **Next:** `repoUpsert` (backlog).

## 2026-12-13 (later): `.zshenv` cleaned up

- The terminal settings moved to `.zshrc`, and the options that only repeated zsh's defaults are gone.
  A terminal has the same options, aliases, key bindings and `PATH` as before.
- The Docker test has no `expectedFailure` left: 34 tests.
- Terminals opened before this still export `HISTFILE` to the programs they start, until they close.
- **Not yet verified:** the CI step on GitHub.
- **Waiting for the operator:** approval to push, and to close GitHub issues 1, 2 and 4.
- **Next:** `repoUpsert` (backlog).

## 2026-12-13 (later): The operator's machine is migrated

- **Step 4 of the [safe-installs plan](initiatives/2026-12-13-safe-installs.md) is done.** The rc files
  and `~/bin` are local. The app lines moved out of the repo's files, so those have no uncommitted
  changes. New zsh and bash terminals gave the same results before and after, and a line appended to
  `~/.zshrc` leaves `git status` clean.
- The first try was rolled back automatically. The check was wrong, not the setup: its fake terminal
  had no size, which crashes Kiro's terminal wrapper.
- **Not yet verified:** the CI step on GitHub.
- **Waiting for the operator:** approval to push, and to close GitHub issues 1, 2 and 4.
- **Next:** agree the `.zshenv` cleanup (`setopt monitor`) with the operator. Then `repoUpsert`.

## 2026-12-13 (later): Local rc files built

- **Step 3 of the [safe-installs plan](initiatives/2026-12-13-safe-installs.md) is done in the repo,**
  tested in Docker and on macOS (32 tests). It includes `~/bin` as a local folder. One
  known bug is left: `setopt monitor` (backlog).
- **The operator's machine is not migrated.** Its rc files and `~/bin` are still links, and the Kiro and
  Antigravity lines are still uncommitted. Do not run `install` there before step 4.
- `grep` has color again on macOS.
- **Not yet verified:** the CI step on GitHub.
- **Waiting for the operator:** step 4, with them present. Approval to push, and to close GitHub issues
  1, 2 and 4.
- **Next:** step 4.

## 2026-12-13 (later): Installer fixed

- **Step 2 of the [safe-installs plan](initiatives/2026-12-13-safe-installs.md) is done.** The Docker
  test now runs on a machine with GPG and on one without it. 21 tests, also run on macOS. Two known
  bugs are left: `setopt monitor` (backlog) and the rc links (step 3).
- **Changed for the operator:** a first terminal on macOS now gets the macOS aliases, so `md5sum` is
  `md5` and `grep` has no color. `PATH` is the same as before.
- **Not yet verified:** the CI step on GitHub. `install` has not been run on the live home folder.
- **Waiting for the operator:** approval to push, and to close GitHub issues 1, 2 and 4.
- **Next:** step 3, local rc files.

## 2026-12-13 (later): Plan replaced, install test added

- **Plan:** the [safe-installs plan](initiatives/2026-12-13-safe-installs.md) replaces "reorganize by
  app". Step numbers in the entry below belong to the old plan.
- **Test:** `test/install-docker.sh` covers new and existing machines. 16 tests: 5 pass, and 11 are
  known bugs marked `expectedFailure`. It ran in Docker and on macOS. Each known bug was seen to fail
  for its own reason, and two breaks made on purpose in a copy were caught.
- **Not yet verified:** the new CI step has not run on GitHub. It runs at the first pull request or
  push to `main`.
- **Waiting for the operator:** approval to push, and to close GitHub issues 1, 2 and 4.
- **Next:** step 2 of the plan, the installer fixes. Then `repoUpsert`.

## 2026-12-13: Steer adopted, Amazon Q removed

- **Step 1:** added `CLAUDE.md` and `.agents/`. This repo now owns the plan: steps 2 to 7 are in the
  backlog, and steps 8 to 15 are in the reorganization plan. The three open GitHub issues are copied
  into the backlog.
- **Step 5:** removed the Amazon Q blocks. New interactive zsh and bash shells, with and without a
  terminal, no longer print the "Q CLI is now Kiro CLI" warning.
- **Uncommitted on purpose:** the Kiro and Antigravity lines in `.zshrc` and `.bashrc`, until step 13.
  The six untracked `bin/` scripts wait for step 6.
- **Waiting for the operator:** approval to close GitHub issues 1, 2 and 4 with a comment, and to
  push. Also the scope of the wider rethink, before step 10.
- **Next:** step 2 (`setopt monitor`), then the `$MACHINE` order and step 3 (`repoUpsert`).
