# harness.sh: every e2e case's sandbox and assertions.
#
# The suite's rule is the e2e-proof methodology's: a case never touches the real home, the real
# OpenCode config, or this repository's working tree. It gets a temporary HOME and a temporary
# XDG root, and every command it runs reads them.
#
#   . "$(dirname "$0")/../lib/harness.sh"
#   run "$OWF" version
#   check_code "version exits 0" 0
#   check_out  "version prints the VERSION file" "owf $(cat "$ROOT/VERSION")"
#
# `run` captures the last command's output in $OUT and its exit code in $CODE. A case prints
# `pass NAME` / `FAIL NAME` and nothing else: the runner owns the footer suite_audit parses.
#
# Live cases need the host's model config, so `live_env` restores the real HOME/XDG before a
# probe runs. Probes make their own throwaway projects; none writes the real config.

set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)" || exit 1
OWF="$ROOT/bin/owf"

E2E_REAL_HOME="$HOME"
E2E_REAL_XDG="${XDG_CONFIG_HOME:-$HOME/.config}"

E2E_TMP="$(mktemp -d "${TMPDIR:-/tmp}/owf-e2e.XXXXXX")" || exit 1
export HOME="$E2E_TMP/home"
export XDG_CONFIG_HOME="$E2E_TMP/config"
export XDG_DATA_HOME="$E2E_TMP/data"
export XDG_STATE_HOME="$E2E_TMP/state"
export XDG_CACHE_HOME="$E2E_TMP/cache"
mkdir -p "$HOME" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_STATE_HOME" "$XDG_CACHE_HOME"
WORK="$E2E_TMP/work"
mkdir -p "$WORK"
trap 'rm -rf -- "$E2E_TMP"' EXIT

PASS=0
FAIL=0

pass() {
    printf '  pass %s\n' "$1"
    PASS=$((PASS + 1))
}

fail() {
    printf '  FAIL %s\n' "$1"
    if [ -n "${2:-}" ]; then
        printf '      %s\n' "$2"
    fi
    FAIL=$((FAIL + 1))
}

OUT=""
CODE=0

# run CMD...: the command's combined output in $OUT, its exit code in $CODE.
run() {
    OUT=$("$@" 2>&1)
    CODE=$?
    return 0
}

check_code() {
    local name="$1" want="$2"
    if [ "$CODE" -eq "$want" ]; then
        pass "$name"
    else
        fail "$name" "exit $CODE, want $want: $(printf '%s' "$OUT" | tail -3 | tr '\n' ' ')"
    fi
}

check_ok() {
    check_code "$1" 0
}

check_out() {
    local name="$1" needle="$2"
    case "$OUT" in
        *"$needle"*) pass "$name" ;;
        *) fail "$name" "output does not contain '$needle': $(printf '%s' "$OUT" | tail -3 | tr '\n' ' ')" ;;
    esac
}

check_no_out() {
    local name="$1" needle="$2"
    case "$OUT" in
        *"$needle"*) fail "$name" "output unexpectedly contains '$needle'" ;;
        *) pass "$name" ;;
    esac
}

check_file() {
    local name="$1" path="$2"
    if [ -e "$path" ]; then pass "$name"; else fail "$name" "missing $path"; fi
}

check_no_file() {
    local name="$1" path="$2"
    if [ -e "$path" ]; then fail "$name" "unexpected $path"; else pass "$name"; fi
}

# tree_digest DIR: a stable hash of every file under DIR, relative paths included.
tree_digest() {
    ( cd "$1" && find . -type f -print0 | sort -z | xargs -0 sha256sum 2>/dev/null )
}

# live_env: the real config, for a probe that needs the host's model. Probes write only in
# their own temporary projects.
live_env() {
    export HOME="$E2E_REAL_HOME"
    export XDG_CONFIG_HOME="$E2E_REAL_XDG"
    unset XDG_DATA_HOME XDG_STATE_HOME XDG_CACHE_HOME
}

# probe NAME COMMAND...: one live check. SKIPPED is a distinct signal, never a pass: the case
# exits 3 and the runner counts it apart, so a run with no live check can never be called green.
probe() {
    local name="$1"
    shift
    if ! command -v opencode >/dev/null 2>&1; then
        printf 'SKIPPED %s opencode is not on PATH\n' "$name"
        return 3
    fi
    if timeout "${PROBE_TIMEOUT:-900}" "$@" >"$E2E_TMP/probe.out" 2>&1; then
        pass "$name"
        return 0
    else
        fail "$name" "$(tail -3 "$E2E_TMP/probe.out" | tr '\n' ' ')"
        return 1
    fi
}
