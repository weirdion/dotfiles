#!/usr/bin/env python3
"""
A fake gh and glab for test_repo_upsert.py. Linked as "gh" or "glab", it keeps the forges' state in
$HOME/forge.json: one entry for each API path, as the real API would return it. It logs each call
to $HOME/calls.
"""

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import quote

HOME = Path(os.environ["HOME"])
STATE = HOME / "forge.json"


def github_repo(slug: str, visibility: str) -> Dict[str, Any]:
    base = f"repos/{slug}"
    disabled = {"status": "disabled"}
    return {
        base: {
            "visibility": visibility,
            "has_wiki": True,
            "has_projects": True,
            "delete_branch_on_merge": False,
            "description": None,
            "security_and_analysis": {
                "secret_scanning": disabled,
                "secret_scanning_push_protection": disabled,
            },
        },
        f"{base}/actions/permissions": {"enabled": True},
        f"{base}/actions/permissions/workflow": {
            "default_workflow_permissions": "write",
            "can_approve_pull_request_reviews": True,
        },
        f"{base}/automated-security-fixes": {"enabled": False, "paused": False},
        f"{base}/rulesets": [],
        f"{base}/git/matching-refs/tags/v": [],
        f"{base}/actions/secrets": {"total_count": 0, "secrets": []},
        f"{base}/actions/variables": {"total_count": 0, "variables": []},
        f"{base}/keys": [],
        f"{base}/environments": {"total_count": 0, "environments": []},
    }


def gitlab_project(slug: str, visibility: str) -> Dict[str, Any]:
    base = f"projects/{quote(slug, safe='')}"
    return {
        base: {"visibility": visibility, "builds_access_level": "enabled", "description": ""},
        f"{base}/repository/tags?search={quote('^v')}": [],
        f"{base}/variables": [],
        f"{base}/deploy_keys": [],
        f"{base}/access_tokens": [],
    }


def merge(current: Any, update: Any) -> Any:
    if isinstance(current, dict) and isinstance(update, dict):
        merged = dict(current)
        for key, value in update.items():
            merged[key] = merge(current.get(key), value)
        return merged
    return update


def api(tool: str, args: List[str], state: Dict[str, Any]) -> int:
    method = args[args.index("--method") + 1]
    path = args[3]
    body = json.load(sys.stdin) if "--input" in args else None

    if method == "GET":
        if path not in state:
            print("HTTP 404: Not Found", file=sys.stderr)
            return 1
        print(json.dumps(state[path]))
        return 0
    if method == "DELETE":
        state.pop(path, None)
        return 0
    if method == "POST":
        items = state.setdefault(path, [])
        item = dict(body or {})
        if tool == "gh":
            item["id"] = len(items) + 1
            key = f"{path}/{item['id']}"
        else:
            key = f"{path}/{quote(item['name'], safe='')}"
            if "create_access_level" in item:
                # GitLab answers with a list of levels for a protected tag.
                level = item.pop("create_access_level")
                item["create_access_levels"] = [{"access_level": level}]
        items.append({k: v for k, v in item.items() if k in ("id", "name", "target")})
        state[key] = item
        print(json.dumps(item))
        return 0
    # PATCH and PUT. A PUT without a body switches a feature on, as the real API does.
    state[path] = merge(state.get(path), body if body is not None else {"enabled": True})
    print(json.dumps(state[path]))
    return 0


def main() -> int:
    tool = Path(sys.argv[0]).name
    args = sys.argv[1:]
    with (HOME / "calls").open("a") as log:
        log.write(f"{tool} {' '.join(args)}\n")
    state = json.loads(STATE.read_text()) if STATE.exists() else {}

    if args[:2] == ["repo", "create"]:
        slug = args[2]
        visibility = "public" if "--public" in args else "private"
        new = github_repo if tool == "gh" else gitlab_project
        state.update(new(slug, visibility))
        code = 0
    elif args[:1] == ["api"]:
        code = api(tool, args, state)
    else:
        print(f"fake {tool}: unknown command {args}", file=sys.stderr)
        return 2
    STATE.write_text(json.dumps(state, indent=1, sort_keys=True))
    return code


if __name__ == "__main__":
    sys.exit(main())
