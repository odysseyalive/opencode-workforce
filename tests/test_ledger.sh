#!/usr/bin/env bash
# Run the ledger's pure counting rules under node's test runner. Skips loudly, never
# silently, when node is absent: a skipped check that reports ok is the defect this
# project exists to catch.
set -u

cd "$(dirname "$0")/.." || exit 1

if ! command -v node >/dev/null 2>&1; then
    echo "node is not on PATH; the ledger rules cannot be tested here"
    exit 2
fi

node --test tests/ledger.test.mjs tests/classify.test.mjs tests/gate.test.mjs
