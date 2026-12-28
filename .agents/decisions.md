# Decisions

Settled choices, with date and reason. Append-only: an entry stands until a later dated entry
revises it.

---

## 2026-12-28: GitHub is primary, and CI runs on GitHub Actions

**Decision:** GitHub is the source of truth, and GitLab is a warm copy with CI off. The workflow is
`.github/workflows/check.yml`, and `.gitlab-ci.yml` is gone. The jobs are the same: lint in the pinned
uv image, and the install test in containers. This replaces "GitLab is primary" (2025-11-15) and "CI
runs on GitLab" (2026-12-13). uv stays.

**Why:** the operator's other repos have their primary on GitHub, and `repoUpsert` now sets a repo up
that way. One layout for all repos is simpler to keep. The runner has Docker of its own, so the install
test needs no Docker-in-Docker service.

## 2026-12-27: `repoUpsert` sets up a repo and stops

**Decision:** `repoUpsert` creates the primary and a warm copy, applies the default settings to both,
and sets up the local remote. GitHub is the default primary. A second run changes only what differs,
and `--check` reports without changing anything. It never reads or changes the primary's
Environments, secrets or variables. On a warm copy it reports them and deletes nothing. The defaults
are written in the script. It knows no list of repos and no other tool.

**Why:** most repos now have their primary on GitHub. Environments and secrets belong to whatever
deploys the repo, so a script that changed them would fight that tool. A second script for existing
repos would repeat the same checks, so `repoUpsert` is also the drift check.

**Not changed:** this repo stays primary on GitLab, with its CI there, until it moves in one step
([backlog.md](backlog.md)).

## 2026-12-13: `install` can run again at any time

**Decision:** `install` adds what is missing, and asks only about a value that differs from the repo. It
keeps an existing `~/.p10k.zsh` and fills in `~/.gitconfig` setting by setting. One entry point with
flags stays. There is no Makefile for the setup.

**Why:** it used to ask whether to overwrite both files on every run, and a yes replaced every other git
setting on that machine. A Makefile would be a second list of the same actions.

## 2026-12-13: CI runs on GitLab, with uv

**Decision:** the pipeline is `.gitlab-ci.yml`, and the GitHub workflow is gone. uv replaces Poetry.
The lint job runs on Alpine. The install test keeps a Debian container.

**Why:** GitLab is the primary, so a commit is checked there before the mirror has it. The install test
stands in for a real Linux machine, and Alpine has a different C library and different basic tools.
Images are pinned by digest, and uv skips releases newer than 14 days.

## 2026-12-13: Fix the installer instead of reorganizing by app

**Decision:** There is no manifest file and no move to one folder per app. Docker is the way to test
installs locally and in CI.

**Why:** a check against the code showed that zsh, bash and Homebrew already have folders, and that
moving the other three files fixes no bug. Moving `gitconfig.aliases` would also break every
existing `~/.gitconfig` that includes it by path. One list shared by `install` and `uninstall` fixes
the drift that the manifest was for, without needing a newer Python than the one macOS ships.

**Revisit if:** many more apps are added, or Windows is.

## 2026-12-13: `.zshenv` holds only what scripts need

**Decision:** history, theme and shell options are in `.zshrc`. The history variables are not exported.

**Why:** every zsh reads `.zshenv`. There, `setopt monitor` printed an error in every script,
`NO_xtrace` switched `zsh -x` off, and the exported `HISTFILE` made bash write into the zsh history.

## 2026-12-13: `~/bin` is a local folder with a link to each script

**Decision:** `install` links each script in `bin/` into a local `~/bin`, and removes the links to
scripts that are gone. If `~/bin` has its own program with the same name, `install` keeps it and
reports it. The repo's `bin/` also stays on `PATH`.

**Why:** through a link to the whole folder, every program that an app installs in `~/bin` landed in
this public repo. Dropping `~/bin` would break anything that calls a script by that path.

**Cost:** a new script is in `~/bin` only after the next `install --symlinks`. `PATH` covers the gap in
interactive shells.

## 2026-12-13: The rc files are local and load the repo's files

**Decision:** `~/.zshrc`, `~/.zshenv` and `~/.bashrc` are local files with one line from `install`. The
line goes above an app's "post block", or at the end. The other dotfiles stay links.

**Why:** installers append to the rc files, and through a link they edited this public repo. At the
end, our settings win over the defaults that a new machine comes with. `~/.p10k.zsh` can stay a link:
`p10k configure` deletes the link and writes a local file, so it does not write into the repo.

**Cost:** the local lines are not versioned. On a new machine each app adds its own again.

## 2026-12-13: GPG is optional, and signing needs a usable key

**Decision:** `install` turns on `commit.gpgsign` only when it finds a key that can sign now. Without
GPG, or with no key or an expired one, it says so and commits stay unsigned. It adds missing lines
to the GPG files and never replaces them.

**Why:** signing was turned on before the key was looked up. Without GPG the installer crashed, and
every later commit on that machine failed.

## 2026-12-13: `uninstall` keeps `~/.gitconfig`

**Decision:** `uninstall` removes only the include of the repo's aliases. It removes a link only if
it leads into this repo.

**Why:** the file also holds the identity and the settings that other tools add, and nothing records
which lines `install` wrote.

## 2026-12-13: Remove Amazon Q

**Decision:** The Amazon Q shell blocks are removed and do not come back. Kiro CLI replaced it.

**Why:** the blocks called `q`, which is now a Kiro shim that prints a warning on every call.

## 2026-12-13: Keep the stack while the installer changes

**Decision:** oh-my-zsh, Powerlevel10k and the Python `install` stay while the installer is being fixed.
Whether to replace them is a separate item in [backlog.md](backlog.md).

**Why:** changing the installer and the tools together would hide which change broke a shell.

## 2026-12-13: Agent context lives in `.agents/`

**Decision:** One agent context, with `CLAUDE.md` as a thin pointer. The backlog lives here, not in
forge issues.

**Why:** the repo is small and its parts are coupled through `install`. A backlog next to the code
is read at boot, and issues were not.

## 2025-11-15: GitLab is primary, GitHub is the mirror

**Decision:** GitLab is the source of truth. `origin` fetches from GitLab and pushes to both
forges. A commit that exists only on GitHub is drift.

**Why:** GitLab is the platform in daily use. GitHub is kept for visibility.
