# dotfiles: agent boot

Shell, git, vim and Homebrew settings plus small command-line scripts, shared across macOS and
Linux machines. `install` sets a machine up and `uninstall` reverses it. What is here and how to
use it: [README.md](../README.md).

## Read first

0. **STEER**: read `agent-steer/INDEX.md` (a sibling checkout at `../agent-steer`, or public at
   https://gitlab.com/weirdion/agent-steer). Load the spine and the preferences, and pull
   ways-of-working on relevance. The files below state only what is local to this repo.
1. [session-log.md](session-log.md): the top entry says where things stand and what is next.
2. [decisions.md](decisions.md): settled choices.
3. [backlog.md](backlog.md): open work. Check it before you scope anything new.
4. [initiatives/2026-12-13-safe-installs.md](initiatives/2026-12-13-safe-installs.md): only
   when the task touches `install`, `uninstall`, their tests or how files reach the home folder.

## Local rules

- LOCAL: **This repo is public on both forges.** Before every commit, read the staged diff and the
  message as a stranger would, and run `gitleaks protect --staged`. Commit no home paths,
  hostnames, tokens, work config, or names of private projects. *Why:* a later delete does not
  remove anything from public history.
- LOCAL: **The working tree is the operator's live shell.** `~/.zshrc`, `~/.zshenv`, `~/.bashrc`
  and `~/bin` link to it or load files from it, so an edit or a branch switch takes effect in the next shell. After an
  rc change, start new shells and read their output: `zsh -i -c exit`, `zsh -c 'echo ok'`,
  `bash -i -c exit`. If a change moves or renames a linked file, work in a separate worktree.
  *Why:* a broken rc file breaks every terminal, including the agent's own shell.
- LOCAL: **App installers append lines to the rc files. Do not commit those lines, and do not
  discard them.** They show up as uncommitted changes. Stage by explicit path, and by hunk in the
  rc files. *Why:* some hardcode a home path, and the apps need them. The safe-installs
  plan gives them a local home.
- LOCAL: **Run `test/install-docker.sh` after a change to `install`, `uninstall` or a shell file.** It
  tests the tracked files as they are in the working tree, so stage a new file first. *Why:* it
  checks new and existing installs without touching the live home folder.
- LOCAL: **Ask before every push and every forge write.** *Why:* a push reaches two public forges
  at once, and runs CI on GitHub.

## Session end

Add one entry to the top of [session-log.md](session-log.md): what changed, where it stands, the
next step. Put deferrals in [backlog.md](backlog.md) when they happen, and choices in
[decisions.md](decisions.md).
