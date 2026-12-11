---
name: local-skill
description: A project-local skill the bridge must leave alone
---

This skill lives in the project's `.claude/skills`. OpenCode reads it as a compatibility source,
so the bridge writes nothing for it and reports it in the read-through list.
