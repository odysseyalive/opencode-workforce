#!/usr/bin/env bash
# Run the jury runner's rules under node's test runner. Skips loudly, never silently,
# when node is absent: a skipped check that reports ok is the defect this project exists
# to catch.
set -u

cd "$(dirname "$0")/.." || exit 1

if ! command -v node >/dev/null 2>&1; then
    echo "node is not on PATH; the jury runner cannot be tested here"
    exit 2
fi

node --test tests/jury.test.mjs tests/seating.test.mjs
