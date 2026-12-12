#!/usr/bin/env bash
# The e2e suite's runner. One case script per feature area under tests/e2e/cases/, each printing
# `pass NAME` / `FAIL NAME`; this runner sums them and prints the footer suite_audit parses:
#
#     42 passed, 0 failed
#
# Usage:
#   bash tests/e2e/run.sh          the fast tier: CLI and file features, no model call
#   bash tests/e2e/run.sh --live   add the probes that drive a real opencode session
#
# A live case that SKIPPED (no opencode on PATH, or the probe says so) is counted apart. A
# --live run where every live check skipped exits 3: no live check ran, so the contract is
# unproven and the run is not green.
#
# The report goes to $E2E_PROOF_REPORT when the proof loop sets it, else tests/e2e/last-run.log.
set -uo pipefail

cd "$(dirname "$0")/../.." || exit 1
ROOT="$PWD"
REPORT="${E2E_PROOF_REPORT:-$ROOT/tests/e2e/last-run.log}"
LIVE=0
[ "${1:-}" = "--live" ] && LIVE=1

mkdir -p "$(dirname "$REPORT")"
: > "$REPORT"

passed=0
failed=0
skipped=0
cases=0
live_ran=0
live_skipped=0

echo "e2e suite ($([ "$LIVE" -eq 1 ] && echo "fast + live" || echo "fast"))"
echo

for case_file in "$ROOT"/tests/e2e/cases/*.sh; do
    [ -e "$case_file" ] || continue
    name="$(basename "$case_file")"
    case "$name" in
        *-live.sh)
            if [ "$LIVE" -ne 1 ]; then
                echo "  skip (live) $name"
                continue
            fi
            ;;
    esac
    cases=$((cases + 1))
    echo "-- $name"
    out=$(bash "$case_file" 2>&1)
    code=$?
    printf '%s\n' "$out"
    printf '# %s\n%s\n' "$name" "$out" >> "$REPORT"

    p=$(printf '%s\n' "$out" | grep -c '^  pass ')
    f=$(printf '%s\n' "$out" | grep -c '^  FAIL ')
    s=$(printf '%s\n' "$out" | grep -c '^SKIPPED ')
    passed=$((passed + p))
    failed=$((failed + f))
    skipped=$((skipped + s))
    case "$name" in
        *-live.sh)
            if [ "$s" -gt 0 ] && [ "$p" -eq 0 ] && [ "$f" -eq 0 ]; then
                live_skipped=$((live_skipped + 1))
            elif [ "$p" -gt 0 ] || [ "$f" -gt 0 ]; then
                live_ran=$((live_ran + 1))
            fi
            ;;
    esac
    if [ "$code" -ne 0 ] && [ "$f" -eq 0 ] && [ "$s" -eq 0 ]; then
        # A case that failed without printing FAIL: say so rather than lose it.
        printf '  FAIL %s exited %s with no FAIL line\n' "$name" "$code"
        failed=$((failed + 1))
    fi
    echo
done

if [ "$cases" -eq 0 ]; then
    echo "FAILED: no case scripts found"
    printf '0 passed, 1 failed\n' >> "$REPORT"
    exit 1
fi

printf '%s\n' "$passed passed, $failed failed" | tee -a "$REPORT"
if [ "$skipped" -gt 0 ]; then
    echo "$skipped skipped (a skip is not a pass)"
fi
if [ "$LIVE" -eq 1 ] && [ "$live_ran" -eq 0 ]; then
    echo "SKIPPED: no live check ran, so the live contract is unproven"
    exit 3
fi
if [ "$failed" -ne 0 ]; then
    exit 1
fi
exit 0
