#!/usr/bin/env python3
"""
Tests bin/repoUpsert without touching GitHub or GitLab: gh and glab are fakes, and git sends the
real addresses to local repositories.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "bin/repoUpsert"
GITHUB = "git@github.com:weirdion/project.git"
GITLAB = "git@gitlab.com:weirdion/project.git"


class RepoUpsert(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.project = self.home / "project"
        self.project.mkdir()

        tools = self.home / "tools"
        tools.mkdir()
        for name in ("gh", "glab"):
            # "repo view" succeeds, so both repositories exist already.
            (tools / name).write_text(f'#!/bin/sh\necho "{name} $*" >> "$HOME/calls"\n')
            (tools / name).chmod(0o755)
        (self.home / ".gitconfig").write_text("[user]\n\tname = Test\n\temail = test@example.com\n")
        for host in ("github", "gitlab"):
            subprocess.run(
                ["git", "init", "--quiet", "--bare", str(self.home / f"{host}.git")], check=True
            )
        self.env = {
            "HOME": str(self.home),
            "PATH": f"{tools}:{Path(sys.executable).parent}:{os.environ['PATH']}",
            "GIT_CONFIG_NOSYSTEM": "1",
        }

    def run_in_project(self, *command: str) -> str:
        result = subprocess.run(
            command, cwd=self.project, env=self.env, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def upsert(self, *options: str) -> str:
        return self.run_in_project(sys.executable, str(SCRIPT), "--yes", *options)

    def git(self, *arguments: str) -> str:
        return self.run_in_project("git", *arguments)

    def push_urls(self) -> list[str]:
        return self.git("config", "--get-all", "remote.origin.pushurl").split()

    def assert_push_reaches_both(self) -> None:
        self.git("commit", "--quiet", "--allow-empty", "--message", "test")
        # Only for the push: git also shows the replaced address when a script asks for the URL.
        replace = []
        for host in ("github", "gitlab"):
            address = f"git@{host}.com:weirdion/project.git"
            replace += ["-c", f"url.{self.home}/{host}.git.insteadOf={address}"]
        self.git(*replace, "push", "--quiet", "origin", "HEAD:refs/heads/main")
        for host in ("github", "gitlab"):
            with self.subTest(host=host):
                self.assertEqual(
                    self.git("--git-dir", str(self.home / f"{host}.git"), "rev-parse", "main"),
                    self.git("rev-parse", "HEAD"),
                )

    def test_new_project(self) -> None:
        self.upsert()
        self.assertEqual(self.git("config", "remote.origin.url").strip(), GITLAB)
        self.assertEqual(self.push_urls(), [GITLAB, GITHUB])
        self.assert_push_reaches_both()

    def test_new_project_that_fetches_from_github(self) -> None:
        self.upsert("--fetch-preference", "github")
        self.assertEqual(self.git("config", "remote.origin.url").strip(), GITHUB)
        self.assertEqual(self.push_urls(), [GITHUB, GITLAB])
        self.assert_push_reaches_both()

    def test_clone_without_push_urls(self) -> None:
        for url in (GITLAB, GITHUB):
            with self.subTest(url=url):
                self.git("init", "--quiet")
                self.git("config", "--replace-all", "remote.origin.url", url)
                subprocess.run(
                    ["git", "config", "--unset-all", "remote.origin.pushurl"], cwd=self.project
                )
                self.upsert()
                self.assertEqual(self.push_urls(), [GITLAB, GITHUB])
                self.assert_push_reaches_both()

    def test_remote_that_pushes_to_one_forge(self) -> None:
        self.git("init", "--quiet")
        self.git("remote", "add", "origin", GITLAB)
        self.git("remote", "set-url", "--add", "--push", "origin", GITHUB)
        self.upsert()
        self.assertEqual(self.push_urls(), [GITHUB, GITLAB])
        self.assert_push_reaches_both()

    def test_second_run_changes_nothing(self) -> None:
        self.upsert()
        before = (self.project / ".git/config").read_text()
        self.assertIn("Nothing to do", self.upsert())
        self.assertEqual((self.project / ".git/config").read_text(), before)

    def test_existing_repositories_are_not_created(self) -> None:
        self.upsert()
        self.assertNotIn("create", (self.home / "calls").read_text())


if __name__ == "__main__":
    unittest.main(verbosity=2)
