# Conversion inventory — claude-workforce → opencode-workforce

*Companion to `plan/opencode-workforce.md`. That file is the **build tracker** — stages, order,
gates. This file is the **conversion ledger** — every surface of the source, and its disposition.*

Written 2026-12-10. Source pinned at `~/lab/claude-workforce` commit `9f97ce96` (2026-12-08),
version 1.110.0. Every count below is from a command; the command is named beside it.

## Why this file exists

`plan/opencode-workforce.md` plans **v1**: the payload, the bridge, the senses runtime. It
deliberately stops at Stage 10, where the org engine is deferred, and it never says *what happens
to the other 40-odd scripts*. "Deferred" without a per-file disposition is how a conversion
becomes an amnesia: six months later nobody can tell `wf-ratchet` from a file that was never
looked at.

So this file answers one question, for every file the source ships:

> **What is this for, and where does it go?**

## The stopping rule — what "complete" means

Completeness is **not** byte-for-byte parity, and chasing that is the trap `codex-workforce` fell
into (15,706 lines of adapter, still "incomplete", `codex-workforce/RESUME.md:4`). The unit of
conversion is not the file. It is the **rule** — the defect a file exists to prevent. The source
holds its own standard: every mechanism names what went wrong and why it exists
(`workforce/bin/wf-chooser:4-9`, `workforce/bin/wf-task-tag:2`).

So the ledger has exactly three terminal states, and there is no fourth:

| State | Meaning | Requirement |
|---|---|---|
| **CARRIED** | Reproduced here. Named the artifact that carries it. | A `owf/provenance.md` row naming the artifact and the defect |
| **NOT-APPLICABLE** | Dropped, because a host fact makes the rule needless or wrong. | The host fact, cited in `owf/platform.md` or the docs |
| **OPEN** | Named, assigned to a wave, with an owner. | A row in this file and a checkbox in the tracker |

**No row may be "not yet looked at."** Every file gets one of the three. That is the whole
discipline, and it is the same discipline the source uses for its own manifest
(`manifest.txt:38-52`: the flag set is complete, and a flag missing from a reader is a defect).

This inventory does **Pass 1**: file-level disposition of all 254 manifest rows. **Pass 2**
happens per wave: the rule-level provenance row, written when the file is actually carried.

## The measured surface

| Surface | Count | How measured |
|---|---|---|
| `manifest.txt` rows | 254 | rows parsed from `manifest.txt` |
| — unflagged (references, SKILL.md, changelog) | 158 | flag counter |
| — `sibling` (files inside a sibling skill) | 39 | flag counter |
| — `hook` | 14 | flag counter |
| — `exec` | 32 | flag counter |
| — `exec-sibling` | 3 | flag counter |
| — `agent` (host registration) | 2 | flag counter |
| — `retired` | 6 | flag counter |
| `workforce/bin/` files | 46 | 14 hooks + 32 exec |
| `workforce/references/*.md` | 35 | glob |
| `workforce/references/procedures/**/*.md` | 60 | glob |
| `workforce/agents/*/AGENT.md` | 7 | glob |
| `workforce/skills/*/` | 13 | glob |
| `workforce/changes/*.md` | 177 | glob |
| `assets/images/*` | 16 | glob |
| Total lines, `workforce/bin` | 52,230 | `wc -l` |
| Total lines, doctrine (`references/`) | 21,353 | `cat \| wc -l` |
| Total lines, sibling `SKILL.md` corpus | 5,644 | `cat \| wc -l` |

One observation, unreviewed: the manifest's generated change-record block lists 54 changelog
rows while 177 `changes/*.md` files are on disk. Either the block is stale or most files are
deliberately unlisted. Not this project's defect to fix — recorded so a later reader does not
mistake it for a porting error.

## Dispositions used below

| Tag | Means | Destination |
|---|---|---|
| **CARRIED-runtime** | Logic is reproduced in an OpenCode plugin or config | `owf/plugin/*.ts`, `.opencode/opencode.json` |
| **CARRIED-tool** | A host-neutral helper, retargeted | `owf/bin/*` |
| **IMPORT** | Prose, catalogs, doctrine — content, not code | `owf/references/*` with a provenance row |
| **BRIDGE** | Replaced by the read-only bridge's output | `owf/bridge/*` |
| **DROP** | Host fact makes it needless or wrong | — |
| **DEFER** | Org engine; gated on G5 | wave 4 |

---

## §1 The 14 hooks — the senses and the guards

Every hook is host-coupled to a Claude event payload and a transcript. None is imported; all are
rewritten against measured OpenCode plugin behavior. This is the 16k-line tier the tracker's
Stage 5–8 works through.

| Hook | Jobs (line count) | It prevents | Disposition |
|---|---|---|---|
| `wf-task-tag` | 5,164 | answering the wrong kind of ask; the sense that would settle it is never named | CARRIED-runtime → `plugin/classify.ts` (Stage 5.3) |
| `wf-turn-ledger` | 577 | a reply claiming a channel it never opened | CARRIED-runtime → `plugin/ledger.ts` (5.5) |
| `wf-widen` | 3,959 | the turn stopping with a channel unopened | CARRIED-runtime → `plugin/gate.ts` + `jury.ts` (6, 7) |
| `wf-chooser` | 446 | a turn parked on input it did not need, in prose the user must decode | CARRIED-runtime → `plugin/chooser.ts` (8.4) |
| `wf-heal` | 1,316 | a project starting wrong; job folders and handoffs unseen | CARRIED-runtime → `plugin/heal.ts` (8.2) |
| `wf-artifact-style` | 693 | a published artifact missing the house style / dark-mode floor | CARRIED-runtime (Stage 8) |
| `wf-protect-directives` | 227 | an edit that rewrites a user's immutable directive block | CARRIED-runtime → `plugin/directives.ts` (8.1) |
| `wf-code-origin` | 276 | editing code without knowing who wrote it | CARRIED-runtime (Stage 8, permission hook) |
| `wf-bash-stdin` | 272 | a command that blocks on a stdin nothing will close | CARRIED-runtime → `plugin/*` shell hook (8.5 area) |
| `wf-webfetch-guard` | 90 | a page fetched without the primary tool where one is configured | CARRIED-runtime (permission hook) |
| `wf-dispatch-guard` | 397 | the main session doing a subordinate's work | CARRIED-runtime (permission hook) |
| `wf-memory` | 429 | a rule kept in a per-account store and never applied in the project | CARRIED-runtime → `plugin/memory.ts` (Stage 8) |
| `wf-turn-budget` | 1,373 | a capped employee running out of turns mid-write | CARRIED-runtime (session hook) |
| `wf-org-sync` | 859 | an org chart drifting from the files on disk | DEFER (wave 4) |

Probe dependency: every row above that touches a tool call rests on P2/P3; the gate rests on P4.
A row may not ship as a gate until its `platform.md` fact is MEASURED (tracker I7).

## §2 The 32 exec scripts

Split three ways: the twelve that are **host-neutral helpers** (retarget paths, carry), the eight
that are **reproduced in the runtime** (the plugin subsumes them), and the twelve that are **org
engine** (defer) or **Claude-migration machinery** (drop).

### Helpers — CARRIED-tool (retarget, keep the logic)

| Script | It prevents | Note |
|---|---|---|
| `wf-map` (672) | searching a codebase that answers "where" and "what covers this" from the files | backs the `records-code-map` skill; DROP nothing, retarget |
| `wf-frontmatter` (553) | a `---` block that is not valid YAML slipping through | stdlib-only YAML judge, used by `conform` |
| `wf-changes` (182) | reading a whole release record to answer "what changed" | host-neutral |
| `wf-live` (629) | a registry that claims what a distribution ships without reading the tree | host-neutral |
| `wf-catalog` (2,943) | resolving an evaluator catalog from a copy instead of the install | retarget the skills-root path |
| `wf-upstream` (1,247) | a project silently carrying a fix it cannot make | host-neutral issue ledger |
| `wf-seed` (567) | an evaluator addition never reaching the installed catalog | needed for the payload rollout |
| `wf-permissions` (245) | a permission grant that does nothing | stronger here: OpenCode permissions are enforced |

### Subsumed — CARRIED-runtime (the plugin replaces the script)

| Script | It prevents | Now lives in |
|---|---|---|
| `wf-code-eval` (311) | a code review that ran no loop guard and left no stamp | `plugin/` evaluator enforcement |
| `wf-web-grant` (439) | a fetching employee without the primary tool and its fallback | `opencode.json` permissions |
| `wf-model-lanes` (1,255) | a model-pinned file drifting off the lane's model | **DROP** — one model, inherited by every task (tracker Q3, resolved 2026-12-11). There is no lane and no pinned file, so there is nothing to keep in step |
| `wf-preflight` (409) | an audit refused by settings discovered mid-run | config check, much smaller here |
| `wf-bg-watch` (694) | a hung background shell reported as fine | session/background events |
| `wf-context` (428) | a spawn whose payload nobody measured | session context (Stage 5.6) |
| `wf-runlength` (380) | an agent hitting a context ceiling nobody saw coming | session metrics |
| `wf-settings-apply` (3,741) | — | **DROP.** It exists to write `.claude/settings.json`. There is no such file; `install` writes `opencode.json` |

### Org engine — DEFER (wave 4, gated on G5)

`wf-conform` (4,939), `wf-census` (1,275), `wf-apply` (1,180), `wf-ledger` (982), `wf-stamp`
(2,997), `wf-passages` (833), `wf-org-chart` (925), `wf-ratchet` (273), `wf-checkrun` (1,255),
`wf-skill-match` (416), `wf-companion` (1,426).

Combined ≈ 15,700 lines. Every one of them exists to design, validate, stamp, or advance a
**company**: handbooks, contracts, personnel records, cold reads. **Wave 4 is now closed row
by row in the tracker's § Wave 4**: `retire` and the `doctrine-auditor` are carried, the rest are
NOT-APPLICABLE with a host fact or OPEN with a named trigger. `wf-census` and `wf-conform`
in particular read a project's existing `.claude/` tree and grade it. On a greenfield OpenCode
install there is nothing to read yet; that is a different, smaller problem and it deserves its own
tracker, not a row in this one.

### Claude-migration machinery — DROP (recorded, with the fact)

| Script | Why it exists | Why it does not come across |
|---|---|---|
| `wf-claude-md` (479) | classifies every line of a project's `CLAUDE.md` by owner, to relocate and then delete it | The bridge **never writes** `CLAUDE.md` (tracker I2). The classifier survives only as a read-only input to `bridge/report.md` |
| `wf-remainder` (830) | the invocation manifest that makes a *reduction* of Claude skills a transform | Reductions exist to convert and delete existing skills; the bridge deletes nothing |
| `wf-prune` (2,541) | what a project's run scratch still needs | Scratch policy is `working-files`' job; no `.claude` scratch to prune |
| `wf-settings-apply` (3,741) | the producer for the one write a human must run by hand into `.claude/settings.json` | No settings file; replaced by `install` |
| `wf-companion` (1,426) | force-refresh the Core skill | `install`/`update` already carry the payload |
| `wf-due` (697) | "does this project need an audit after an update?" | There is no convert-then-audit cadence here |
| `wf-account-sync` (409) | copy the install between two Claude config dirs for a handoff | One OpenCode config root; no second install to sync |

DROP is a claim, not a shrug: each row names the mechanism that makes it needless. If the bridge
later needs one of them, this table is where to look, and the row changes with a reason.

## §3 The 35 top-level references

Doctrine. Mostly **IMPORT** — this is the "what the system knows" tier, and it is host-neutral
prose. The exceptions are the files whose subject *is* Claude:

| File | Verb | Disposition |
|---|---|---|
| `senses.md` (414) | The six senses, the jury, widening | **IMPORT**, Claude-specific passages rewritten → `owf/references/senses.md` (Stage 5.1) |
| `evaluators.md` (846) | code / text / security review | IMPORT |
| `verification.md` (533) | how an employee proves its own work | IMPORT |
| `enforcement.md` (337) | what can actually be enforced | IMPORT, then **rewrite the host claims** against `platform.md` |
| `passes.md` (304) | the optimization pass catalog | IMPORT (feeds wave 4) |
| `data-skills.md`, `records-ownership.md`, `discovery.md`, `invariants.md`, `personas.md`, `templates.md`, `session-artifact.md`, `procedure-for-procedures.md` | authoring doctrine | IMPORT |
| `directives.md` (696) | the user's directives | IMPORT — the immutable blocks the guard protects |
| `prior-art.md`, `principles.md`, `principles-history.md` | operating principles | IMPORT |
| `platform.md` (801) | **Claude Code's** measured facts | **DROP.** Replaced by a fresh `owf/platform.md` measured on OpenCode. Its *method* is the model; its *facts* are about a host we are leaving |
| `claude-md.md` (247) | `CLAUDE.md` as a context cost | DROP — the bridge cannot touch it |
| `legacy-markers.md` (393) | recognizing a predecessor system by what it emitted | DROP — no predecessor to detect |
| `conversion-taxonomy.md` (884), `conversion-department.md` (258) | what happens to each existing skill when converted | DROP — the bridge converts nothing |
| `scopes.md` (250) | Claude install scopes | **REWRITE** — OpenCode scopes differ (see tracker § living beside Claude) |
| `audit-setup.md`, `org-design.md`, `org-doctrine.md`, `org-chart-format.md`, `recruiter.md`, `recruit-seed.md`, `staging.md`, `handbook-templates.md`, `personnel-templates.md`, `org-config.template.md` | the org engine's doctrine | DEFER (wave 4), with three decided exceptions. **`audit-setup.md`'s four model and effort budget calls (0.4a–0.4d, `audit-setup.md:29-32`) are dropped, not deferred:** with one model inherited by every task there is nothing to ask, and the upstream itself measured these calls as the ones that rendered backwards and forced the user to walk setup in reverse (`audit-setup.md:119-126`). **`org-config.template.md`'s lane table (`:37-40`) is dropped with them**, along with its `effort` ladder. **`org-config.template.md` itself is now CARRIED as `owf/data/org-config.md` (tracker 10.1, provenance row): departments, tiers, role shapes, caps and the `org-setup` marker, with the model and effort machinery removed.** The rest of the org doctrine still defers to the rest of Stage 10 |

## §4 The 60 procedures

`references/procedures/*.md` — the human-facing command surface. Three groups:

| Group | Procedures | Disposition |
|---|---|---|
| **Host lifecycle** | `update`, `verify`, `version`, `hooks`, `checksums`, `wrap`, `preflight`, `intent-router` | **CARRIED**: `owf update/verify/version`, `owf hooks`, `owf checksums`, `owf release` (the `wrap` half) and `owf preflight`; `intent-router` is the routing table in `owf/commands/owf.md`. The tracker's § Wave 4 records each with its artifact |
| **HR / org** | `audit`, `org`, `handbook`, `hire`, `retire`, `split`, `review`, `amend`, `defect`, `ledger`, `roster`, `discharge`, `sweep`, `disband`, `model-map`, `principles` | DEFER (wave 4) |
| **Recovery** | `backup`, `restore`, `rollback` | DEFER — and simpler here: the bridge never mutates, so rollback has little to undo |

The audit procedure tree (`procedures/audit/**`, 32 step files) is entirely wave 4. The bridge's
`--review`/`--execute` is the *non-destructive shadow* of what `audit` does destructively.

## §5 The agents and the skills

### Agents

Seven in `workforce/agents/*/AGENT.md` (audit-panel roles), plus two bundled by `code-evaluator`,
plus two canary registrations that no longer ship (`manifest.txt:635-640`).

| Agent | Lines | Disposition |
|---|---|---|
| `content-classifier` | 164 | DEFER (audit panel) |
| `conversion-auditor` | 80 | DEFER — or DROP with the conversion doctrine |
| `doctrine-auditor` | 100 | CARRIED — useful standalone; rewrites fine here |
| `handbook-cold-reader` | 73 | DEFER (wave 4) |
| `headcount-skeptic` | 69 | DEFER (wave 4) |
| `provenance-analyst` | 139 | DEFER (wave 4) |
| `settings-scout` | 105 | BRIDGE — its read-only half becomes `bridge/census.py` |
| `code-design-advisor`, `deadcode-gardener` | — | CARRIED in Stage 2.3 (bundled by `code-evaluator`) |
| `wf-canary-a/b/c`, `wf-ceiling-probe`, `wf-model-canary` | retired | DROP — measurement fixtures from a removed mechanism (`manifest.txt:635-639`) |

Every CARRIED agent is rewritten: `tools:` frontmatter becomes `permissions` with real enforcement
(`mode: subagent`, `edit: deny`, `subagent: deny`), which the source could only *ask* for
(`/docs/agents`).

### The 13 sibling skills — the rollout the user named as priority

All 13 are **IMPORT** into `owf/skills/` at bare IDs, under `~/.config/opencode/skills/` (Stage 2).
A fourteenth, `decompile`, was added at source in 1.113.0 and carried on 2026-12-21 (tracker 2.10).
Its machine ledger is `${XDG_DATA_HOME:-$HOME/.local/share}/opencode-workforce/decompile/ledger.md`,
not claude-workforce's, so a machine with OpenCode and no Claude Code still grows one (user's
decision, 2026-12-21). It is never shared with the Claude install's ledger.
A fifteenth, `app-demo`, was added at source in 1.111.0 and carried on 2026-12-23 (tracker 13.4).

| Skill | Lines | References files | Note |
|---|---|---|---|
| `blueprint` | 208 | 0 | |
| `build-as-you-go` | 209 | 2 (+`scripts/check.py`) | ships a checker |
| `code-evaluator` | 88 | 13 | ships 2 agents |
| `handoff` | 255 | 0 | |
| `notebooklm-prep` | 113 | 2 | |
| `reconcile-memory` | 76 | 0 | |
| `records-code-map` | 112 | 0 | fronts `wf-map` (CARRIED-tool) |
| `security-evaluator` | 64 | 6 | |
| `shared-artifact` | 109 | 3 | |
| `text-eval` | 101 | 7 (+`bin/wf-text-scan`) | character pass is a script |
| `timezone` | 59 | 2 (+`bin/wf-timezone`) | writes `env.TZ`; here it is a shell hook (8.5) |
| `ui-design` | 87 | 6 | |
| `working-files` | 112 | 0 | |
| `decompile` | 154 | 4 (+`bin/wf-decompile-id`, 2 `scripts/` templates) | added 2026-12-21 from 2670d1d8 (1.113.0); own ledger under `opencode-workforce/` |

The `workforce` skill itself (`workforce/SKILL.md`) is the org engine's front door — DEFER, except
that the `/workforce` command name and the tracker's `workforce` skill are the routing shell the
payload needs now.

## §6 Install, records, assets

| Surface | Disposition |
|---|---|
| `install`, `install.ps1` | **REWRITE** — same two scopes, but destinations are `~/.config/opencode/` and `./.opencode/`; no `.claude` branch survives (I1/I3). `manifest.txt` grammar is inherited; the flag readers to keep in step are the analogue of `install`, `install.ps1`, `bin/sync`, `bin/pre-commit-version` (`manifest.txt:41-43`) |
| `workforce/.immutable.sha` | CARRIED-tool — integrity stamp for immutable blocks; the bridge's ownership record (I4) is its descendant |
| `workforce/changes/*.md` (177) | **IMPORT as source material, not as payload.** These are the defect record — the raw material for every `provenance.md` row. Read and cite; ship only an `owf/changes/` starting at 0.1.0 |
| `references/catalogs` | moved with the skills (each skill's `references/` **is** the catalog, `manifest.txt:231-235`); follows its skill |
| `assets/images/*` (16) | CARRIED into the README (tracker 9.1). MIT, the user's own project |
| Repo tooling not shipped (`bin/check` retired, `bin/sync`, `bin/gen-changes`, `bin/pre-commit-version`, `bin/baseline`) | DROP unless wave 4 rebuilds the release machinery; `bin/gen-changes` has a descendant in `bin/owf release` |

---

## The waves

The inventory feeds the tracker's stages. Nothing here adds work to wave 1 — it names what is
already planned and what is deliberately held back.

| Wave | Tracker stages | Feeds from the inventory | Gate |
|---|---|---|---|
| **1. Payload** | 1–2 | the 13 skills (§5), 2 evaluator agents, 5 commands, `install`, `verify` | none |
| **2. Bridge + measure** | 3–4 | `settings-scout` → bridge census (§5); `platform.md` rewritten fresh (§3) | P1–P9 |
| **3. Senses runtime** | 5–8 | the 14 hooks (§1) + 8 subsumed execs (§2) | G1, G2, G3 |
| **4. Org engine** | 9–10 | 11 exec scripts (§2), 10 references (§3), 3 procedures groups (§4), 6 agents (§5) | **G5** |

Wave 4 is not planned here on purpose. It is ~36k of the 52k lines, and its whole premise — read
an existing `.claude/` tree and convert it — is the premise the bridge rejects. If G5 says yes, it
gets its own tracker written against measured facts, after the runtime proves the senses work.

## Verification of this inventory

The 254 manifest rows partition exactly, by flag and by directory. Parsing `manifest.txt` and
counting `(flag, top-level dir)` gives:

```
plain   references   95      sibling       skills    39
plain   changes      54      exec          bin       32
plain   agents        7      hook          bin       14
plain   SKILL.md      1      exec-sibling  skills     3
plain   .immutable.sha 1     agent         skills     2
retired canary        5      retired       output-styles 1
                          ────────────────────────────
                          95+54+7+1+1+5 + 39+32+14+3+2+1 = 254
```

| Check | Command | Passes when |
|---|---|---|
| Every row is in a §1–§6 group | the parse above | the ten cells sum to 254, and each cell is named in a section |
| No file double-counted | the same parse, disjoint by path | no path appears twice |
| Counts match the tree | `ls workforce/bin \| wc -l`, `ls -d workforce/skills/*/`, etc. | 46 bin, 13 skills, 7 agents, 35 refs, 60 procedures, 177 changes, 16 images — as tabled |
| Every DROP names a reason | read §2 drop table | each row names a host fact or a replacing artifact |
| Every CARRIED names a destination | grep §1–§5 | each names a file or a tracker item |
| No row left unclassified | compare the 254 against the union of §1–§6 | zero remainder |

Nothing in this file executes, and nothing it describes is built. It is a plan, checked by the
commands above and by reading the cited lines.

## Open questions

1. **Is `wf-conform`'s decidable half wanted before wave 4?** Its handbook checks are useless
   without handbooks, but its *frontmatter* and *path* checks validate any markdown, and the bridge
   could reuse them. Recommend: extract the host-neutral checks into wave 2 as a lint, leave the
   contract checks deferred.
2. **`wf-map` and `records-code-map`.** The skill fronts a generated map. Confirm the skill still
   earns its place when OpenCode's own search is in the toolset, or fold the skill into the plugin.
3. **`wf-permissions` gains strength here; `wf-model-lanes` does not come at all.** OpenCode enforces
   permissions and resolves model IDs, so `wf-permissions` becomes a validator over real config rather
   than prose over a settings file. `wf-model-lanes` loses its subject: with one model inherited by
   every task, a lane table is a second copy of a fact the session already holds. Worth a dedicated
   `owf doctor` section in wave 1 rather than wave 3.
4. **The 177-vs-54 changelog gap** (above). Confirm it is upstream bookkeeping before importing the
   changelog as source material, so a provenance row cites a real entry.
5. **Canary fixture.** The source shipped measurement canaries that no longer exist. If wave 4
   needs a canary, it is written fresh against OpenCode, never resurrected.

## Risks in this inventory itself

| Risk | Effect | Mitigation |
|---|---|---|
| Disposition from a docstring, not a full read | A script is mis-bucketed | Pass 2 reads the file it carries; the drop table is where a wrong call is visible |
| "Host-neutral" assumed, not measured | A helper carries a `.claude` path | `tests/test_manifest.py` grep gate (tracker I3), plus a path check per CARRIED-tool row |
| Org engine dismissed too fast | Wave 4 is bigger than G5 implies | G5 is a real decision, not a formality; the defer table names every deferred file so the size is known |
| A rule lost with no not-applicable entry | Silent amnesia — the failure this file exists to prevent | The stopping rule: three states, no fourth |
