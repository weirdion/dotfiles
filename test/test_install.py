#!/usr/bin/env python3
"""
Tests install and uninstall on new and existing machines, each in a temporary home folder.

Run it with test/install-docker.sh. A known bug is marked expectedFailure: when you fix the bug,
remove the mark, because an unexpected success fails the run.
"""

from __future__ import annotations  # The Python that macOS ships is 3.9.

import os
import pty
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent
EMAIL = "tester@example.com"
TOOL_PATH = f"{Path(sys.executable).parent}:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
HAS_GPG = shutil.which("gpg", path=TOOL_PATH) is not None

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


RC_FILES = (".bashrc", ".zshenv", ".zshrc")

# What Kiro CLI does to an rc file, without the parts that need Kiro.
PRE_LINES = "# An app pre block. Keep at the top of this file.\nexport APP_PRE=yes\n"
POST_LINES = (
    "# An app post block. Keep at the bottom of this file.\n"
    "export APP_POST=$DOTFILES_DIR\n\n# Added by another app\nexport LAST=yes"
)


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
            # The Python that macOS ships keeps its cache in the home folder.
            "PYTHONDONTWRITEBYTECODE": "1",
        }

    def close(self) -> None:
        # The shell files start a GPG agent for this home.
        if HAS_GPG:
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
            raise AssertionError(f"{command} exited {result.returncode}: {result.stdout}")
        return result.stdout

    def install(self, *flags: str, answers: str = "", cwd: Path | None = None) -> str:
        return self.run(
            sys.executable, str(self.repo / "install"), *flags, answers=answers, cwd=cwd
        )

    def uninstall(self) -> str:
        return self.run(sys.executable, str(self.repo / "uninstall"), answers="y\n")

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

    def test_older_backup_is_kept(self) -> None:
        (self.home / ".vimrc.backup").write_text("first\n")
        (self.home / ".vimrc").write_text("second\n")
        self.machine.install("--symlinks", answers="1\n")
        contents = {path.read_text() for path in self.home.glob(".vimrc.backup*")}
        self.assertEqual(contents, {"first\n", "second\n"})

    def test_install_from_another_folder(self) -> None:
        self.machine.install("--symlinks", answers="1\n", cwd=self.home)
        self.assertTrue((self.home / ".zshrc").exists(), ".zshrc is a dead link")

    def test_link_to_something_else_is_reported_and_kept(self) -> None:
        (self.home / "other").write_text("mine\n")
        (self.home / ".vimrc").symlink_to(self.home / "other")
        with self.assertRaisesRegex(AssertionError, r"(?s)exited 1.*outside this repo"):
            self.machine.install("--symlinks", answers="1\n")
        self.assertEqual((self.home / ".vimrc").read_text(), "mine\n")
        self.assertTrue((self.home / ".zshrc").exists(), "one problem stopped the other links")

    def test_rc_files_that_were_there_keep_their_lines(self) -> None:
        for name in RC_FILES:
            (self.home / name).write_text(PRE_LINES + POST_LINES)
            (self.home / name).chmod(0o640)
        self.machine.install("--zsh", "--symlinks", answers="1\n")
        for name in RC_FILES:
            text = (self.home / name).read_text()
            middle = text[len(PRE_LINES) : -len(POST_LINES)]
            self.assertEqual(text, PRE_LINES + middle + POST_LINES)
            self.assertRegex(middle, rf"\Aexport DOTFILES_DIR=.*{name}\"\n\Z")
            self.assertEqual((self.home / name).stat().st_mode & 0o777, 0o640)
        self.assertEqual(list(self.home.glob(".*.backup*")), [])
        self.assert_shells_work()
        for shell in ("zsh", "bash"):
            output, _ = self.machine.terminal(shell, 'echo "$APP_PRE $APP_POST $LAST"')
            self.assertIn(f"yes {self.repo} yes", output)

    def test_rc_file_without_a_last_newline(self) -> None:
        (self.home / ".zshrc").write_bytes(b"# caf\xe9 not UTF-8\r\nalias mine=ls")
        self.machine.install("--symlinks", answers="1\n")
        content = (self.home / ".zshrc").read_bytes()
        self.assertTrue(content.startswith(b"# caf\xe9 not UTF-8\r\nalias mine=ls\nexport DOT"))

    def test_rc_link_to_something_else_is_kept(self) -> None:
        (self.home / "other").write_text("# mine\n")
        (self.home / ".zshrc").symlink_to(self.home / "other")
        with self.assertRaisesRegex(AssertionError, r"(?s)exited 1.*outside this repo"):
            self.machine.install("--symlinks", answers="1\n")
        self.assertTrue((self.home / ".zshrc").is_symlink())
        self.assertEqual((self.home / "other").read_text(), "# mine\n")

    def test_repo_in_another_folder(self) -> None:
        """The shells work wherever the repo is, and after it moves."""
        self.machine.install("--zsh", "--symlinks", answers="1\n")
        for folder in ("my code/dot files", "elsewhere"):
            moved = self.home / folder
            moved.parent.mkdir(exist_ok=True)
            self.repo = self.machine.repo = self.machine.repo.rename(moved)
            self.machine.install("--symlinks", answers="1\n")
            self.assertEqual((self.home / ".zshrc").read_text().count("source"), 1)
            self.assert_shells_work()

    def test_own_programs_in_bin_are_kept(self) -> None:
        folder = self.home / "bin"
        folder.mkdir()
        (folder / "mine").write_text("mine\n")
        (folder / "getVideo").write_text("also mine\n")
        with self.assertRaisesRegex(
            AssertionError, r"(?s)exited 1.*getVideo is not from this repo"
        ):
            self.machine.install("--symlinks", answers="1\n")
        self.assertEqual((folder / "mine").read_text(), "mine\n")
        self.assertEqual((folder / "getVideo").read_text(), "also mine\n")
        self.assertTrue((folder / "repoUpsert").samefile(self.repo / "bin/repoUpsert"))

        self.machine.uninstall()
        self.assertEqual({path.name for path in folder.iterdir()}, {"mine", "getVideo"})

    def test_bin_link_to_something_else_is_kept(self) -> None:
        (self.home / "other").mkdir()
        (self.home / "bin").symlink_to(self.home / "other")
        with self.assertRaisesRegex(AssertionError, r"(?s)exited 1.*not a local folder"):
            self.machine.install("--symlinks", answers="1\n")
        self.assertTrue((self.home / "bin").is_symlink())
        self.assertEqual(list((self.home / "other").iterdir()), [])


class Signing(InstallTest):
    """GPG is optional. Commits must work with and without it."""

    def install_git(self) -> str:
        return self.machine.install("--gpg", "--git", answers=f"{EMAIL}\n")

    def create_key(self, expires: str, email: str = EMAIL) -> None:
        (self.home / ".gnupg").mkdir(mode=0o700, exist_ok=True)
        options = ["--batch", "--pinentry-mode", "loopback", "--passphrase", ""]
        self.machine.run("gpg", *options, "--quick-generate-key", email, "default", "sign", expires)

    def commit(self) -> str:
        """Make a commit and return its signature state: G is good, N is none."""
        project = self.home / "project"
        self.machine.run("git", "init", str(project))
        self.machine.run("git", "commit", "--allow-empty", "-m", "test", cwd=project)
        return self.machine.run("git", "log", "-1", "--format=%G?", cwd=project).strip()[-1]

    @unittest.skipIf(HAS_GPG, "needs a machine without GPG")
    def test_without_gpg(self) -> None:
        output = self.install_git()
        self.assertIn("GPG is not installed", output)
        self.assertIn("commits will not be signed", output)
        self.assertFalse((self.home / ".gnupg").exists())
        self.assertEqual(self.commit(), "N")

    @unittest.skipUnless(HAS_GPG, "needs GPG")
    def test_without_a_key(self) -> None:
        self.assertIn("commits will not be signed", self.install_git())
        self.assertEqual(self.commit(), "N")

    @unittest.skipUnless(HAS_GPG, "needs GPG")
    def test_with_an_expired_key(self) -> None:
        self.create_key("seconds=1")
        time.sleep(2)
        self.assertIn("commits will not be signed", self.install_git())
        self.assertEqual(self.commit(), "N")

    @unittest.skipUnless(HAS_GPG, "needs GPG")
    def test_with_a_key_for_a_similar_email(self) -> None:
        self.create_key("never", email=f"other-{EMAIL}")
        self.assertIn("commits will not be signed", self.install_git())
        self.assertEqual(self.commit(), "N")

    @unittest.skipUnless(HAS_GPG, "needs GPG")
    def test_with_a_key(self) -> None:
        self.create_key("never")
        self.assertIn("commits will be signed", self.install_git())
        self.assertIn(self.commit(), {"G", "U"})

    @unittest.skipUnless(HAS_GPG, "needs GPG")
    def test_own_gpg_settings_are_kept(self) -> None:
        folder = self.home / ".gnupg"
        folder.mkdir(mode=0o700)
        (folder / "gpg.conf").write_text("# mine\n")
        (folder / "gpg-agent.conf").write_text("pinentry-program /my/pinentry\n")
        self.machine.install("--gpg")
        self.machine.install("--gpg")
        self.assertEqual((folder / "gpg.conf").read_text(), "# mine\nuse-agent\n")
        self.assertEqual((folder / "gpg-agent.conf").read_text(), "pinentry-program /my/pinentry\n")


class Repeat(InstallTest):
    """install can run again at any time. It asks only about what is missing or different."""

    def git(self, *arguments: str) -> str:
        return self.machine.run("git", "config", "--global", *arguments).strip()

    def test_second_full_install_asks_and_changes_nothing(self) -> None:
        self.machine.install(answers=f"1\n{EMAIL}\n")
        names = (*RC_FILES, ".gitconfig", ".p10k.zsh", ".vimrc", "bin/getVideo")

        def state() -> dict[str, tuple[bytes, str]]:
            files = {name: self.home / name for name in names}
            return {name: (p.read_bytes(), os.path.realpath(p)) for name, p in files.items()}

        before = state()
        self.machine.install()  # Without answers, a question fails the run.
        self.assertEqual(state(), before)
        self.assertEqual(list(self.home.glob(".*.backup*")), [])

    def test_own_prompt_config_is_kept(self) -> None:
        (self.home / ".p10k.zsh").write_text("# mine\n")
        self.machine.install("--symlinks")
        self.assertEqual((self.home / ".p10k.zsh").read_text(), "# mine\n")

    def test_own_git_settings(self) -> None:
        for answer, editor in (("n", "nano"), ("y", "vim")):
            with self.subTest(answer=answer):
                (self.home / ".gitconfig").write_text(
                    "[core]\n\teditor = nano\n\tpager = less\n[include]\n\tpath = ~/mine\n"
                    f"[user]\n\temail = {EMAIL}\n"
                )
                output = self.machine.install("--git", answers=f"{answer}\n")
                self.assertIn("core.editor: nano (repo: vim)", output)
                self.assertEqual(self.git("core.editor"), editor)
                self.assertEqual(self.git("core.pager"), "less")
                self.assertEqual(self.git("pull.rebase"), "true")
                includes = self.git("--get-all", "include.path").splitlines()
                self.assertEqual(includes, ["~/mine", f"{self.repo}/config/gitconfig.aliases"])
                self.assert_git_works()

    def test_git_config_link_is_reported_and_kept(self) -> None:
        (self.home / "other").write_text("[user]\n\tname = mine\n")
        (self.home / ".gitconfig").symlink_to(self.home / "other")
        with self.assertRaisesRegex(AssertionError, r"(?s)exited 1.*is a link to"):
            self.machine.install("--git")
        self.assertEqual((self.home / "other").read_text(), "[user]\n\tname = mine\n")

    def test_signing_choice_is_kept(self) -> None:
        for choice, warns in (("false", False), ("true", True)):
            with self.subTest(choice=choice):
                (self.home / ".gitconfig").write_text(
                    f"[user]\n\temail = {EMAIL}\n[commit]\n\tgpgsign = {choice}\n"
                )
                output = self.machine.install("--git")
                self.assertEqual(self.git("commit.gpgsign"), choice)
                self.assertEqual("they will fail" in output, warns)


class ExistingMachine(InstallTest):
    def setUp(self) -> None:
        super().setUp()
        self.machine.set_up_like_before()

    def test_reinstall_keeps_everything_working(self) -> None:
        before = snapshot(self.repo)
        gitconfig = (self.home / ".gitconfig").read_text()
        output = self.machine.install()
        self.assertNotIn("failed", output.lower())
        after = (self.home / ".gitconfig").read_text().splitlines()
        self.assertEqual([line for line in gitconfig.splitlines() if line not in after], [])
        self.assert_git_works()
        self.assert_shells_work()
        self.assertEqual(snapshot(self.repo), before, "the install changed the repo")
        self.assertEqual(list(self.home.glob(".*.backup*")), [])
        for name in RC_FILES:
            self.assertFalse((self.home / name).is_symlink(), f"{name} is still a link")

    def test_second_reinstall_changes_nothing(self) -> None:
        self.machine.install("--symlinks")

        def written() -> dict[str, tuple[int, int]]:
            stats = {name: (self.home / name).stat() for name in RC_FILES}
            return {name: (stat.st_ino, stat.st_mtime_ns) for name, stat in stats.items()}

        before = written()
        self.machine.install("--symlinks")
        self.assertEqual(written(), before)

    def test_dead_link_is_repaired(self) -> None:
        link = self.home / ".vimrc"
        link.unlink()
        link.symlink_to(self.repo / "config/moved/.vimrc")
        self.machine.install("--symlinks")
        self.assertTrue(link.exists(), ".vimrc is still a dead link")

    def test_bin_becomes_a_local_folder(self) -> None:
        before = snapshot(self.repo)
        self.machine.install("--symlinks")
        folder = self.home / "bin"
        self.assertFalse(folder.is_symlink())
        scripts = {path.name for path in (self.repo / "bin").iterdir()}
        self.assertEqual({path.name for path in folder.iterdir()}, scripts)
        self.assertIn("usage", self.machine.run(str(folder / "repoUpsert"), "--help"))

        (folder / "new-program").write_text("from an app\n")
        self.assertEqual(snapshot(self.repo), before)

    def test_links_follow_the_scripts(self) -> None:
        self.machine.install("--symlinks")
        folder = self.home / "bin"
        (folder / "dead").symlink_to(self.home / "not-ours")
        (self.repo / "bin/getVideo").rename(self.repo / "bin/fetchVideo")
        self.machine.install("--symlinks")
        self.assertFalse(os.path.lexists(folder / "getVideo"))
        self.assertTrue((folder / "fetchVideo").exists())
        self.assertTrue((folder / "dead").is_symlink(), "a link that is not ours was removed")

    def test_app_lines_stay_out_of_the_repo(self) -> None:
        self.machine.install("--symlinks")
        before = snapshot(self.repo)
        for name in RC_FILES:
            with (self.home / name).open("a") as file:
                file.write("# added by an app\n")
        self.assertEqual(snapshot(self.repo), before)


class Uninstall(InstallTest):
    def test_an_option_removes_nothing(self) -> None:
        self.machine.set_up_like_before()
        before = snapshot(self.home), sorted(os.listdir(self.home))
        for option, code in (("-h", 0), ("--dry-run", 2)):
            with self.subTest(option=option):
                result = subprocess.run(
                    [sys.executable, str(self.repo / "uninstall"), option],
                    env=self.machine.env,
                    capture_output=True,
                )
                self.assertEqual(result.returncode, code)
                self.assertEqual((snapshot(self.home), sorted(os.listdir(self.home))), before)

    def test_without_a_yes_nothing_is_removed(self) -> None:
        self.machine.set_up_like_before()
        before = snapshot(self.home), sorted(os.listdir(self.home))
        for answer in ("n\n", "", "\n"):
            with self.subTest(answer=answer):
                result = subprocess.run(
                    [sys.executable, str(self.repo / "uninstall")],
                    input=answer,
                    env=self.machine.env,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(result.returncode, 1)
                self.assertIn("Nothing was changed", result.stdout)
                self.assertEqual((snapshot(self.home), sorted(os.listdir(self.home))), before)

    def test_links_are_removed_and_the_repo_is_kept(self) -> None:
        self.machine.set_up_like_before()
        before = snapshot(self.repo)
        self.machine.uninstall()
        for name in EXISTING_LINKS:
            self.assertFalse(os.path.lexists(self.home / name), f"{name} is still there")
        self.assertEqual(snapshot(self.repo), before)

    def test_local_rc_files_are_removed(self) -> None:
        self.machine.install("--symlinks", answers="1\n")
        self.machine.uninstall()
        for name in (*RC_FILES, "bin"):
            self.assertFalse(os.path.lexists(self.home / name), f"{name} is still there")

    def test_app_lines_are_kept(self) -> None:
        for name in RC_FILES:
            (self.home / name).write_text(PRE_LINES + POST_LINES)
        self.machine.install("--symlinks", answers="1\n")
        self.machine.uninstall()
        for name in RC_FILES:
            self.assertEqual((self.home / name).read_text(), PRE_LINES + POST_LINES)

    def test_links_to_something_else_are_kept(self) -> None:
        (self.home / "other").write_text("mine\n")
        (self.home / ".vimrc").symlink_to(self.home / "other")
        self.machine.uninstall()
        self.assertEqual((self.home / ".vimrc").read_text(), "mine\n")

    def test_backups_are_restored(self) -> None:
        (self.home / ".vimrc").write_text("mine\n")
        self.machine.install("--symlinks", answers="1\n")
        self.machine.uninstall()
        self.assertEqual((self.home / ".vimrc").read_text(), "mine\n")

    def test_other_git_settings_are_kept(self) -> None:
        self.machine.set_up_like_before()
        self.machine.uninstall()
        gitconfig = (self.home / ".gitconfig").read_text()
        self.assertIn("kept = yes", gitconfig)
        self.assertIn(EMAIL, gitconfig)
        self.assertNotIn("gitconfig.aliases", gitconfig)

    def test_linked_oh_my_zsh_is_kept(self) -> None:
        (self.home / "other").mkdir()
        (self.home / ".oh-my-zsh").symlink_to(self.home / "other")
        self.machine.uninstall()
        self.assertTrue((self.home / ".oh-my-zsh").exists())


class ShellFiles(InstallTest):
    def setUp(self) -> None:
        super().setUp()
        self.machine.set_up_like_before()

    def test_scripts_start_without_errors(self) -> None:
        self.assertEqual(self.machine.run("zsh", "-c", "echo ok"), "ok\n")

    def test_scripts_can_be_traced(self) -> None:
        self.assertIn("> echo ok", self.machine.run("zsh", "-x", "-c", "echo ok"))

    def test_history_settings_stay_in_zsh(self) -> None:
        self.machine.install("--zsh", "--symlinks")
        output, errors = self.machine.terminal(
            "zsh",
            'echo "zsh=$HISTFILE $SAVEHIST"; [[ -o hist_ignore_all_dups && -o monitor ]] && echo set;'
            "bash -i -c 'echo \"bash=$HISTFILE\"'",
        )
        self.assertEqual(errors, "")
        self.assertIn(f"zsh={self.home}/.zsh_history 10000", output)
        self.assertIn("set", output.split())
        self.assertIn(f"bash={self.home}/.bash_history", output)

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

    def test_work_settings_load_in_bash(self) -> None:
        self.assertIn("work=loaded", self.work_setting("bash"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
