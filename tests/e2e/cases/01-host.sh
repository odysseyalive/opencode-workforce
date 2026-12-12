#!/usr/bin/env bash
# host.version / host.doctor / host.release: the rest of the dispatcher, and a release cut in a
# throwaway git repository (never in this one).
. "$(dirname "$0")/../lib/harness.sh"

run "$OWF" version
check_ok "version exits 0"
check_out "version prints the VERSION file" "owf $(cat "$ROOT/VERSION")"

run "$OWF"
check_ok "no arguments prints usage"
for command in version verify update doctor ledger flags jury issues bridge audit hire org roster release lint retire preflight checksums hooks; do
    check_out "usage lists $command" "$command"
done

P="$WORK/release"
mkdir -p "$P"
printf '0.2.0\n' > "$P/VERSION"
git -C "$P" init -q
git -C "$P" -c user.email=e2e@example.invalid -c user.name=e2e add -A
git -C "$P" -c user.email=e2e@example.invalid -c user.name=e2e commit -qm "initial"

run "$OWF" release --review --bump minor --root "$P"
check_ok "release --review exits 0"
check_out "the review names the version it would produce" "0.3.0"
if [ "$(cat "$P/VERSION")" = "0.2.0" ]; then
    pass "the review changed nothing"
else
    fail "the review changed nothing" "VERSION is $(cat "$P/VERSION")"
fi

run "$OWF" release --bump minor --root "$P"
check_ok "release --bump exits 0"
if [ "$(cat "$P/VERSION")" = "0.3.0" ]; then
    pass "VERSION is the new version"
else
    fail "VERSION is the new version" "VERSION is $(cat "$P/VERSION")"
fi
check_file "the note is written" "$P/changes/0.3.0.md"

NOTE_BEFORE="$(sha256sum "$P/changes/0.3.0.md")"
run "$OWF" release 0.3.0 --root "$P"
check_ok "an existing version exits 0"
check_out "the existing note is kept, not rewritten" "keep"
NOTE_AFTER="$(sha256sum "$P/changes/0.3.0.md")"
if [ "$NOTE_BEFORE" = "$NOTE_AFTER" ]; then
    pass "the note is byte-identical"
else
    fail "the note is byte-identical" "release rewrote the note"
fi

run "$OWF" release --review --bump patch --root "$WORK/nowhere"
check_code "release on no repository is refused" 2
