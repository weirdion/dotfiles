"""What install and uninstall share: the list of links, backups and colored output."""

from __future__ import annotations  # The Python that macOS ships is 3.9.

import os
import re
import shlex
import stat
import tempfile
from pathlib import Path

# The repo is where this file is, whatever folder the script is run from.
REPO = Path(__file__).resolve().parent
HOME = Path(os.environ["HOME"])
ZSH_DIR = HOME / ".oh-my-zsh"
GIT_ALIASES = REPO / "config/gitconfig.aliases"

# Path in the home folder -> path in the repo. App installers append lines to these files. So each
# is a local file with one line that loads the repo's file, and the app lines stay out of the repo.
SOURCED = {
    ".bashrc": "config/bash/.bashrc",
    ".zshenv": "config/zsh/.zshenv",
    ".zshrc": "config/zsh/.zshrc",
}
# The same, for files that only the operator changes. These are links.
LINKS = {
    ".vimrc": "config/.vimrc",
    ".editorconfig": "config/.editorconfig",
    ".homebrew/brew.env": "config/homebrew/brew.env",
}
# ~/bin is a local folder with a link to each script in here. A link to the whole folder would put
# every program that an app installs in ~/bin into this repo.
SCRIPTS = REPO / "bin"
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


def prompt_yes_no(question: str) -> bool:
    while (answer := input(f"{question} (y/n): ").lower()) not in {"y", "yes", "n", "no"}:
        print_warning("Invalid input.")
    return answer[0] == "y"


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


def points_into_repo(link: Path, folder: Path = REPO) -> bool:
    """True if a link leads into this repo, also when the file it names is gone."""
    target = Path(os.path.realpath(link))
    return target == folder or folder in target.parents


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


def source_line(source: str) -> str:
    """The line in a local rc file that loads the repo's file."""
    return f'export DOTFILES_DIR={shlex.quote(str(REPO))}; source "$DOTFILES_DIR/{source}"'


def find_source_line(lines: list[str], source: str) -> int | None:
    """The position of that line, also when it names an earlier location of the repo."""
    pattern = re.compile(rf'export DOTFILES_DIR=.*; source "\$DOTFILES_DIR/{re.escape(source)}"\s*')
    return next((i for i, line in enumerate(lines) if pattern.fullmatch(line)), None)


def read_lines(path: Path) -> list[str]:
    """The lines of a file with their endings, so that writing them back changes nothing."""
    with path.open(encoding="utf-8", errors="surrogateescape", newline="") as file:
        return file.read().splitlines(keepends=True)


def write_lines(path: Path, lines: list[str]) -> None:
    """
    Replace a file in one step. This never writes through a link: the link itself is replaced, and
    the file that it points to does not change. A shell that starts meanwhile reads a whole file.
    """
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o644
    handle, temporary = tempfile.mkstemp(prefix=f"{path.name}.", dir=path.parent)
    try:
        with open(handle, "w", encoding="utf-8", errors="surrogateescape", newline="") as file:
            file.writelines(lines)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise
