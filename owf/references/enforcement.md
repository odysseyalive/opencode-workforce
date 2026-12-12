<!-- Ported from claude-workforce 9f97ce96, workforce/references/enforcement.md (sha256 cfec2517065d0cd3…).
     Doctrine a person reads; no shipped code parses this file. Claude Code names
     are kept where the rule is about that host; where the rule is host-neutral it
     reads as it did upstream. The port's own rule is in owf/plugin/ and
     owf/audit/, and that code is the authority when the two disagree. -->

# Enforcement — what can actually be enforced, and what cannot

<!-- Enforcement: CRITICAL — read before claiming any mechanism prevents anything. -->

The single most important table in this project:

| Want | Mechanism | Actually? |
|---|---|---|
| Employee cannot delegate | `disallowedTools: Agent` | **PREVENTS for a plain subagent spawn** — measured (fact 2c). **CANNOT when the same employee is invoked as a NAMED TEAMMATE** — measured 2026-08-03 (fact 2d): the harness grants the teammate toolset, `Agent` included, and the definition's `disallowedTools:` is not honored |
| Org cannot exceed the tier limit | harness depth limit | **PREVENTS** — measured (fact 1) |
| Employee cannot reach an MCP server its explicit `tools:` grant does not name | `tools:` | **PREVENTS** when `tools:` is set — measured (fact 13). Does not apply when `tools:` is omitted: the default grant includes `ToolSearch` and all configured servers (deferred) |
| Employee cannot read/write certain paths | `permissions.deny` | **PREVENTS** |
| Employee cannot run certain commands | `permissions.deny` | **PREVENTS** |
| Employee A may not spawn employee B | — | **CANNOT. Detection only.** |
| Employee follows its handbook | — | **CANNOT. Detection only.** |
| Total spawns stay under the session cap | — | **CANNOT. Advisory only.** |
| Two employees cannot share a name | Phase A lint + `verify` | **DETECTS** at author time and at review; the platform itself is silent |
| A question a human reads uses no term from the banned list — the words this distribution writes for agents stop at the user | — | **CANNOT. Detection only.** `wf-plain-guard` held this row and was removed on the user's explicit marks in the simplification release (`changes/1.30.2.md`). The rule still governs, carried by the output style and by operating-principles item 13; nothing blocks the call. |
| A budget picker offers the option set the shipped template defines, never one rebuilt from a stale project config | — | **CANNOT. Detection only.** `wf-budget-guard` held this row and went with the two budget producers it read (`changes/1.30.2.md`); tested before removal, it returned "passing through" on every call — the dormant shape this file refuses. The sole-source rule is stated at `audit-setup.md` § Step 0.4 and enforced by nothing. |

**Anything in a "cannot" row must never be described as enforced, guaranteed, prevented, or
sandboxed.** That is a gate, not a style preference (Chain-of-Command Gate, `SKILL.md`).

**And a PREVENTS row carries the conditions it was measured under.** The first row said `PREVENTS`
flat for five days. It was true — for the spawn form the measurement used. A user's `verify` run then
measured the same fixture arriving with `Agent` when invoked as a named teammate, which means the tier
ceiling of every IC in every org depends on **how it is invoked**, not only on what its handbook says.
*A guarantee stated without its conditions is an overclaim that has not been caught yet* — and this one
was caught by the project's own canary, from a FAIL that looked like a host problem.

---

## Why the chain of command cannot be enforced

Two mechanisms look like they should work. Neither does.

**`Agent(agent_type)` allowlists are ignored inside subagent definitions.** Listing `Agent` in a
subagent's `tools` lets it spawn subagents while depth allows; **any type list inside the parentheses
is discarded.** The syntax only binds for a main-thread agent started with `--agent`. So a handbook
carrying `tools: Agent(eng-implementer)` reads as a precise restriction and is, at runtime, simply
`Agent`. Phase A lint **blocks** on this — its presence means someone is relying on a guarantee that
does not exist.

**`permissions.deny` has no caller axis.** Rules describe *what* may be done, not *who* may do it. A
rule denying `Agent(eng-implementer)` denies it to the CEO too. There is no expressible form of "only
`eng-lead` may spawn `eng-implementer`."

**So the chain of command is prose plus detection:**

1. Every delegating handbook names its permitted subordinates **by name** and carries the literal
   refusal sentence.
2. Every spawn writes an edge file before the Agent call.
3. `review` diffs observed edges against the org chart.
4. An unauthorized edge is a `PERF` against the **caller's** handbook — its Chain of Command section
   failed to constrain — never against the callee, which merely answered when called.

That last attribution rule matters: blaming the callee produces no fix, because the callee did
nothing wrong.

---

## The host can withdraw a capability this design depends on

**Every guarantee here is conditional on capabilities workforce does not own**, and the sharpest case is
subagent spawning: the cold-read probe, the tier canary, and every panel are spawns. A host can suppress
spawning by **ambient instruction** — a policy line, an operator preamble, a setting delivered through a
channel this project neither controls nor versions.

**The failure is silent, and it lands on the one gate that exists to catch what an author cannot see in
their own work.** Nothing errors. The probe simply does not run, and a handbook can register looking
released. An org whose verification could not run is not a verified org, and it must never report as one.

Three rules, and they are the whole of it:

1. **Measure the capability, never read the setting.** Attempt one throwaway spawn. Whether it happens
   is the answer. **Never grep a config file, cache, or flag name** — the channel is unversioned and a
   renamed key reads as absent, which reports success. Same rule as `legacy-markers.md` for predecessor
   detection and `platform.md` for documented behaviour. **Nor read it from the run's own ambient
   instructions**, which is the same substitution one level closer to home and is how a real audit
   degraded on 2026-08-04 without attempting anything. Performed by the spawn capability preflight in
   `references/audit-setup.md` and by `procedures/verify.md`; a rule stated here with no step
   performing it is the defect this section is about.
2. **Degrade loudly, per artifact.** `Release Record: not probed (spawning unavailable) in run <run-id>` on every
   handbook, in the chart, and in the `EMP` file. **A blank field reads as a pass.**
3. **Apply the remedy, do not merely name it.** These constraints are typically conditioned
   on *unless the user asks* — so an explicit line in the project's `CLAUDE.md` requesting cold-reader
   agents satisfies the condition. **`wf-claude-md` emits that line into the generated region** and the
   spawn preflight writes it on an `UNAVAILABLE`, because for one day this remedy was named in three
   shipped files and produced by none of them. Naming a fix nobody performs is the shrug it was
   written against.

**Workforce cannot lift a host constraint and must never describe itself as having done so.** This row
belongs in the DETECTS column with everything else here.

## Three paths, or it does not propagate

**A shipped mechanism needs all three of these, and the missing one is never obvious from the machine
you are sitting at.**

| Path | Reaches | Missing it means |
|---|---|---|
| the **installer** wires it | a machine installing for the first time | every new server is unwired, and looks installed |
| **`audit`** wires it again | a machine that installed BEFORE the mechanism existed | every existing install stays exactly where it was |
| **`verify`** reports it absent | anybody asking "is this on?" | nobody finds out either way |

**The second row is the one that gets skipped, and it is the one that matters most.** A fix reaching
only future installs leaves every org that already exists where it was — which is the same failure the
2026-09-02 directive names for handbooks (*"This has to be fixed in workforce, and how the audit
process heals broken structures like this"*), and the reason `audit` Step 5d exists. An already-installed
machine is not a fresh install with older files; it is a tree nobody will re-install, because it does
not look broken.

**A per-machine command is not a path.** It reaches exactly the machines somebody typed it on, and it is
indistinguishable from dormancy everywhere else. `hooks --execute` and `! wf-settings-apply …` remain
legitimate as the manual hatch and as the remedy for a classifier-refused write; neither is how a
mechanism arrives. *This is the 2026-09-07 directive: "I can't have manual commands being run ... no
user will want to do that", and its companion — a change like this must be made "in such a way that the
next use of workforce will heal the situation, even if it needs ran through an audit again."*

**A path in needs a path out, and it needs a producer too.** A mechanism the installer and `audit` both
wire is one a user did not type, so the reversal cannot be a paragraph telling an agent to hand-edit
JSON — `wf-settings-apply --unwire-defaults` reverses exactly the recorded rows, style included. **A
reversal record nobody can execute is not a reversal**; it is the same defect as a detector with no fix,
and it shipped that way for two hours on 2026-09-07 because the record looked right.

**Where each path lives:** `install` and `install.ps1` call `wf-settings-apply --wire-defaults
--execute` after the files land; `audit` Step 6-H calls the same thing, which is what makes it a heal
rather than a fresh-install-only improvement; `verify` § Hook wiring reports the state
of that wiring. All three write through **one producer**, so the wired set cannot drift between them.

**Retiring a hook needs the same three paths, and the first two were not enough.** `--wire-defaults`
prunes only the ONE settings file its scope resolves, so a personal `update` cleaned
`~/.claude/settings.json` and never a project's file, and `verify` only reported `DEAD WIRING`. MEASURED
2026-09-14: the census counted 38 dead rows across six projects on one workstation, pointing at
scripts retired in 1.30.2 and failing on every prompt and tool call. The remover is now `heal` in `wf-settings-apply`, and it has three
callers: `--wire-defaults` (installer, `audit`), `--heal` (`verify` § Hook wiring runs it before it
counts), and `wf-heal` at `SessionStart`, which runs in every project on first use, so a project
heals the next time anyone opens it. It removes only a row whose script the distribution RETIRED —
never a row whose file merely is not there right now — and records each in `hooks_removed`. `wf-conform` counts what is left, so the headline cannot read `0 failed` over it.

## Nothing ships dormant — the rule the hook findings actually support

**The default hook set is whatever `manifest.txt` § Hooks declares, and `procedures/hooks.md`
§ What is wired is the authority on the set** — each row there names its event, its matcher, and what it
guards. There is no opt-in tier; `wf-settings-apply`'s
`SHIPPED_HOOKS` is the single producer all three propagation paths call.

*Corrected 2026-09-09, and the correction is the finding. This paragraph read "six hooks in its default
set and one opt-in" and named seven scripts, FIVE of which no longer exist — the simplification release
removed them and this file kept counting them. Two hundred lines below, the same file said "ships
exactly one hook". `procedures/hooks.md` tabled three. **Three statements of one countable fact, in two
files, all wrong, in the document whose job is refusing claims the runtime will not back.** Found by a
panel reading this repo against its own manifest. The number was previously stale from 2026-08-19 to
2026-09-07; the lesson taken then was to state it, and the lesson now is that stating it in three places
is how it went wrong again — so `bin/check` asserted this line against `SHIPPED_HOOKS` rather than
trusting anyone to update it, until it was retired on 2026-10-14; nothing asserts it now.*

*The second landed 2026-08-04, and it closes a gap this file had already named against itself.* Under
declared succession `procedures/hooks.md` holds that **workforce owes a predecessor's capability**, and
`skill-builder`'s `unique-persona.sh` was the last one with no successor here. What existed was
`personas.md` Phase A lint — **authoring-time**, where the hook is **edit-time** — and § Detection where
prevention is impossible below still reads *"a name collision introduced by hand-editing
`.claude/agents/` still goes unnoticed until the next `verify`. That is a real gap."* Deleting the
predecessor without supplying the hook would have downgraded a live guarantee, which directive one
forbids.

**Correction 1.** This section said *"claude-workforce ships zero executables"* and froze that into a
`bin/check` assertion banning every `.sh`, `.ps1`, and `.py` in the distribution. The three findings
below are all about files registered to a harness event; none is an argument against a **script** a
procedure invokes and reads an exit code from. The cost was paid by users: `audit` Step 1b hand-derived
a census, `verify` re-specified in prose what a script asserts, and `conversion-taxonomy.md` shipped
*"No count in this project is hand-derived"* to hosts with nothing to derive it. **A rule against hooks
was quietly doing duty as a rule against automation**, in the project whose second directive is to
automate everywhere feasible.

**Correction 2, an hour later, prompted by the question "why would we be banning hooks?"** The narrowed
rule — *hooks never, scripts yes* — was **the same over-reach one level down**. Read the three findings
again and they are not three findings about hooks. They are **one finding about dormancy**:

> **A mechanism that ships unwired enforces nothing, and looks like it does.**

That is a claim about *wiring*, not about *file type*. It applies identically to a hook, a script, and
an agent definition — and this project has now recorded the same failure in all three: four dormant
hooks, two unshipped scripts, and four agent definitions no procedure convened. **The categorical hook
ban was doctrine that felt like a conclusion**, which is the tell `CLAUDE.md` names.

**The line, drawn where the measurement actually falls:**

| | Ships? | The condition |
|---|---|---|
| anything **wired** — a procedure invokes it, or a command registers it *and* `verify` reports whether it is registered | **yes** | its absence is loud, so a fresh install cannot silently lose it |
| anything **dormant** — no invoker, no registration path, or a registration nothing reports on | **never** | this is the whole of the finding, and it has now cost this project three times |

**The shipped hook set is `manifest.txt` § Hooks, and `procedures/hooks.md` § What is wired describes
each one.** This paragraph deliberately states no count — see the correction above; a number here is a
restated constant, and it has now been wrong three times. The simplification release removed eight of
the nine that existed before it: four were speech guards the user deleted outright, one shipped unwired and
therefore never fired for anyone, and three lost the producers they read and would have passed
everything through while still firing on every turn.

**A hook ships only under three conditions, and the shipped one meets two and a half.** It needs a
command that wires it — `/workforce hooks`, present. A `verify` row reporting wired / orphaned / dead
wiring — `procedures/verify.md` § Hook wiring, present. And portability: the shipped hook is **one
Python file rather than a bash/PowerShell pair**, which is why the third condition reads as met while
being differently met. `claude-enforcer` ships both variants and its own `CLAUDE.md` records that the
`.ps1` ports *"have NOT yet been executed on a real Windows host"* — two implementations, one
unmeasured. One file is one behavior, and Python already ships here for the three scripts.

*This section said the count "stays zero" for a full commit after the hook landed in the manifest.
Written before the decision to ship one and never revisited — a stated fact about the distribution that
the distribution contradicted, in the file whose whole job is refusing claims the runtime will not
back.*

Whatever ships carries the obligation `data-skills.md` § Maintainers puts on every maintainer:
**released by making it fail, never by watching it pass**, with the negative test recorded. And it
reports; it never repairs.

Four hook files were inherited from claude-enforcer (`protect-directives` and `unique-employee`, each
in bash and PowerShell). They were deleted once three things became clear together:

1. **They had never fired.** They shipped dormant, and the command documented to wire them
   (a `dev hooks --execute` subcommand) did not exist. Seven files referenced it, including one the
   installer printed to the user.
2. **They duplicated `verify`.** Name uniqueness across every agent location and immutable-block
   re-hashing are both `verify` checks already, with the same `OK / MISMATCH / PARTIAL / UNREADABLE`
   states.
3. **One depended on an artifact nothing wrote.** `protect-directives` read a `.directives.sha`
   sidecar that no procedure generated, so even wired it would have reported `NO-COVERAGE` forever.

The inherited argument for shipping them was claude-enforcer's: *without them every fresh install
silently loses load-bearing enforcement.* **That argument fails on its own terms here.** A dormant
hook gives a fresh install no enforcement either, so shipping one moves the gap somewhere harder to
see rather than closing it.

What covers the ground instead:

| Guard | Mechanism |
|---|---|
| name and persona collisions | Phase A lint (blocking, at authoring time) and `verify` |
| immutable-block drift | `verify`'s integrity check, and the FLAG-NEVER-TOUCH rule in `amend` |
| registry / marker census on a host | **`wf-census`**, shipped and invoked by `audit` Step 1b |
| handbook and data-skill conformance on a host | **`wf-conform`**, shipped and invoked by `verify` |
| repo-level conformance (maintainers only) | `bin/script-conformance`, `bin/conformance` and `bin/idempotence` in the source distribution (`bin/check` until its retirement on 2026-10-14) — **not shipped**, and no shipped file may send a host to them |

**What the shipped hook recovers** is edit-time detection between audits: drift in an immutable block
is reported at the moment of the edit rather than at the next `verify`. **What is still lost** is
everything it does not cover — a name collision introduced by hand-editing `.claude/agents/` still goes
unnoticed until `verify` runs. Narrow, and stated rather than papered over.

**For anything beyond that, a host generates its own.** Useful events: `SubagentStart` / `SubagentStop`
(matchers take the agent type name), `PreToolUse` / `PostToolUse`, `SessionStart`.

**A hook can observe and it can block a tool call. It cannot deny a spawn against a quota**, which is
why the session cap is advisory everywhere it appears. **And a hook must fail open** — one that errors
must not wedge the session.

## The machine-owned region — a sidecar, because **JSON has no comments**

**The settings file is JSON. `<!-- … -->` markers cannot exist in it.** This section specified them
anyway, alongside the correct instruction to *"parse, mutate, validate, write"* — two rules that cannot
both hold, six lines apart. A run following the marker half produces a file `json.loads` rejects.

*Measured 2026-08-03 against `~/lab/odyssey-alive` during a `--review` mock audit:
`json.loads('{"a":1, <!-- WORKFORCE-PERMS START --> "b":2}')` →
`Expecting property name enclosed in double quotes`. The defect was inherited here and had been
propagated into two new procedures the same day before the mock audit caught it. Nothing had run the
step; that is the entire reason it survived.*

**Ownership is recorded in a sidecar, not in the file being owned:**

```
.claude/workforce/.settings-owned.json
{
  "permissions_allow_added": ["Agent"],
  "hooks_added":             [{"event": "PostToolUse", "matcher": "Edit|Write",
                               "command": "/home/you/.claude/skills/workforce/bin/wf-protect-directives"}],
  "hooks_removed":           [{"event": "Stop", "matcher": null,
                               "command": "/home/you/.claude/hooks/gone.sh",
                               "settings": ".claude/settings.json"}],
  "files_removed":           [{"path": "CLAUDE.md", "content": "<the whole prior file>"}]
}
```

The USER-scope record, `${CLAUDE_CONFIG_DIR:-~/.claude}/workforce/.settings-owned.json`, holds the
same `hooks_added` for user-scope wiring, `permissions_allow_added` for the update-command rule
(`wf-settings-apply` `INSTALLER_RULES`), and, written by `wf-timezone` only,
`"env_added": {"TZ": "America/New_York"}` plus `"env_object_added": true` when that write created the
`env` object. `wf-timezone clear` is its reversal.

These are the keys the writers write, and no others: `wf-settings-apply` writes `permissions_allow_added`
and `hooks_added`, `wf-permissions` rewrites `permissions_allow_added` when it repairs a rule, and
`wf-apply` writes `hooks_removed` and `files_removed`; `wf-timezone` writes `env_added` and
`env_object_added`, in the user-scope record only. `bin/check` derived this set from those three
scripts and failed when the example drifted from it, until it was retired on 2026-10-14; nothing asserts it now.

**The `_removed` sections are the ones `disband` RESTORES rather than removes, and the asymmetry is
deliberate.** An `_added` key records something workforce *added*, so reversal means deleting it. A
`_removed` key records something workforce *deleted*, so reversal means writing it back: the whole prior
hook entry, the whole prior file. The audit records one more by hand, because no script writes it:
`"env_removed": {"CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1"}`, a key deleted under declared succession
only, per `audit-setup.md` § BLOCKING. **A sidecar that could only express additions would have made the
removal irreversible**, which is the one thing this project will not do to a user's settings file. It
stores the prior *value*, never just the name, because restoring a key to `1` that was set to `0` is not
a restoration.

`disband` removes exactly the entries this file names, and nothing else. That
is **stronger** than a marker region, not a workaround: a marker delimits a *span*, so a user rule that
lands inside it by reformatting gets excised too. A sidecar names *values*, so removal is exact
regardless of how the settings file has since been reordered by a hand edit or a formatter.

**Three rules, all load-bearing:**

1. **Mutate JSON-aware** — parse, mutate, validate, write. Never by regex, never by rewriting the file
   wholesale: it holds the user's own rules, and permission rules merge across scopes rather than
   override (`platform.md` fact 17).
2. **The sidecar is written in the same transaction as the settings change**, and read back. A sidecar
   naming a rule that was never written, or a rule written with no sidecar entry, both leave `disband`
   guessing — and it must never guess about the user's settings.
3. **An absent sidecar means workforce owns nothing**, so `disband` removes nothing and says so. It
   never infers ownership from a rule's shape; a rule that *looks* like ours may be the user's.

---

## Immutable directive blocks

`<!-- origin: user | immutable: true -->` … `<!-- /origin -->` is **never** reworded, paraphrased,
summarized, reordered, or moved. Amendments touching one downgrade to FLAG-ONLY regardless of class.

Integrity is checked by a checksum sidecar, with one inherited lesson attached:

> claude-enforcer's `INC-2026-07-29-sidecar-format-mismatch` records a generator that wrote rows its
> own parser could not read. The hook then reported **clean about blocks it never examined** — the
> worst possible failure for a verification mechanism, because it is indistinguishable from working.

**Therefore: every generator reads back and re-parses what it wrote, with its own reader, before
reporting success.** Generators are strict, readers are liberal, and coverage is reported as a count
("N of N blocks examined") rather than as a bare "clean".
