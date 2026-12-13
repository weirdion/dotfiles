"""What install and uninstall share: the list of links, backups and colored output."""

from __future__ import annotations  # The Python that macOS ships is 3.9.

import os
from pathlib import Path

# The repo is where this file is, whatever folder the script is run from.
REPO = Path(__file__).resolve().parent
HOME = Path(os.environ["HOME"])
ZSH_DIR = HOME / ".oh-my-zsh"
GIT_ALIASES = REPO / "config/gitconfig.aliases"

# Path in the home folder -> path in the repo.
LINKS = {
    "bin": "bin",
    ".bashrc": "config/bash/.bashrc",
    ".zshenv": "config/zsh/.zshenv",
    ".zshrc": "config/zsh/.zshrc",
    ".vimrc": "config/.vimrc",
    ".editorconfig": "config/.editorconfig",
    ".homebrew/brew.env": "config/homebrew/brew.env",
}
# The operator picks one of these, so it is not in LINKS.
P10K_LINK = ".p10k.zsh"
P10K_STYLES = {"lean": "config/zsh/.p10k-lean.zsh", "pretty": "config/zsh/.p10k-pretty.zsh"}

COLOR_BLUE = "\033[94m"
COLOR_RED = "\033[31m"
COLOR_GREEN = "\033[32m"
COLOR_YELLOW = "\033[93m"
COLOR_NONE = "\033[00m"

# Problems that the operator has to look at. They decide the exit code.
problems: list[str] = []


def print_info(message: str) -> None:
    print(message)


def print_title(message: str) -> None:
    print(f"{COLOR_BLUE}{message}{COLOR_NONE}")


def print_done(message: str) -> None:
    print(f"{COLOR_GREEN}{message}{COLOR_NONE}")


def print_warning(message: str) -> None:
    print(f"{COLOR_YELLOW}{message}{COLOR_NONE}")


def report_problem(message: str) -> None:
    """Print an error and make the script exit with a failure when it ends."""
    print(f"{COLOR_RED}{message}{COLOR_NONE}")
    problems.append(message)


def finish() -> int:
    """Print the result and return the exit code."""
    if problems:
        print(f"{COLOR_RED}\nFinished with {len(problems)} problem(s):{COLOR_NONE}")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print_info("\nAll done! \U00002705")
    return 0


def points_into_repo(link: Path) -> bool:
    """True if a link leads into this repo, also when the file it names is gone."""
    target = Path(os.path.realpath(link))
    return target == REPO or REPO in target.parents


def backups(path: Path) -> list[Path]:
    """The backups of a path, oldest first: name.backup, name.backup.1, name.backup.2, ..."""
    found = []
    candidate, number = path.with_name(f"{path.name}.backup"), 0
    while os.path.lexists(candidate):
        found.append(candidate)
        number += 1
        candidate = path.with_name(f"{path.name}.backup.{number}")
    return found


def back_up(path: Path) -> Path:
    """Move a file, folder or link aside without replacing an older backup."""
    older = len(backups(path))
    target = path.with_name(f"{path.name}.backup" + (f".{older}" if older else ""))
    path.rename(target)
    print_info(f"{path} found, moved to {target}")
    return target
