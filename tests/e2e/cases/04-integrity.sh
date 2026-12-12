#!/usr/bin/env bash
# integrity: preflight, checksums, hooks and the surface audit — the checks that keep a run and
# a conversion honest.
. "$(dirname "$0")/../lib/harness.sh"

run "$OWF" preflight --root "$ROOT"
check_ok "preflight passes on this repository"
check_out "preflight says so" "preflight: OK"

P="$WORK/mapform"
mkdir -p "$P/.opencode/agents"
cat > "$P/.opencode/agents/bad.md" <<'AGENT'
---
description: a hand-written agent
mode: subagent
permissions:
  read: allow
---
AGENT
run "$OWF" preflight --root "$P"
check_code "a map-form permissions block fails preflight" 1
check_out "the finding names the host fact" "F13"

UPSTREAM="$E2E_REAL_HOME/lab/claude-workforce"
if [ -d "$UPSTREAM" ]; then
    run "$OWF" checksums --root "$ROOT" --upstream "$UPSTREAM"
    check_ok "checksums exits 0"
    check_out "checksums counts the provenance rows" "provenance row(s)"
    check_out "every pinned source still matches" "checksums: OK"
else
    printf 'SKIPPED checksums the pinned upstream is not at %s\n' "$UPSTREAM"
fi

run "$OWF" hooks --root "$ROOT"
check_ok "hooks exits 0"
check_out "hooks counts the hook points" "hook point(s)"
check_out "hooks names the prompt hook" "prompt"

if [ -d "$UPSTREAM" ]; then
    run python3 "$ROOT/tools/audit_surfaces.py" --upstream "$UPSTREAM"
    check_ok "the surface audit is clean"
    check_out "the surface audit says so" "OK"
else
    printf 'SKIPPED surfaces the pinned upstream is not at %s\n' "$UPSTREAM"
fi
