# Decisions

Settled choices, with date and reason. Append-only: an entry stands until a later dated entry
revises it.

---

## 2026-12-13: Remove Amazon Q

**Decision:** The Amazon Q shell blocks are removed and do not come back. Kiro CLI replaced it.

**Why:** the blocks called `q`, which is now a Kiro shim that prints a warning on every call.

## 2026-12-13: Keep the stack while the repo is reorganized

**Decision:** oh-my-zsh, Powerlevel10k and the Python `install` stay during the reorganization.
Whether to replace them is a separate item in [backlog.md](backlog.md).

**Why:** changing the layout and the tools together would hide which change broke a shell.

## 2026-12-13: Agent context lives in `.agents/`

**Decision:** One agent context, with `CLAUDE.md` as a thin pointer. The backlog lives here, not in
forge issues.

**Why:** the repo is small and its parts are coupled through `install`. A backlog next to the code
is read at boot, and issues were not.

## 2025-11-15: GitLab is primary, GitHub is the mirror

**Decision:** GitLab is the source of truth. `origin` fetches from GitLab and pushes to both
forges. A commit that exists only on GitHub is drift. The operator confirmed this on 2026-12-13.

**Why:** GitLab is the platform in daily use. GitHub is kept for visibility.
