# dotfiles: agent boot

Shell, git, vim and Homebrew settings plus small command-line scripts, shared across macOS and
Linux machines. `install` sets a machine up and `uninstall` reverses it. What is here and how to
use it: [README.md](../README.md).

## Read first

0. **STEER**: read `agent-steer/INDEX.md` (a sibling checkout at `../agent-steer`, or public at
   https://gitlab.com/weirdion/agent-steer). Load the spine and the preferences, and pull
   ways-of-working on relevance. The files below state only what is local to this repo.
1. `local/session-log.md`, if it exists: the top entry says where things stand and what is next. On a
   fresh clone it does not exist, so read `git log` instead.
2. [decisions.md](decisions.md): settled choices.
3. [backlog.md](backlog.md): open work. Check it before you scope anything new.

## Local rules

- LOCAL: **This repo is public on both forges.** Before every commit, read the staged diff and the
  message as a stranger would, and run `gitleaks protect --staged`. Commit no home paths,
  hostnames, tokens, work config, or names of private projects. *Why:* a later delete does not
  remove anything from public history.
- LOCAL: **The working tree is the operator's live shell.** `~/.zshrc`, `~/.zshenv`, `~/.bashrc`
  and `~/bin` link to it or load files from it, so an edit or a branch switch takes effect in the
  next shell. After an rc change, start new shells and read their output: `zsh -i -c exit`, `zsh -c 'echo ok'`,
  `bash -i -c exit`. If a change moves or renames a linked file, work in a separate worktree.
  *Why:* a broken rc file breaks every terminal, including the agent's own shell.
- LOCAL: **Lines that an app adds, and settings for one machine, belong in the local rc files in the
  home folder, not in this repo.** *Why:* some hardcode a home path, and this repo is public.
- LOCAL: **Run `test/install-docker.sh` after a change to `install`, `uninstall` or a shell file.** It
  tests the tracked files as they are in the working tree, so stage a new file first. *Why:* it
  checks new and existing installs without touching the live home folder. After a change to macOS
  behavior, also run `python3 test/test_install.py` on a Mac, because the containers are Linux.
- LOCAL: **Only what a stranger can use belongs in the tracked `.agents/` files.** The session log, plans
  and notes about one machine go in `.agents/local/`, which git ignores. *Why:* this is a public repo,
  and it stays lean.
- LOCAL: **Ask before every push and every forge write.** *Why:* a push reaches two public forges
  at once.
- LOCAL: **Push a branch to GitLab first, and merge to `main` after its pipeline passes.** CI runs only
  on GitLab, for every branch. `git push origin` also sends the branch to GitHub, so name the GitLab
  address. Merge with a fast-forward, without a merge request: they are off in this project. *Why:* a
  commit that fails CI on `main` is already on both forges.

## Session end

Add one entry to the top of `local/session-log.md`: what changed, where it stands, the next step. Put
deferrals in [backlog.md](backlog.md) when they happen, and choices in [decisions.md](decisions.md).
