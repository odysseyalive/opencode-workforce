#!/usr/bin/env bash
# The suite. Runs every tests/test_*.py with python3, then every tests/test_*.sh with bash.
# A missing test is not a pass: if no test files are found, this exits 1.
set -u

cd "$(dirname "$0")/.." || exit 1

pass=0
fail=0
failed_names=""

run_one() {
    local label="$1"
    shift
    printf '  %-40s ' "$label"
    if "$@" > /tmp/owf-test-out.$$ 2>&1; then
        printf 'ok\n'
        pass=$((pass + 1))
    else
        printf 'FAIL\n'
        sed 's/^/      /' /tmp/owf-test-out.$$
        fail=$((fail + 1))
        failed_names="$failed_names $label"
    fi
    rm -f /tmp/owf-test-out.$$
}

echo "opencode-workforce test suite"
echo

found=0
for f in tests/test_*.py; do
    [ -e "$f" ] || continue
    found=$((found + 1))
    run_one "$(basename "$f")" python3 "$f"
done
for f in tests/test_*.sh; do
    [ -e "$f" ] || continue
    found=$((found + 1))
    run_one "$(basename "$f")" bash "$f"
done

echo
if [ "$found" -eq 0 ]; then
    echo "FAILED: no test files found"
    exit 1
fi

if [ "$fail" -ne 0 ]; then
    echo "FAILED: $fail of $((pass + fail)) failed:$failed_names"
    exit 1
fi

echo "OK: $pass passed"
