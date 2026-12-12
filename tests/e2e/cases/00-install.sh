#!/usr/bin/env bash
# host.install / host.verify / host.update: the payload on a clean machine.
#
# The dry run must write nothing; the real run must ship the dispatcher and its packages; the
# installed host must verify itself from the install record; a missing file must be reported;
# `owf update --check` must catch both a version change and a same-version byte change.
. "$(dirname "$0")/../lib/harness.sh"

INSTALL="$ROOT/install"
CFG="$XDG_CONFIG_HOME/opencode"

# `owf update` refuses a checkout with uncommitted changes, by design. The suite's own files are
# uncommitted while it runs, so update is driven against a git-less copy of the shipped tree:
# that is the "local tree is the source" path, and it installs exactly what this checkout ships.
SRC="$WORK/source"
mkdir -p "$SRC"
cp -R "$ROOT/install" "$ROOT/manifest.txt" "$ROOT/VERSION" "$ROOT/owf" "$ROOT/bin" "$SRC/"

run bash "$INSTALL" --user --dry-run
check_ok "install --dry-run exits 0"
check_out "the dry run names the dispatcher" "bin/owf"
check_no_file "the dry run wrote nothing" "$CFG"

run bash "$INSTALL" --user
check_ok "install --user exits 0"
check_file "the dispatcher is installed" "$CFG/bin/owf"
check_file "the bridge package is installed" "$CFG/owf/bridge/cli.py"
check_no_file "nothing landed under .claude" "$CFG/.claude"

run python3 "$CFG/bin/owf" version
check_out "the installed dispatcher reports VERSION" "$(cat "$ROOT/VERSION")"

run python3 "$CFG/bin/owf" verify
check_ok "the installed host verifies"
check_out "verify reads the install record, not the manifest" "install rows"

os_rm() { rm -f "$1"; }
os_rm "$CFG/owf/audit/probe.py"
run python3 "$CFG/bin/owf" verify
check_code "a deleted installed file fails verify" 1
check_out "the missing file is named" "MISSING"

run python3 "$CFG/bin/owf" update --check --source "$SRC"
check_code "update --check finds the deleted file" 1
check_out "update --check says what would change" "would change"

run python3 "$CFG/bin/owf" update --source "$SRC"
check_ok "update reinstalls the missing file"
check_file "the deleted file is back" "$CFG/owf/audit/probe.py"

run python3 "$CFG/bin/owf" update --check --source "$SRC"
check_ok "update --check is clean after the update"
check_out "the clean check says so" "up to date"

printf '\nhand edit\n' >> "$CFG/skills/text-eval/SKILL.md"
run python3 "$CFG/bin/owf" update --check --source "$SRC"
check_code "a same-version byte change is caught" 1
check_out "the byte change is reported" "would change"

run python3 "$CFG/bin/owf" update --source "$SRC"
check_ok "update rewrites the edited file"
run python3 "$CFG/bin/owf" update --check --source "$SRC"
check_ok "and the tree is clean again"

# Version drift: the source tree moves ahead of the install.
printf '9.9.9\n' > "$SRC/VERSION"
run python3 "$CFG/bin/owf" update --check --source "$SRC"
check_code "update --check catches a version drift" 1
check_out "the drift names both versions" "-> 9.9.9"
cp "$ROOT/VERSION" "$SRC/VERSION"
run python3 "$CFG/bin/owf" update --check --source "$SRC"
check_ok "and restoring the version is clean again"

run python3 "$CFG/bin/owf" doctor
check_ok "doctor exits 0"
check_out "doctor reports the host" "host"
check_out "doctor reports the python floor" "python"
