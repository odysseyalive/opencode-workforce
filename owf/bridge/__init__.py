"""The bridge: adopt a Claude Code project without modifying it.

Read-only census, then generated files under `.opencode/` only. Never writes `.claude/`, never
writes `CLAUDE.md` or `AGENTS.md`, never edits a project's `opencode.json` (it owns
`.opencode/opencode.json`).
"""

VERSION = 1
