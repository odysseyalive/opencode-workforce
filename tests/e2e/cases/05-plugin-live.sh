#!/usr/bin/env bash
# The live tier: every plugin feature driven through a real `opencode serve`, by the probe that
# measured it. These spend model calls and minutes, which is why they are not in the fast tier.
#
# A probe that SKIPPED (no opencode on PATH) is not a pass. If every probe skips, this case
# exits 3 and the runner refuses to call the run green: no live check ran.
. "$(dirname "$0")/../lib/harness.sh"

live_env

ran=0
skipped=0
failed=0

live() {
    local name="$1"
    shift
    probe "$name" "$@"
    case $? in
        0) ran=$((ran + 1)) ;;
        3) skipped=$((skipped + 1)) ;;
        *) failed=$((failed + 1)) ;;
    esac
}

live "senses.ledger: one turn records its tools" \
    python3 "$ROOT/tests/probes/p5_ledger.py"
live "senses.gate: one block, one continuation" \
    python3 "$ROOT/tests/probes/p6_gate.py"
live "senses.child-gate: a subagent's own turn is judged" \
    python3 "$ROOT/tests/probes/p6b_subagent.py"
live "senses.jury: the nested juror returns a verdict" \
    node "$ROOT/tests/probes/p7b_jury.mjs"
live "senses.seating: a judgment ask seats hearing, a work ask seats touch" \
    python3 "$ROOT/tests/probes/p7c_seating.py"
live "senses.inert: a nested run writes no ledger" \
    python3 "$ROOT/tests/probes/p7_nested.py"
live "guards.directives: an immutable block cannot be rewritten" \
    python3 "$ROOT/tests/probes/p11_directives.py"
live "guards.heal: the tree exists and the reminder reaches the prompt" \
    python3 "$ROOT/tests/probes/p13_heal.py"
live "guards.dispatch: the line is context and the shell keeps the zone" \
    python3 "$ROOT/tests/probes/p14_dispatch_tz.py"
live "senses.spawn: a spawn is a work-list row linked to its child" \
    python3 "$ROOT/tests/probes/p16_spawn.py"
live "senses.question: the host's own question tool creates the form" \
    python3 "$ROOT/tests/probes/p17_parked_events.py"
live "senses.visibility: the work list and the verdict reach the model" \
    python3 "$ROOT/tests/probes/p18_worklist_jury.py"
live "senses.worklist: earlier work, the checklist file and the index" \
    python3 "$ROOT/tests/probes/p22_worklist_lifecycle.py"
live "org.cold-read: a hired handbook can act on a real ask" \
    python3 "$ROOT/tests/probes/p10_cold_read.py"

if [ "$failed" -ne 0 ]; then
    exit 1
fi
if [ "$ran" -eq 0 ] && [ "$skipped" -gt 0 ]; then
    exit 3
fi
exit 0
