#!/usr/bin/env bash
# A helper that still reaches into Claude's home. The bridge copies it unchanged and reports the
# path; rewriting someone's script would trade a visible gap for a hidden one.
exec ~/.claude/workforce/bin/wf-ping "$@"
