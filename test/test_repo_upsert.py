#!/usr/bin/env python3
"""
Tests bin/repoUpsert without touching GitHub or GitLab: gh and glab are fakes (fake_forge.py), and
git sends the real addresses to local repositories.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

TESTS = Path(__file__).resolve().parent
SCRIPT = TESTS.parent / "bin/repoUpsert"
GITHUB = "git@github.com:weirdion/project.git"
GITLAB = "git@gitlab.com:weirdion/project.git"
GH = "repos/weirdion/project"
GL = "projects/weirdion%2Fproject"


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
            (tools / name).symlink_to(TESTS / "fake_forge.py")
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

    # Helpers

    def run_script(self, *options: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *options],
            cwd=self.project,
            env=self.env,
            capture_output=True,
            text=True,
        )

    def upsert(self, *options: str) -> str:
        result = self.run_script("--yes", *options)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def git(self, *arguments: str) -> str:
        result = subprocess.run(
            ["git", *arguments], cwd=self.project, env=self.env, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def push_urls(self) -> list:
        result = subprocess.run(
            ["git", "config", "--get-all", "remote.origin.pushurl"],
            cwd=self.project,
            env=self.env,
            capture_output=True,
            text=True,
        )
        return result.stdout.split()

    def state(self) -> dict:
        path = self.home / "forge.json"
        return json.loads(path.read_text()) if path.exists() else {}

    def set_state(self, path: str, value: Any) -> None:
        state = self.state()
        state[path] = value
        (self.home / "forge.json").write_text(json.dumps(state))

    def calls(self, tool: str) -> list:
        path = self.home / "calls"
        lines = path.read_text().splitlines() if path.exists() else []
        return [line for line in lines if line.startswith(f"{tool} ")]

    def fail_calls(self, tool: str, pattern: str, message: str) -> None:
        """Makes the tool fail with message for calls that match the shell pattern, and pass the
        rest to the fake. The fake is reached through a link with the tool's name, because it tells
        the forges apart by its name."""
        real = self.home / "real"
        real.mkdir(exist_ok=True)
        (real / tool).symlink_to(TESTS / "fake_forge.py")
        (self.home / "tools" / tool).unlink()
        (self.home / "tools" / tool).write_text(
            "#!/bin/sh\n"
            f'case "$*" in {pattern}) echo "{message}" >&2; exit 1;; esac\n'
            f'exec "{real / tool}" "$@"\n'
        )
        (self.home / "tools" / tool).chmod(0o755)

    def ruleset_names(self) -> list:
        return [ruleset["name"] for ruleset in self.state()[f"{GH}/rulesets"]]

    def assert_push_reaches(self, *hosts: str) -> None:
        self.git("commit", "--quiet", "--allow-empty", "--message", "test")
        # Only for the push: git also shows the replaced address when a script asks for the URL.
        replace = []
        for host in ("github", "gitlab"):
            address = f"git@{host}.com:weirdion/project.git"
            replace += ["-c", f"url.{self.home}/{host}.git.insteadOf={address}"]
        self.git(*replace, "push", "--quiet", "origin", "HEAD:refs/heads/main")
        head = self.git("rev-parse", "HEAD")
        for host in ("github", "gitlab"):
            with self.subTest(host=host):
                pushed = subprocess.run(
                    ["git", "--git-dir", str(self.home / f"{host}.git"), "rev-parse", "main"],
                    capture_output=True,
                    text=True,
                ).stdout
                self.assertEqual(pushed == head, host in hosts)

    # A new project

    def test_new_project_is_primary_on_github(self) -> None:
        self.upsert()
        self.assertEqual(self.git("config", "remote.origin.url").strip(), GITHUB)
        self.assertEqual(self.push_urls(), [])
        self.assert_push_reaches("github")

    def test_github_primary_gets_the_defaults(self) -> None:
        self.upsert()
        state = self.state()
        repo = state[GH]
        self.assertFalse(repo["has_wiki"])
        self.assertFalse(repo["has_projects"])
        self.assertTrue(repo["delete_branch_on_merge"])
        self.assertIsNone(repo["description"])
        self.assertEqual(
            state[f"{GH}/actions/permissions/workflow"],
            {"default_workflow_permissions": "read", "can_approve_pull_request_reviews": False},
        )
        self.assertEqual(self.ruleset_names(), ["main cannot be rewritten or deleted"])
        ruleset = state[f"{GH}/rulesets/1"]
        self.assertEqual(ruleset["conditions"]["ref_name"]["include"], ["refs/heads/main"])
        self.assertEqual(
            sorted(r["type"] for r in ruleset["rules"]), ["deletion", "non_fast_forward"]
        )
        self.assertIn(f"{GH}/vulnerability-alerts", state)
        self.assertTrue(state[f"{GH}/automated-security-fixes"]["enabled"])
        self.assertTrue(state[f"{GH}/actions/permissions"]["enabled"])
        # Private: GitHub offers no secret scanning for private repos on a personal account.
        self.assertEqual(repo["security_and_analysis"]["secret_scanning"]["status"], "disabled")

    def test_public_repo_gets_secret_scanning(self) -> None:
        self.upsert("--visibility", "public")
        analysis = self.state()[GH]["security_and_analysis"]
        for feature in ("secret_scanning", "secret_scanning_push_protection"):
            with self.subTest(feature=feature):
                self.assertEqual(analysis[feature]["status"], "enabled")

    def test_gitlab_warm_copy(self) -> None:
        self.upsert()
        state = self.state()
        self.assertEqual(state[GL]["builds_access_level"], "disabled")
        self.assertEqual(
            state[GL]["description"], "Warm copy of https://github.com/weirdion/project"
        )
        self.assertFalse(state[f"{GL}/protected_branches/main"]["allow_force_push"])

    def test_gitlab_primary_that_pushes_to_both(self) -> None:
        self.upsert("--primary", "gitlab", "--push-both")
        self.assertEqual(self.git("config", "remote.origin.url").strip(), GITLAB)
        self.assertEqual(self.push_urls(), [GITLAB, GITHUB])
        self.assert_push_reaches("github", "gitlab")
        state = self.state()
        self.assertFalse(state[f"{GH}/actions/permissions"]["enabled"])
        self.assertNotIn(f"{GH}/vulnerability-alerts", state)
        self.assertEqual(
            state[GH]["description"], "Warm copy of https://gitlab.com/weirdion/project"
        )
        self.assertEqual(state[GL]["builds_access_level"], "enabled")

    def test_no_warm_copy_leaves_the_other_forge_alone(self) -> None:
        self.upsert("--no-warm-copy")
        self.assertEqual(self.calls("glab"), [])

    # Running again

    def test_second_run_changes_nothing(self) -> None:
        self.upsert()
        state = self.state()
        config = (self.project / ".git/config").read_text()
        self.assertIn("Nothing to do", self.upsert())
        self.assertEqual(self.state(), state)
        self.assertEqual((self.project / ".git/config").read_text(), config)

    def test_check_changes_nothing(self) -> None:
        result = self.run_script("--check")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("Create weirdion/project", result.stdout)
        self.assertEqual(self.state(), {})
        self.assertFalse((self.project / ".git").exists())
        self.upsert()
        self.assertEqual(self.run_script("--check").returncode, 0)

    def test_check_reports_a_changed_setting(self) -> None:
        self.upsert()
        self.set_state(
            f"{GH}/actions/permissions/workflow", {"default_workflow_permissions": "write"}
        )
        result = self.run_script("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Make the Actions token read-only", result.stdout)
        self.upsert()
        self.assertEqual(self.run_script("--check").returncode, 0)

    def test_changed_ruleset_is_reset(self) -> None:
        self.upsert()
        ruleset = self.state()[f"{GH}/rulesets/1"]
        ruleset["rules"] = [{"type": "deletion"}]
        self.set_state(f"{GH}/rulesets/1", ruleset)
        self.assertIn("Reset the ruleset", self.upsert())
        self.assertEqual(self.ruleset_names(), ["main cannot be rewritten or deleted"])
        rules = self.state()[f"{GH}/rulesets/1"]["rules"]
        self.assertEqual(sorted(r["type"] for r in rules), ["deletion", "non_fast_forward"])

    def test_release_tags_are_protected_once_they_exist(self) -> None:
        self.upsert()
        self.assertNotIn(f"{GL}/protected_tags/v%2A", self.state())
        self.set_state(f"{GH}/git/matching-refs/tags/v", [{"ref": "refs/tags/v1.0.0"}])
        self.set_state(f"{GL}/repository/tags?search=%5Ev", [{"name": "v1.0.0"}])
        self.upsert()
        self.assertEqual(
            self.ruleset_names(),
            ["main cannot be rewritten or deleted", "Release tags cannot change"],
        )
        self.assertEqual(self.state()[f"{GL}/protected_tags/v%2A"]["name"], "v*")

    # What the script leaves alone

    def test_primary_secrets_and_environments_are_never_read(self) -> None:
        self.upsert()
        self.upsert()
        for call in self.calls("gh"):
            for word in ("secrets", "variables", "environments", "/keys"):
                with self.subTest(call=call, word=word):
                    self.assertNotIn(word, call)
        self.assertTrue(any("variables" in call for call in self.calls("glab")))

    def test_gitlab_primary_variables_and_tokens_are_never_read(self) -> None:
        self.upsert("--primary", "gitlab")
        self.upsert("--primary", "gitlab")
        for call in self.calls("glab"):
            for word in ("variables", "deploy_keys", "access_tokens"):
                with self.subTest(call=call, word=word):
                    self.assertNotIn(word, call)
        self.assertTrue(any("secrets" in call for call in self.calls("gh")))

    def test_changed_release_tag_protection_is_reported_and_kept(self) -> None:
        self.upsert()
        self.set_state(f"{GL}/repository/tags?search=%5Ev", [{"name": "v1.0.0"}])
        self.upsert()
        protection = self.state()[f"{GL}/protected_tags/v%2A"]
        protection["create_access_levels"] = [{"access_level": 30}]
        self.set_state(f"{GL}/protected_tags/v%2A", protection)
        result = self.run_script("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("'v*' can be created by more than Maintainers", result.stdout)
        self.assertEqual(self.run_script("--yes").returncode, 1)
        self.assertEqual(self.state()[f"{GL}/protected_tags/v%2A"], protection)

    def test_warm_copy_secrets_are_reported_and_kept(self) -> None:
        self.upsert()
        # A copy that still has CI on, so its variables can be read: the run that turns CI off.
        self.set_state(f"{GL}/variables", [{"key": "TOKEN"}])
        project = self.state()[GL]
        project["builds_access_level"] = "enabled"
        self.set_state(GL, project)
        result = self.run_script("--yes")
        self.assertEqual(result.returncode, 1)
        self.assertIn("GitLab: the warm copy has 1 CI/CD variables", result.stdout)
        self.assertEqual(self.state()[f"{GL}/variables"], [{"key": "TOKEN"}])
        self.assertFalse(any("DELETE" in call for call in self.calls("glab")))

    def test_warm_copy_with_ci_off_is_clean(self) -> None:
        self.upsert()
        # As on GitLab: with CI off, the variables answer 403.
        self.fail_calls("glab", "*/variables*", "glab: 403 Forbidden (HTTP 403)")
        result = self.run_script("--check")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_visibility_difference_is_reported(self) -> None:
        self.upsert()
        project = self.state()[GL]
        project["visibility"] = "public"
        self.set_state(GL, project)
        result = self.run_script("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Visibility differs", result.stdout)
        self.assertEqual(self.state()[GL]["visibility"], "public")

    def test_new_warm_copy_gets_the_primary_visibility(self) -> None:
        self.upsert("--no-warm-copy", "--visibility", "public")
        self.upsert()
        self.assertEqual(self.state()[GL]["visibility"], "public")

    def test_failed_create_is_reported_and_the_rest_still_runs(self) -> None:
        self.fail_calls("glab", "'repo create '*", "no permission")
        result = self.run_script("--yes")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Failed: GitLab: Create weirdion/project", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.git("config", "remote.origin.url").strip(), GITHUB)
        self.assertIn(GH, self.state())

    def test_an_unreachable_forge_is_not_a_missing_repository(self) -> None:
        self.upsert()
        (self.home / "tools/gh").unlink()
        (self.home / "tools/gh").write_text(
            "#!/bin/sh\necho 'Post \"https://api.github.com/graphql\": tls: failed' >&2\nexit 1\n"
        )
        (self.home / "tools/gh").chmod(0o755)
        result = self.run_script("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("GitHub: could not read the repository", result.stdout)
        self.assertNotIn("Create", result.stdout)
        # Nothing to change, so a run without --check makes no call to create it either.
        self.assertEqual(self.run_script("--yes").returncode, 1)

    def test_a_write_that_answers_404_fails(self) -> None:
        self.upsert()
        self.set_state(
            f"{GH}/actions/permissions/workflow", {"default_workflow_permissions": "write"}
        )
        self.fail_calls("gh", "*'--method PUT'*", "gh: Not Found (HTTP 404)")
        result = self.run_script("--yes")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Failed: GitHub: Make the Actions token read-only", result.stderr)
        self.assertNotIn("Done.", result.stdout)

    def test_ruleset_with_a_bypass_is_reset(self) -> None:
        self.upsert()
        ruleset = self.state()[f"{GH}/rulesets/1"]
        ruleset["bypass_actors"] = [{"actor_id": 1, "actor_type": "RepositoryRole"}]
        self.set_state(f"{GH}/rulesets/1", ruleset)
        self.assertIn("Reset the ruleset", self.upsert())
        self.assertEqual(self.state()[f"{GH}/rulesets/1"]["bypass_actors"], [])

    def test_ruleset_without_a_readable_bypass_list_is_reported(self) -> None:
        self.upsert()
        ruleset = self.state()[f"{GH}/rulesets/1"]
        del ruleset["bypass_actors"]
        self.set_state(f"{GH}/rulesets/1", ruleset)
        result = self.run_script("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("could not read who may bypass 'main cannot be rewritten", result.stdout)
        self.assertNotIn("Reset the ruleset", result.stdout)

    def test_ruleset_with_an_exclusion_is_reset(self) -> None:
        self.upsert()
        ruleset = self.state()[f"{GH}/rulesets/1"]
        ruleset["conditions"]["ref_name"]["exclude"] = ["refs/heads/main"]
        self.set_state(f"{GH}/rulesets/1", ruleset)
        self.assertIn("Reset the ruleset", self.upsert())
        self.assertEqual(self.state()[f"{GH}/rulesets/1"]["conditions"]["ref_name"]["exclude"], [])

    def test_wider_push_access_to_main_is_reported_and_kept(self) -> None:
        self.upsert()
        path = f"{GL}/protected_branches/main"
        protection = self.state()[path]
        self.assertEqual(protection["push_access_levels"], [{"access_level": 40}])
        wider = (
            [{"access_level": 30}],
            # A user, group or deploy key entry lets that one in, even at the Maintainer level.
            [{"access_level": 40}, {"access_level": 40, "user_id": 7}],
            [{"access_level": 40, "group_id": 3}],
            [{"access_level": None, "deploy_key_id": 9}],
        )
        for entries in wider:
            with self.subTest(entries=entries):
                protection["push_access_levels"] = entries
                self.set_state(path, protection)
                result = self.run_script("--check")
                self.assertEqual(result.returncode, 1)
                self.assertIn("GitLab: more than Maintainers may push to 'main'", result.stdout)
                self.assertEqual(self.run_script("--yes").returncode, 1)
                self.assertEqual(self.state()[path], protection)
        protection["push_access_levels"] = [{"access_level": 0}]
        self.set_state(path, protection)
        self.assertEqual(self.run_script("--check").returncode, 0)

    def test_unsafe_names_are_refused(self) -> None:
        for options in (["../x"], ["--", "-x"], ["--namespace", "a/b", "project"]):
            with self.subTest(options=options):
                result = self.run_script("--check", *options)
                self.assertEqual(result.returncode, 1)
                self.assertIn("is not a valid", result.stderr)
        self.assertEqual(self.calls("gh") + self.calls("glab"), [])

    def test_existing_repositories_are_not_created(self) -> None:
        self.upsert()
        log = self.home / "calls"
        before = len(log.read_text().splitlines())
        self.upsert()
        later = log.read_text().splitlines()[before:]
        self.assertTrue(later)
        self.assertFalse(any(" create " in call for call in later))

    # The local remote

    def test_clone_that_pushes_to_both_stops_without_push_both(self) -> None:
        self.git("init", "--quiet")
        self.git("remote", "add", "origin", GITHUB)
        self.git("remote", "set-url", "--add", "--push", "origin", GITHUB)
        self.git("remote", "set-url", "--add", "--push", "origin", GITLAB)
        self.upsert()
        self.assertEqual(self.push_urls(), [])
        self.assert_push_reaches("github")

    def test_clone_that_fetches_from_the_copy(self) -> None:
        self.git("init", "--quiet")
        self.git("remote", "add", "origin", GITLAB)
        self.upsert()
        self.assertEqual(self.git("config", "remote.origin.url").strip(), GITHUB)
        self.assert_push_reaches("github")


if __name__ == "__main__":
    unittest.main(verbosity=2)
