#!/usr/bin/env bash
# The org engine: audit, hire, org, roster, lint, retire, on one throwaway copy of the fixture.
#
# The sequence is the product's own: propose, write the chart, hire every role, reconcile,
# lint, then retire one role and confirm both places agree again.
. "$(dirname "$0")/../lib/harness.sh"

P="$WORK/auditable"
cp -R "$ROOT/tests/fixtures/auditable-project" "$P"

run "$OWF" audit --root "$P"
check_ok "audit review exits 0"
check_out "the review proposes engineering" "engineering"
check_no_file "review wrote nothing" "$P/.opencode"

run "$OWF" audit --root "$P" --execute
check_ok "audit --execute exits 0"
check_file "the chart is written" "$P/.opencode/workforce/org-chart.md"
check_file "the config is written" "$P/.opencode/workforce/org-config.md"

for role in engineering quality documentation; do
    run "$OWF" hire "$role" --root "$P"
    check_ok "hire $role exits 0"
    check_file "hire $role wrote its agent" "$P/.opencode/agents/$role.md"
done

run "$OWF" org --root "$P"
check_ok "org reports no drift"
check_out "org reports drift" "drift"
check_out "org says there is none" "none"

run "$OWF" roster --root "$P"
check_ok "roster exits 0"
check_out "roster reconciles" "roster: OK"

run "$OWF" lint --root "$P"
check_ok "lint exits 0"
check_out "lint checks the engineering agent" "engineering.md"
check_out "lint passes" "lint: OK"

run "$OWF" retire documentation --root "$P"
check_ok "retire exits 0"
check_out "retire names the role" "retired"
check_no_file "the agent file is gone" "$P/.opencode/agents/documentation.md"
if grep -q '^| documentation |' "$P/.opencode/workforce/org-chart.md"; then
    fail "the chart row is gone" "the chart still lists documentation"
else
    pass "the chart row is gone"
fi

run "$OWF" org --root "$P"
check_ok "org is clean after the retire"
check_out "and says so" "none"

run "$OWF" retire documentation --root "$P"
check_code "retiring a role twice is refused" 2

printf '\nhand edit\n' >> "$P/.opencode/agents/quality.md"
run "$OWF" retire quality --root "$P"
check_code "a hand-edited agent is not deleted" 1
check_out "the conflict is named" "edited since"
check_file "the edited file survives" "$P/.opencode/agents/quality.md"

run "$OWF" hire engineering --root "$P"
check_ok "re-hiring an existing role is clean"

run "$OWF" hire sales --root "$P"
check_code "a role not in the chart is refused" 2
