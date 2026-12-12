#!/usr/bin/env bash
# The gate path, live: one row is planned, judged at the plan turn's end, then worked.
#
# This is the 2026-12-12 cadence, and it is the live proof for the wiring
# `tests/plugin-gate.test.mjs` checks against a fake host: the work list still runs after the
# gate's own continuation, the plan turn is judged again under a new once-per-turn key, and
# the work turn follows the plan. The probe drives a real `opencode serve`; it spends model
# calls and minutes, which is why it is not in the fast tier.
#
# A probe that SKIPPED (no opencode on PATH) is not a pass: this case exits 3, and the runner
# refuses to call the run green because no live check ran.
. "$(dirname "$0")/../lib/harness.sh"

live_env

probe "senses.cadence: a plan turn, the gate's judgment, then a work turn" \
    python3 "$ROOT/tests/probes/p31_cadence.py"
status=$?

case $status in
    0) exit 0 ;;
    3) exit 3 ;;
    *) exit 1 ;;
esac
