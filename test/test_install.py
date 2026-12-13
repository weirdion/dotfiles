#!/usr/bin/env python3
"""
Tests install and uninstall on new and existing machines, each in a temporary home folder.

Run it with test/install-docker.sh. A known bug is marked expectedFailure: when you fix the bug,
remove the mark, because an unexpected success fails the run.
"""

import os
import pty
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent
EMAIL = "tester@example.com"
TOOL_PATH = f"{Path(sys.executable).parent}:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"

# What install created before 2026-12-13. Existing machines look like this, so this list stays as it
# is when install changes.
EXISTING_LINKS = {
    "bin": "bin",
    ".bashrc": "config/bash/.bashrc",
    ".zshenv": "config/zsh/.zshenv",
    ".zshrc": "config/zsh/.zshrc",
    ".vimrc": "config/.vimrc",
    ".editorconfig": "config/.editorconfig",
    ".homebrew/brew.env": "config/homebrew/brew.env",
    ".p10k.zsh": "config/zsh/.p10k-lean.zsh",
}


def tracked_files() -> list[str]:
    """Tracked files in a checkout, or every file in the copy that install-docker.sh unpacks."""
    if (SOURCE / ".git").exists():
        output = subprocess.run(
            ["git", "ls-files", "-z"], cwd=SOURCE, capture_output=True, text=True, check=True
        ).stdout
        return [name for name in output.split("\0") if name]
    return [str(path.relative_to(SOURCE)) for path in SOURCE.rglob("*") if path.is_file()]


def snapshot(folder: Path) -> dict[str, bytes]:
    return {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


class Machine:
    """A temporary home folder with the repo where the shell files expect it."""

    def __init__(self) -> None:
        # /tmp keeps the path short enough for the GPG agent's socket.
        self.home = Path(tempfile.mkdtemp(prefix="dotfiles-", dir="/tmp")).resolve()
        self.repo = self.home / "workspace/dotfiles"
        for name in tracked_files():
            target = self.repo / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SOURCE / name, target)
        self.env = {
            "HOME": str(self.home),
            "PATH": TOOL_PATH,
            "TERM": "xterm-256color",
            "LANG": "C.UTF-8",
            "GIT_CONFIG_NOSYSTEM": "1",
        }

    def close(self) -> None:
        # The shell files start a GPG agent for this home.
        subprocess.run(["gpgconf", "--kill", "all"], env=self.env, capture_output=True)
        shutil.rmtree(self.home, ignore_errors=True)

    def run(self, *command: str, answers: str = "", cwd: Path | None = None) -> str:
        """Run a command without a terminal. Returns stdout and stderr together."""
        result = subprocess.run(
            command,
            input=answers,
            cwd=cwd or self.repo,
            env=self.env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=300,
        )
        if result.returncode != 0:
            raise AssertionError(f"{command} exited {result.returncode}:\n{result.stdout}")
        return result.stdout

    def install(self, *flags: str, answers: str = "", cwd: Path | None = None) -> str:
        return self.run(
            sys.executable, str(self.repo / "install"), *flags, answers=answers, cwd=cwd
        )

    def uninstall(self) -> str:
        return self.run(sys.executable, str(self.repo / "uninstall"))

    def terminal(self, shell: str, command: str) -> tuple[str, str]:
        """Run a command in an interactive shell on a real terminal. Returns stdout and stderr."""
        errors = self.home / "stderr.txt"
        pid, terminal = pty.fork()
        if pid == 0:
            try:
                os.chdir(self.home)
                os.dup2(os.open(errors, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 2)
                os.execvpe(shell, [shell, "-i", "-c", command], self.env)
            finally:
                os._exit(127)
        output = b""
        while True:
            try:
                chunk = os.read(terminal, 4096)
            except OSError:  # Linux reports the closed terminal as an error.
                break
            if not chunk:
                break
            output += chunk
        os.waitpid(pid, 0)
        os.close(terminal)
        return output.decode(errors="replace"), errors.read_text()

    def set_up_like_before(self) -> None:
        """Put the home folder in the state that the installer left before 2026-12-13."""
        for name, target in EXISTING_LINKS.items():
            link = self.home / name
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(self.repo / target)
        (self.home / ".gitconfig").write_text(
            f"[user]\n\temail = {EMAIL}\n[include]\n\tpath = {self.repo}/config/gitconfig.aliases\n"
            "[custom]\n\tkept = yes\n"
        )


class InstallTest(unittest.TestCase):
    def setUp(self) -> None:
        self.machine = self.new_machine()
        self.home, self.repo = self.machine.home, self.machine.repo

    def new_machine(self) -> Machine:
        machine = Machine()
        self.addCleanup(machine.close)
        return machine

    def assert_shells_work(self) -> None:
        """New terminals start without errors and load the repo's settings."""
        for shell in ("zsh", "bash"):
            with self.subTest(shell=shell):
                output, errors = self.machine.terminal(
                    shell, 'alias ...; command -v repoUpsert; echo "EDITOR=$EDITOR"'
                )
                self.assertEqual(errors, "")
                self.assertIn("cd ../..", output)
                self.assertIn("bin/repoUpsert", output)
                self.assertIn("EDITOR=/usr/bin/vim", output)

    def assert_git_works(self) -> None:
        self.assertEqual(self.machine.run("git", "config", "--get", "user.email").strip(), EMAIL)
        self.assertEqual(
            self.machine.run("git", "config", "--includes", "--get", "alias.s").strip(), "status"
        )


class NewMachine(InstallTest):
    def test_full_install(self) -> None:
        before = snapshot(self.repo)
        output = self.machine.install(answers=f"1\n{EMAIL}\n")
        self.assertNotIn("failed", output.lower())
        for name in EXISTING_LINKS:
            self.assertTrue((self.home / name).exists(), f"{name} is missing or a dead link")
        self.assert_git_works()
        self.assert_shells_work()
        self.assertEqual(snapshot(self.repo), before, "the install changed the repo")

    def test_files_that_were_there_are_backed_up(self) -> None:
        (self.home / ".vimrc").write_text("mine\n")
        self.machine.install("--symlinks", answers="1\n")
        self.assertEqual((self.home / ".vimrc.backup").read_text(), "mine\n")

    @unittest.expectedFailure
    def test_older_backup_is_kept(self) -> None:
        (self.home / ".vimrc.backup").write_text("first\n")
        (self.home / ".vimrc").write_text("second\n")
        self.machine.install("--symlinks", answers="1\n")
        contents = {path.read_text() for path in self.home.glob(".vimrc.backup*")}
        self.assertEqual(contents, {"first\n", "second\n"})

    @unittest.expectedFailure
    def test_gpg_settings_are_backed_up(self) -> None:
        folder = self.home / ".gnupg"
        folder.mkdir(mode=0o700)
        (folder / "gpg.conf").write_text("# mine\n")
        self.machine.install("--gpg")
        self.assertIn("# mine\n", {path.read_text() for path in folder.glob("gpg.conf*")})

    @unittest.expectedFailure
    def test_install_from_another_folder(self) -> None:
        self.machine.install("--symlinks", answers="1\n", cwd=self.home)
        self.assertTrue((self.home / ".zshrc").exists(), ".zshrc is a dead link")


class ExistingMachine(InstallTest):
    def setUp(self) -> None:
        super().setUp()
        self.machine.set_up_like_before()

    def test_reinstall_keeps_everything_working(self) -> None:
        before = snapshot(self.repo)
        gitconfig = (self.home / ".gitconfig").read_text()
        # Keep .p10k.zsh and .gitconfig.
        output = self.machine.install(answers="n\nn\n")
        self.assertNotIn("failed", output.lower())
        self.assertEqual((self.home / ".gitconfig").read_text(), gitconfig)
        self.assert_git_works()
        self.assert_shells_work()
        self.assertEqual(snapshot(self.repo), before, "the install changed the repo")
        self.assertEqual(list(self.home.glob(".*.backup*")), [])

    @unittest.expectedFailure
    def test_dead_link_is_repaired(self) -> None:
        link = self.home / ".vimrc"
        link.unlink()
        link.symlink_to(self.repo / "config/moved/.vimrc")
        self.machine.install("--symlinks", answers="n\n")
        self.assertTrue(link.exists(), ".vimrc is still a dead link")

    @unittest.expectedFailure
    def test_app_lines_stay_out_of_the_repo(self) -> None:
        self.machine.install("--symlinks", answers="n\n")
        before = snapshot(self.repo)
        for name in (".zshrc", ".zshenv", ".bashrc"):
            with (self.home / name).open("a") as file:
                file.write("# added by an app\n")
        self.assertEqual(snapshot(self.repo), before)


class Uninstall(InstallTest):
    def test_links_are_removed_and_the_repo_is_kept(self) -> None:
        self.machine.set_up_like_before()
        before = snapshot(self.repo)
        self.machine.uninstall()
        for name in set(EXISTING_LINKS) - {".editorconfig"}:
            self.assertFalse(os.path.lexists(self.home / name), f"{name} is still there")
        self.assertEqual(snapshot(self.repo), before)

    @unittest.expectedFailure
    def test_editorconfig_link_is_removed(self) -> None:
        self.machine.set_up_like_before()
        self.machine.uninstall()
        self.assertFalse(os.path.lexists(self.home / ".editorconfig"))

    @unittest.expectedFailure
    def test_backups_are_restored(self) -> None:
        (self.home / ".vimrc").write_text("mine\n")
        self.machine.install("--symlinks", answers="1\n")
        self.machine.uninstall()
        self.assertEqual((self.home / ".vimrc").read_text(), "mine\n")

    @unittest.expectedFailure
    def test_other_git_settings_are_kept(self) -> None:
        self.machine.set_up_like_before()
        self.machine.uninstall()
        self.assertIn("kept = yes", (self.home / ".gitconfig").read_text())


class ShellFiles(InstallTest):
    def setUp(self) -> None:
        super().setUp()
        self.machine.set_up_like_before()

    @unittest.expectedFailure
    def test_scripts_start_without_errors(self) -> None:
        self.assertEqual(self.machine.run("zsh", "-c", "echo ok"), "ok\n")

    @unittest.expectedFailure
    def test_first_zsh_on_macos_gets_macos_aliases(self) -> None:
        fake_tools = self.home / "fake"
        fake_tools.mkdir()
        (fake_tools / "uname").write_text("#!/bin/sh\necho Darwin\n")
        (fake_tools / "uname").chmod(0o755)
        self.machine.env["PATH"] = f"{fake_tools}:{TOOL_PATH}"
        output = self.machine.run(
            "zsh", "-fc", f"source {self.repo}/config/shell_common/env.sh; alias lsblk || true"
        )
        self.assertIn("diskutil list", output)

    def work_setting(self, shell: str) -> str:
        (self.repo / "config/shell_work/work.sh").write_text("export WORK_SETTING=loaded\n")
        command = f'source {self.repo}/config/shell_common/env.sh; echo "work=$WORK_SETTING"'
        return self.machine.run(shell, "-c", command)

    def test_work_settings_load_in_zsh(self) -> None:
        self.assertIn("work=loaded", self.work_setting("zsh"))

    @unittest.expectedFailure
    def test_work_settings_load_in_bash(self) -> None:
        self.assertIn("work=loaded", self.work_setting("bash"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
