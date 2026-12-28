# My Dotfiles

Personal dev environment setup that I use across machines. Nothing fancy, just automates the boring stuff so I can get coding faster.

## What's in here

- **Shell setup**: Zsh with Oh My Zsh, Powerlevel10k theme, and the usual productivity plugins
- **Git config**: Bunch of useful aliases and GPG signing setup
- **Utility scripts**: Random tools I've built over time for downloading and converting videos, syncing repos, etc.
- **Cross-platform**: Works on both macOS and Linux (And no, windows doesn't count as a developer machine)

## Structure

```
dotfiles/
├── bin/                   # My custom scripts (listed below)
├── config/
│   ├── zsh/               # Zsh configs and themes
│   ├── bash/              # Bash fallback
│   ├── shell_common/      # Shared stuff (aliases, functions)
│   ├── shell_work/        # Work-specific configs (empty by default)
│   ├── homebrew/          # Homebrew settings
│   ├── .vimrc
│   ├── gitconfig.aliases  # Git shortcuts I actually use
│   └── .editorconfig      # editorconfig for IDEs to pick up globally
├── test/                  # Lint and install tests
├── install                # Python installer script
├── setup_common.py        # What install and uninstall share, such as the list of links
└── uninstall              # Clean removal
```

## Installation

Just clone and run the installer:

```bash
git clone <this-repo> ~/workspace/dotfiles
cd ~/workspace/dotfiles
./install
```

The installer will:
- Back up your existing configs (adds `.backup` suffix, and never replaces an older backup)
- Install Oh My Zsh and plugins
- Add one line to `~/.zshrc`, `~/.zshenv` and `~/.bashrc` that loads the file from this repo, and keep the rest of each file
- Set up symlinks for the other dotfiles, and one for each script in `~/bin`
- Configure Git: add the settings that are missing, and ask before replacing one that differs (it'll ask for your email)
- Set up GPG signing if you have it

It's safe to run again, for example after a `git pull`. Changes to linked files and shell configs don't need it.

### To run the installer selectively

```shell
> ./install -h

usage: install [-h] [--zsh] [--symlinks] [--gpg] [--git] [--all]

Install/setup utility

options:
  -h, --help  show this help message and exit
  --zsh       Setup oh-my-zsh, plugins and themes
  --symlinks  Set up the local rc files and the symlinks
  --gpg       Configure GPG agent and pinentry
  --git       Configure Git and GPG signing
  --all       Run all tasks (default if no flags are provided)
```

## What you get

**Shell improvements:**
- Smart autocompletion and syntax highlighting
- History search that actually works
- A decent-looking prompt (Powerlevel10k)

**Git shortcuts** (just a few favorites):
```bash
git s          # status
git lo         # pretty log
git peeps      # who's been committing
git whoami     # current git identity
```

**Scripts** (in `bin/`, linked into `~/bin`):

| Script | What it does | Needs |
|---|---|---|
| `getVideo [resolution] <url>` | Download a video, 480p by default | yt-dlp |
| `getMusic <url>` | Download the audio as MP3 | yt-dlp, ffmpeg |
| `convertToMp4 [-rm] <files>` | Convert videos to MP4 | ffmpeg |
| `convertToMkv [-rm] <files>` | Convert videos to MKV | ffmpeg |
| `convertToWebm <files>` | Convert videos to WebM | ffmpeg |
| `convertToWebP [-rm] <files>` | Convert images to WebP | cwebp |
| `hflip <files>` | Mirror videos, **replaces the original** | ffmpeg |
| `stripMetaDataFromVideo <files>` | Remove metadata, **replaces the original** | ffmpeg |
| `sortDownloads` | Sort `~/Downloads` into folders by file type | |
| `branchUpdate` | Stash, pull with rebase, unstash | git |
| `repoUpsert [name]` | Set up a repo on its primary forge and a warm copy on the other, with the default settings | gh, glab |

The `convertTo*` scripts keep the original unless you pass `-rm`, and never overwrite another file.

`repoUpsert` shows what differs from the defaults and asks before it changes anything. A second run
changes only what differs, and `--check` reports that without changing anything. GitHub is the default
primary. Use `--primary gitlab` for a repo whose primary is on GitLab, and `--push-both` to push to the
warm copy too. The script never reads or changes the primary's Environments, secrets or variables. On
a warm copy, it reports them and deletes nothing.

## Removal

If you want to undo everything:

```bash
./uninstall
```

It asks first. This removes the symlinks, the line in your rc files and oh-my-zsh, and restores your original files from their newest backup. Your `~/.gitconfig` stays, without the aliases from this repo.

## Customization

- Settings for one machine go in the local `~/.zshrc`, `~/.zshenv` or `~/.bashrc`. App installers add their lines there too, so both stay out of this repo
- Settings for every machine go in `config/`. The local files load them
- Add work stuff to `config/shell_work/` (git ignored)
- Platform-specific aliases go in `config/shell_common/darwin.aliases.sh` or `linux.aliases.sh`
- Toss new scripts in `bin/` (included in path), then run `./install --symlinks` to link them into `~/bin`. A script for one machine can go straight into `~/bin`

## Development

Needs [uv](https://docs.astral.sh/uv/), ShellCheck and Docker. `uv sync` creates `.venv`.

```bash
uv run test/python-lint.py      # Format the Python files
./test/shellcheck-run.sh        # Check the shell scripts
./test/install-docker.sh        # Test install and uninstall in containers
python3 test/test_repo_upsert.py
python3 test/test_convert.py
```

GitHub Actions runs all of these on every branch.

## Requirements

- Python 3.9+ for the installer, so the one that macOS ships works. Development uses 3.13+
- Git
- GPG (optional). Commits are signed only if you have a key for your git email

That's about it. Feel free to fork and adapt for your own setup.
