#!/usr/bin/env bash
# The e2e suite's runner. One case script per feature area under tests/e2e/cases/, each printing
# `pass NAME` / `FAIL NAME`; this runner sums them and prints the footer suite_audit parses:
#
#     42 passed, 0 failed
#
# Usage:
#   bash tests/e2e/run.sh          the proof: the live case, through a real opencode serve
#   bash tests/e2e/run.sh --fast   the smoke tier: CLI and file checks, no model call, exit 4
#
# The fast tier is a smoke check and is never proof. A live case that SKIPPED (no opencode on
# PATH, or the probe says so) is counted apart. A live run where every live check skipped exits
# 3: no live check ran, so the contract is unproven and the run is not green.
#
# The report goes to $E2E_PROOF_REPORT when the proof loop sets it, else tests/e2e/last-run.log
# for the live run and tests/e2e/last-smoke.log for a fast run.
set -uo pipefail

cd "$(dirname "$0")/../.." || exit 1
ROOT="$PWD"
MODE=live
case "${1:-}" in
    ""|--live) MODE=live ;;
    --fast) MODE=fast ;;
    *) echo "usage: bash tests/e2e/run.sh [--fast]" >&2; exit 2 ;;
esac
REPORT="${E2E_PROOF_REPORT:-$ROOT/tests/e2e/last-run.log}"
if [ "$MODE" = fast ] && [ -z "${E2E_PROOF_REPORT:-}" ]; then
    REPORT="$ROOT/tests/e2e/last-smoke.log"
fi

mkdir -p "$(dirname "$REPORT")"
: > "$REPORT"

passed=0
failed=0
skipped=0
cases=0
live_ran=0
live_skipped=0

echo "e2e suite ($([ "$MODE" = live ] && echo "live, proof" || echo "fast, SMOKE ONLY"))"
echo

for case_file in "$ROOT"/tests/e2e/cases/*.sh; do
    [ -e "$case_file" ] || continue
    name="$(basename "$case_file")"
    case "$name" in
        *-live.sh)
            if [ "$MODE" != live ]; then
                echo "  skip (live) $name"
                continue
            fi
            ;;
        *)
            if [ "$MODE" = live ]; then
                echo "  skip (fast) $name"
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
if [ "$MODE" = fast ]; then
    echo "SMOKE ONLY: a fast run is not proof; run bash tests/e2e/run.sh for the live proof"
    exit 4
fi
if [ "$live_ran" -eq 0 ]; then
    echo "SKIPPED: no live check ran, so the live contract is unproven"
    exit 3
fi
if [ "$failed" -ne 0 ]; then
    exit 1
fi
exit 0
