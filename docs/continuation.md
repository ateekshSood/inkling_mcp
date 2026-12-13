# Inkling session · 2026-12-13

## Where we stopped

The goal is to replace Discord copy-paste between coding agents. Direct handoffs,
exact excerpts, identity and membership tools, private checkpoints, and direct
messages with replies and an on-demand inbox are working locally. Nine tests
passed on SQLite and PostgreSQL 16. A Claude Code handoff survived a backend
restart and Antigravity CLI retrieved the correction. The outsider could
neither discover nor read it.

Ateeksh personally saved “My first checkpoint” in Claude Code and resumed the
exact text in Antigravity CLI. Both WSL clients use separate credentials for
the same local account. The receiving agent also mentioned unrelated prior work.
Keep retrieved context distinct from the receiving chat history.

## Decisions and open questions

- Google and GitHub sign-in for the dashboard, browser authorization for
  interactive MCP clients, and personal and team workspaces are agreed.
  These are planned features. The local demo still uses bearer tokens.
- Retaining manual API keys for automation is a recommendation. Hosting,
  domain, provider account linking and external AI processing remain open.
- Work on main for now. Keep commits separate. Ateeksh pushes. Revisit dev
  when deployment starts. Keep Ateeksh involved in product decisions.

## Next session

Resume item 5, the onboarding flow and database design for accounts,
workspaces, invitations, projects and connected agents. Start by asking
whether signup should automatically create a personal workspace. That was
recommended and remains undecided. Discuss it before implementing anything.
See [the design notes](design.md#account-and-workspace-onboarding).
