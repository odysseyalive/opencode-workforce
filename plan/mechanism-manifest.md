# Mechanism manifest: claude-workforce → opencode-workforce

> **Style note.** This file quotes the source's own docstrings and headings, so it keeps
> their punctuation, including em and en dashes. The text scan is a style gate on authored
> prose; rewriting quoted source text here would break the citation. Authored pages hold the
> scan.

**Rule-level counterpart to `plan/conversion-inventory.md`.** That file disposes of the
254 manifest rows at *file* level (CARRIED / NOT-APPLICABLE / OPEN). This file records
the named mechanisms *inside* those files. A file is **not carried** until its rows here
are bound to a port target; a file-level CARRIED row with unbound mechanism rows below is
a claim the conversion has not yet earned.

Source pinned at `~/lab/claude-workforce` commit `9f97ce96` (2026-12-08), version 1.110.0.
Every line count and range below is produced by the extraction rules in § Method, never by
reading. No interpretation is added: the description column is copied or tightly trimmed
from the source's own docstring or comment text.

## Method (so every row is reproducible)

- **Inventory:** every file under `workforce/bin`, `workforce/references`, `workforce/skills`,
  `workforce/agents`, plus the top-level `install`, `install.ps1` and `manifest.txt`.
  Line counts use `wc -l` semantics (count of `\n`). `workforce/commands` does not exist;
  the source's command surface is `workforce/references/procedures/*.md`, inventoried here.
  `workforce/bin/__pycache__/` (14 gitignored `.pyc`) is build output and is excluded.
- **Python executables:** `ast.parse`; one row per `def` / `class` / class method / nested
  function, labelled with its dotted name, range `lineno`–`end_lineno` (decorators included).
  The description is the first sentence of `ast.get_docstring`; `(no docstring)` means the
  node has none.
- **Section blocks:** a line matching `# ─────────────────…` opens a block; its range runs to
  the line before the next such marker (or EOF), and its title is the first comment line after
  the marker. Ranges overlap the definitions inside the block by design: one cites a section,
  the other cites a definition.
- **Markdown:** one row per ATX heading, range = heading line to the line before the next
  heading of the same or higher level. Description = the first prose sentence in that section,
  skipping blanks, fences, tables, HTML comments and nested headings. A heading inside a
  fenced ```markdown block is recorded and marked `[fenced]`; one inside an untagged or
  non-markdown fence is not a heading. The file's own purpose line above each table comes
  from YAML `description:` or the first body sentence.
- **`install` / `install.ps1`:** shell/PowerShell function definitions with their contiguous
  leading comment; `install`'s `# ── Title ──` markers are also recorded as sections.
- **`manifest.txt`:** the documented flag vocabulary, each row from its header definition.
- **Assets:** the two HTML fragments under `skills/` are inventory-only; their purpose is
  the first sentence of the file's own opening comment, and they carry no mechanism table
  because no named mechanism exists in them.
- Description cells longer than 240 characters are clipped at a word boundary and marked `…`.

The **port target** column is deliberately empty. A later pass fills it; until then the row
is unbound.

---

## Inventory

| path | lines | kind |
|---|---|---|
| `workforce/bin/wf-account-sync` | 409 | executable (python3) |
| `workforce/bin/wf-apply` | 1180 | executable (python3) |
| `workforce/bin/wf-artifact-style` | 693 | executable (python3) |
| `workforce/bin/wf-bash-stdin` | 272 | executable (python3) |
| `workforce/bin/wf-bg-watch` | 694 | executable (python3) |
| `workforce/bin/wf-catalog` | 2943 | executable (python3) |
| `workforce/bin/wf-census` | 1275 | executable (python3) |
| `workforce/bin/wf-changes` | 182 | executable (python3) |
| `workforce/bin/wf-checkrun` | 1255 | executable (python3) |
| `workforce/bin/wf-chooser` | 446 | executable (python3) |
| `workforce/bin/wf-claude-md` | 479 | executable (python3) |
| `workforce/bin/wf-code-eval` | 311 | executable (python3) |
| `workforce/bin/wf-code-origin` | 276 | executable (python3) |
| `workforce/bin/wf-companion` | 1426 | executable (python3) |
| `workforce/bin/wf-conform` | 4939 | executable (python3) |
| `workforce/bin/wf-context` | 428 | executable (python3) |
| `workforce/bin/wf-dispatch-guard` | 397 | executable (python3) |
| `workforce/bin/wf-due` | 697 | executable (python3) |
| `workforce/bin/wf-frontmatter` | 553 | executable (python3) |
| `workforce/bin/wf-heal` | 1316 | executable (python3) |
| `workforce/bin/wf-ledger` | 982 | executable (python3) |
| `workforce/bin/wf-live` | 629 | executable (python3) |
| `workforce/bin/wf-map` | 672 | executable (python3) |
| `workforce/bin/wf-memory` | 429 | executable (python3) |
| `workforce/bin/wf-model-lanes` | 1255 | executable (python3) |
| `workforce/bin/wf-org-chart` | 925 | executable (python3) |
| `workforce/bin/wf-org-sync` | 859 | executable (python3) |
| `workforce/bin/wf-passages` | 833 | executable (python3) |
| `workforce/bin/wf-permissions` | 245 | executable (python3) |
| `workforce/bin/wf-preflight` | 409 | executable (python3) |
| `workforce/bin/wf-protect-directives` | 227 | executable (python3) |
| `workforce/bin/wf-prune` | 2541 | executable (python3) |
| `workforce/bin/wf-ratchet` | 273 | executable (python3) |
| `workforce/bin/wf-remainder` | 830 | executable (python3) |
| `workforce/bin/wf-runlength` | 380 | executable (python3) |
| `workforce/bin/wf-seed` | 567 | executable (python3) |
| `workforce/bin/wf-settings-apply` | 3741 | executable (python3) |
| `workforce/bin/wf-skill-match` | 416 | executable (python3) |
| `workforce/bin/wf-stamp` | 2997 | executable (python3) |
| `workforce/bin/wf-task-tag` | 5164 | executable (python3) |
| `workforce/bin/wf-turn-budget` | 1373 | executable (python3) |
| `workforce/bin/wf-turn-ledger` | 577 | executable (python3) |
| `workforce/bin/wf-upstream` | 1247 | executable (python3) |
| `workforce/bin/wf-web-grant` | 439 | executable (python3) |
| `workforce/bin/wf-webfetch-guard` | 90 | executable (python3) |
| `workforce/bin/wf-widen` | 3959 | executable (python3) |
| `workforce/references/audit-setup.md` | 1504 | reference markdown |
| `workforce/references/claude-md.md` | 247 | reference markdown |
| `workforce/references/conversion-department.md` | 258 | reference markdown |
| `workforce/references/conversion-taxonomy.md` | 884 | reference markdown |
| `workforce/references/data-skills.md` | 283 | reference markdown |
| `workforce/references/deferred.md` | 353 | reference markdown |
| `workforce/references/directives.md` | 696 | reference markdown |
| `workforce/references/discovery.md` | 197 | reference markdown |
| `workforce/references/enforcement.md` | 337 | reference markdown |
| `workforce/references/evaluators.md` | 846 | reference markdown |
| `workforce/references/handbook-templates.md` | 715 | reference markdown |
| `workforce/references/invariants.md` | 374 | reference markdown |
| `workforce/references/legacy-markers.md` | 393 | reference markdown |
| `workforce/references/org-chart-format.md` | 417 | reference markdown |
| `workforce/references/org-config.template.md` | 664 | reference markdown |
| `workforce/references/org-design.md` | 410 | reference markdown |
| `workforce/references/org-doctrine.md` | 116 | reference markdown |
| `workforce/references/passes.md` | 304 | reference markdown |
| `workforce/references/personas.md` | 95 | reference markdown |
| `workforce/references/personnel-templates.md` | 557 | reference markdown |
| `workforce/references/platform.md` | 801 | reference markdown |
| `workforce/references/principles-history.md` | 44 | reference markdown |
| `workforce/references/principles.md` | 169 | reference markdown |
| `workforce/references/prior-art.md` | 132 | reference markdown |
| `workforce/references/procedure-for-procedures.md` | 442 | reference markdown |
| `workforce/references/procedures/amend.md` | 232 | reference markdown |
| `workforce/references/procedures/audit.md` | 408 | reference markdown |
| `workforce/references/procedures/audit/modes.md` | 51 | reference markdown |
| `workforce/references/procedures/audit/step-0-setup-gates.md` | 68 | reference markdown |
| `workforce/references/procedures/audit/step-1-survey.md` | 228 | reference markdown |
| `workforce/references/procedures/audit/step-1b-census.md` | 200 | reference markdown |
| `workforce/references/procedures/audit/step-1c-objective.md` | 79 | reference markdown |
| `workforce/references/procedures/audit/step-2-design.md` | 143 | reference markdown |
| `workforce/references/procedures/audit/step-3-dispositions.md` | 273 | reference markdown |
| `workforce/references/procedures/audit/step-4-chain-of-command.md` | 189 | reference markdown |
| `workforce/references/procedures/audit/step-4b-canary.md` | 51 | reference markdown |
| `workforce/references/procedures/audit/step-5-author.md` | 139 | reference markdown |
| `workforce/references/procedures/audit/step-5-iface.md` | 60 | reference markdown |
| `workforce/references/procedures/audit/step-5-stamp.md` | 319 | reference markdown |
| `workforce/references/procedures/audit/step-5c-recruit-remediate.md` | 128 | reference markdown |
| `workforce/references/procedures/audit/step-5d-doctrine-refresh.md` | 339 | reference markdown |
| `workforce/references/procedures/audit/step-5e-sources-seam.md` | 58 | reference markdown |
| `workforce/references/procedures/audit/step-5f-calibrate.md` | 73 | reference markdown |
| `workforce/references/procedures/audit/step-5g-edges.md` | 49 | reference markdown |
| `workforce/references/procedures/audit/step-5h-pre-simplification-heal.md` | 119 | reference markdown |
| `workforce/references/procedures/audit/step-6-e-evaluator-seed.md` | 57 | reference markdown |
| `workforce/references/procedures/audit/step-6-execute.md` | 186 | reference markdown |
| `workforce/references/procedures/audit/step-6-f-evaluator-retire.md` | 115 | reference markdown |
| `workforce/references/procedures/audit/step-6-g-pin-guard-retired.md` | 64 | reference markdown |
| `workforce/references/procedures/audit/step-6-h-hooks.md` | 97 | reference markdown |
| `workforce/references/procedures/audit/step-6-k-memory.md` | 70 | reference markdown |
| `workforce/references/procedures/audit/step-6-m-model-pins.md` | 71 | reference markdown |
| `workforce/references/procedures/audit/step-6-s-reduce-and-stage.md` | 115 | reference markdown |
| `workforce/references/procedures/audit/step-6a-canary-reattempt.md` | 54 | reference markdown |
| `workforce/references/procedures/audit/step-6b-discharge.md` | 223 | reference markdown |
| `workforce/references/procedures/audit/step-6c-sweep.md` | 211 | reference markdown |
| `workforce/references/procedures/audit/step-6d-reap.md` | 47 | reference markdown |
| `workforce/references/procedures/audit/step-6p-curate-brief.md` | 83 | reference markdown |
| `workforce/references/procedures/audit/step-6p-prune.md` | 223 | reference markdown |
| `workforce/references/procedures/audit/step-7-close.md` | 362 | reference markdown |
| `workforce/references/procedures/backup.md` | 143 | reference markdown |
| `workforce/references/procedures/checksums.md` | 259 | reference markdown |
| `workforce/references/procedures/defect.md` | 108 | reference markdown |
| `workforce/references/procedures/disband.md` | 145 | reference markdown |
| `workforce/references/procedures/discharge.md` | 194 | reference markdown |
| `workforce/references/procedures/handbook.md` | 457 | reference markdown |
| `workforce/references/procedures/hire.md` | 508 | reference markdown |
| `workforce/references/procedures/hooks.md` | 861 | reference markdown |
| `workforce/references/procedures/intent-router.md` | 111 | reference markdown |
| `workforce/references/procedures/ledger.md` | 118 | reference markdown |
| `workforce/references/procedures/model-map.md` | 147 | reference markdown |
| `workforce/references/procedures/org.md` | 937 | reference markdown |
| `workforce/references/procedures/preflight.md` | 85 | reference markdown |
| `workforce/references/procedures/principles.md` | 97 | reference markdown |
| `workforce/references/procedures/restore.md` | 96 | reference markdown |
| `workforce/references/procedures/retire.md` | 109 | reference markdown |
| `workforce/references/procedures/review.md` | 196 | reference markdown |
| `workforce/references/procedures/rollback.md` | 55 | reference markdown |
| `workforce/references/procedures/roster.md` | 49 | reference markdown |
| `workforce/references/procedures/split.md` | 229 | reference markdown |
| `workforce/references/procedures/sweep.md` | 245 | reference markdown |
| `workforce/references/procedures/update.md` | 378 | reference markdown |
| `workforce/references/procedures/verify.md` | 938 | reference markdown |
| `workforce/references/procedures/version.md` | 52 | reference markdown |
| `workforce/references/procedures/wrap.md` | 122 | reference markdown |
| `workforce/references/records-ownership.md` | 119 | reference markdown |
| `workforce/references/recruit-seed.md` | 127 | reference markdown |
| `workforce/references/recruiter.md` | 269 | reference markdown |
| `workforce/references/scopes.md` | 250 | reference markdown |
| `workforce/references/senses.md` | 414 | reference markdown |
| `workforce/references/session-artifact.md` | 83 | reference markdown |
| `workforce/references/staging.md` | 657 | reference markdown |
| `workforce/references/templates.md` | 322 | reference markdown |
| `workforce/references/verification.md` | 533 | reference markdown |
| `workforce/references/version.md` | 62 | reference markdown |
| `workforce/skills/blueprint/SKILL.md` | 208 | skill markdown |
| `workforce/skills/build-as-you-go/SKILL.md` | 209 | skill markdown |
| `workforce/skills/build-as-you-go/scripts/check.py` | 201 | skill executable |
| `workforce/skills/code-evaluator/SKILL.md` | 88 | skill markdown |
| `workforce/skills/code-evaluator/agents/code-design-advisor/AGENT.md` | 95 | skill markdown |
| `workforce/skills/code-evaluator/agents/deadcode-gardener/AGENT.md` | 64 | skill markdown |
| `workforce/skills/code-evaluator/references/additions.md` | 173 | skill markdown |
| `workforce/skills/code-evaluator/references/cross-file-detection.md` | 248 | skill markdown |
| `workforce/skills/code-evaluator/references/gotchas.md` | 76 | skill markdown |
| `workforce/skills/code-evaluator/references/guards.md` | 59 | skill markdown |
| `workforce/skills/code-evaluator/references/mistake-taxonomy.md` | 137 | skill markdown |
| `workforce/skills/code-evaluator/references/native-tool-map.md` | 47 | skill markdown |
| `workforce/skills/code-evaluator/references/version.md` | 69 | skill markdown |
| `workforce/skills/handoff/SKILL.md` | 255 | skill markdown |
| `workforce/skills/notebooklm-prep/SKILL.md` | 113 | skill markdown |
| `workforce/skills/notebooklm-prep/references/copy-boxes.html` | 69 | skill asset |
| `workforce/skills/reconcile-memory/SKILL.md` | 76 | skill markdown |
| `workforce/skills/records-code-map/SKILL.md` | 112 | skill markdown |
| `workforce/skills/security-evaluator/SKILL.md` | 64 | skill markdown |
| `workforce/skills/security-evaluator/references/cross-file-detection.md` | 68 | skill markdown |
| `workforce/skills/security-evaluator/references/guards.md` | 80 | skill markdown |
| `workforce/skills/security-evaluator/references/native-tool-map.md` | 63 | skill markdown |
| `workforce/skills/security-evaluator/references/security-taxonomy.md` | 220 | skill markdown |
| `workforce/skills/security-evaluator/references/version.md` | 45 | skill markdown |
| `workforce/skills/shared-artifact/SKILL.md` | 109 | skill markdown |
| `workforce/skills/shared-artifact/references/house-style.md` | 174 | skill markdown |
| `workforce/skills/shared-artifact/references/template.html` | 432 | skill asset |
| `workforce/skills/text-eval/SKILL.md` | 101 | skill markdown |
| `workforce/skills/text-eval/bin/wf-text-scan` | 398 | skill executable |
| `workforce/skills/text-eval/references/additions.md` | 219 | skill markdown |
| `workforce/skills/text-eval/references/human-markers.md` | 16 | skill markdown |
| `workforce/skills/text-eval/references/text-tells.md` | 275 | skill markdown |
| `workforce/skills/text-eval/references/version.md` | 59 | skill markdown |
| `workforce/skills/timezone/SKILL.md` | 59 | skill markdown |
| `workforce/skills/timezone/bin/wf-timezone` | 720 | skill executable |
| `workforce/skills/ui-design/SKILL.md` | 87 | skill markdown |
| `workforce/skills/ui-design/references/design-quality-catalog.md` | 745 | skill markdown |
| `workforce/skills/ui-design/references/direction.md` | 381 | skill markdown |
| `workforce/skills/ui-design/references/ergonomics-catalog.md` | 734 | skill markdown |
| `workforce/skills/ui-design/references/rendered-checks.md` | 116 | skill markdown |
| `workforce/skills/ui-design/references/version.md` | 47 | skill markdown |
| `workforce/skills/working-files/SKILL.md` | 112 | skill markdown |
| `workforce/agents/content-classifier/AGENT.md` | 164 | agent definition |
| `workforce/agents/conversion-auditor/AGENT.md` | 80 | agent definition |
| `workforce/agents/doctrine-auditor/AGENT.md` | 100 | agent definition |
| `workforce/agents/handbook-cold-reader/AGENT.md` | 73 | agent definition |
| `workforce/agents/headcount-skeptic/AGENT.md` | 69 | agent definition |
| `workforce/agents/provenance-analyst/AGENT.md` | 139 | agent definition |
| `workforce/agents/settings-scout/AGENT.md` | 105 | agent definition |
| `install` | 1303 | top-level installer/manifest |
| `install.ps1` | 1074 | top-level installer/manifest |
| `manifest.txt` | 697 | top-level manifest |

Totals: **193 files**, **89554 lines** under the inventoried surface.

Top-level documents outside the requested surface, recorded for orientation only:
`README.md` (302), `COMMANDS.md` (255), `DOCTRINE.md` (516), `DEVELOPMENT.md` (2682).

---

## Mechanism tables

### `workforce/bin/` — executable logic

#### `workforce/bin/wf-account-sync` (409 lines)

Purpose: wf-account-sync — bring a second Claude account's workforce install up to date from another account's, and name the Claude accounts on this machine. wf-account-sync --from <config dir> [--to <config dir>] wf-account-sync --from <config …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `store_name` (def) | 78–81 | Claude Code's `projects/` directory name for a project path (heuristic, observed: `/` and `.` become `-`, as `wf-runlength.store_name` records). | |
| `account_dir` (def) | 84–93 | path` resolved, when it is a directory directly in $HOME named `.claude*`; else None. | |
| `config_dirs` (def) | 96–117 | Every Claude config dir on this machine, resolved and sorted: each `~/.claude*` directory holding `projects/` or `skills/`, plus `$CLAUDE_CONFIG_DIR` wherever it is. | |
| `memory_dirs` (def) | 120–145 | [(config dir, project path, memory dir rel to the config dir)] for `root` and each of its ancestors below `/`, in every config dir, where that memory folder exists. | |
| `has_link` (def) | 148–157 | True when any component of `root/rel` below `root` is a symlink. | |
| `walk` (def) | 160–173 | Every regular file under `root/rel_dir`, as paths relative to `root`. | |
| `read_record` (def) | 176–179 | (no docstring) | |
| `recorded` (def) | 182–192 | The record's rows under `src`, relative to it, outside skills/workforce itself. | |
| `read_regular` (def) | 195–216 | (bytes, stat) of the regular file at `path`, or None. | |
| `same_bytes` (def) | 219–221 | (no docstring) | |
| `plan` (def) | 224–261 | [(action, why, rel)] for every file in `wanted`. | |
| `place` (def) | 264–293 | Write `data` to `dest` through a NEW temp file beside it, then rename over. | |
| `copy_in` (def) | 296–301 | Copy the regular file at `s` to `d`, refusing when `s` is no longer one. | |
| `main` (def) | 304–405 | (no docstring) | |

#### `workforce/bin/wf-apply` (1180 lines)

Purpose: wf-apply — the auto-apply mechanism for the optimization pass catalog. wf-apply --root <tree> DISPLAY: print the exact edit, change nothing wf-apply --root <tree> --execute apply every AUTO pass, reversal written first wf-apply --root …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `read` (def) | 78–83 | (no docstring) | |
| `_load` (def) | 86–95 | Import a sibling shipped script (they carry no .py extension). | |
| `succeeded_owners` (def) | 102–111 | Skills whose capability workforce has DECLARED ITSELF the successor to. | |
| `detect_dead_hooks` (def) | 115–150 | Registrations whose command resolves to nothing. | |
| `apply_dead_hooks` (def) | 153–210 | Remove each REMOVABLE registration, recording the prior entry for disband. | |
| `recorded_on` (def) | 252–263 | The harness version `platform-local.md` says it was measured on, or None. | |
| `detect_stale_canaries` (def) | 266–293 | (no docstring) | |
| `apply_stale_canaries` (def) | 296–320 | (no docstring) | |
| `detect_claude_md` (def) | 334–343 | (no docstring) | |
| `apply_claude_md` (def) | 346–366 | (no docstring) | |
| `detect_dead_scripts` (def) | 370–371 | (no docstring) | |
| `_opt` (def) | 466–479 | Value of `--name V`. | |
| `_split_result` (def) | 482–493 | PASS: evidence` → ("PASS", "evidence"). | |
| `measured_on` (def) | 496–518 | The running harness version. | |
| `render_local` (def) | 521–567 | The exact bytes. | |
| `render_local.row` (def) | 523–528 | (no docstring) | |
| `record_canary` (def) | 570–645 | Write `platform-local.md` from the measured canary inputs. | |
| `shipped_tier_limit` (def) | 682–687 | TIER-LIMIT from the shipped `platform.md` header, or None. | |
| `canary_definitions` (def) | 690–740 | The four sessions of one attempt: name -> (main agent, --agents object). | |
| `canary_definitions.lead` (def) | 702–707 | (no docstring) | |
| `canary_definitions.root` (def) | 709–713 | (no docstring) | |
| `parse_stream` (def) | 743–823 | One `--output-format stream-json` run -> what the harness recorded. | |
| `parse_stream.spawn` (def) | 766–769 | (no docstring) | |
| `tool_names` (def) | 826–838 | A self-reported tool list -> the set of names, or None when it is not a list. | |
| `_by_type` (def) | 841–842 | (no docstring) | |
| `_own_words` (def) | 845–849 | An agent's final words: its reply to the spawner, else its last forwarded text. | |
| `c2_verdict` (def) | 852–874 | (verdict, evidence) from two parsed runs. | |
| `c1_verdict` (def) | 877–913 | (verdict, evidence, measured limit) from the parsed chain run. | |
| `_same_model` (def) | 916–918 | (no docstring) | |
| `phase_d_verdict` (def) | 921–935 | (outcome, evidence) — ADVISORY. | |
| `_kill` (def) | 938–946 | (no docstring) | |
| `_session_roots` (def) | 953–956 | The two places a headless child keeps per-session state, as glob stems. | |
| `_listing` (def) | 959–960 | (no docstring) | |
| `sweep_child_sessions` (def) | 963–988 | Remove what the canary's OWN children left, and nothing else. | |
| `canary_attempt` (def) | 991–1043 | Launch the four sessions together and read them. | |
| `run_canary` (def) | 1046–1100 | Measure C1, C2 and Phase D on this host; on PASS, record through --record-canary. | |
| `main` (def) | 1103–1176 | (no docstring) | |

#### `workforce/bin/wf-artifact-style` (693 lines)

Purpose: wf-artifact-style — PreToolUse hook on the `Artifact` tool: the house style for every shareable online artifact arrives before the page is written, and a page that would be unreadable in one of the two themes is refused before it is …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `stylesheets` (def) | 309–321 | Every `<style>` block's contents joined, or the whole document when there is none. | |
| `css_blocks` (def) | 324–358 | (selectors, declarations, preludes) for the whole sheet, walked with `str.find`. | |
| `any_rule` (def) | 361–370 | True when some rule's selector matches, and its declarations match too when asked. | |
| `floor_failures` (def) | 373–407 | (denials, advisories). | |
| `follows_playbook` (def) | 410–413 | True when the page carries `<meta name="wf-playbook" content="build-as-you-go">`. | |
| `safe_name` (def) | 426–427 | (no docstring) | |
| `_injected` (def) | 430–443 | wf-task-tag`'s INJECTED, the measured set of harness text that arrives as a user row. | |
| `_row_text` (def) | 446–501 | The text of one transcript row IF a person typed it, else None. | |
| `user_words` (def) | 504–524 | The messages the USER typed in this transcript that could name Docs, oldest first. | |
| `negated_mention` (def) | 527–551 | True when the words of a clause, ending just before a Docs mention, refuse it. | |
| `asks_for_docs` (def) | 554–564 | True when this one message asks for Docs: the Docs skill typed as a command, or a DOCS_ASKED match whose clause does not refuse it (`negated_mention`). | |
| `user_asked_for_docs` (def) | 567–578 | True when the user's own words in this session make Docs the destination. | |
| `docs_birth` (def) | 581–594 | True when this call creates a new Claude Docs document. | |
| `emit` (def) | 597–598 | (no docstring) | |
| `context` (def) | 601–603 | (no docstring) | |
| `deny` (def) | 606–609 | (no docstring) | |
| `main` (def) | 612–686 | (no docstring) | |

#### `workforce/bin/wf-bash-stdin` (272 lines)

Purpose: wf-bash-stdin — PreToolUse hook on Bash: no command runs with a stdin nothing will close.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `noted_once` (def) | 87–101 | True the first time this agent in this session is told; False after that. | |
| `_own` (def) | 109–111 | True when `st` (an lstat) is a `kind` this user owns. | |
| `task_file` (def) | 114–161 | The output file the host writes background shell `sid` to, or "". | |
| `stop_line` (def) | 164–167 | wf-widen`'s stop line for this shell, so the two never say different things. | |
| `backgrounded` (def) | 170–184 | The PostToolUse note for a backgrounded command that holds `<`, or None. | |
| `bg_watch` (def) | 187–196 | wf-bg-watch`, loaded only when some session has backgrounded a shell, since its flag directory exists only then. | |
| `_load` (def) | 199–211 | (no docstring) | |
| `watch_backgrounded` (def) | 214–226 | EVERY backgrounded shell gets one liveness watcher, `<` or not (`wf-bg-watch`). | |
| `stalled` (def) | 229–235 | The STALLED flags this agent has not been told about yet, or "". | |
| `decide` (def) | 238–257 | The hook's output for one payload, or None. | |
| `main` (def) | 260–268 | (no docstring) | |

#### `workforce/bin/wf-bg-watch` (694 lines)

Purpose: wf-bg-watch — a background shell that hangs is reported as STALLED, with what it is blocked on.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_env_int` (def) | 73–77 | (no docstring) | |
| `_flat` (def) | 98–101 | One line of untrusted text (a command, a process name, a line of output), at most `n` characters, with backticks made quotes so it cannot close the span it is quoted in. | |
| `_span` (def) | 104–109 | (no docstring) | |
| `_owned` (def) | 113–118 | (no docstring) | |
| `uid_base` (def) | 121–128 | The `claude-<uid>` directory an output file sits under, or None. | |
| `flag_dir` (def) | 131–138 | (no docstring) | |
| `flag_dirs` (def) | 141–149 | (no docstring) | |
| `_excl` (def) | 152–161 | Create `path` once, never through a link (CWE-59). | |
| `_read_json` (def) | 164–172 | (no docstring) | |
| `_write_json` (def) | 175–178 | (no docstring) | |
| `_read` (def) | 182–187 | (no docstring) | |
| `_stat` (def) | 190–200 | (no docstring) | |
| `_ps_rows` (def) | 203–224 | Every process from `ps`, where there is no /proc. | |
| `_have_proc` (def) | 227–228 | (no docstring) | |
| `all_procs` (def) | 231–244 | (no docstring) | |
| `tree` (def) | 247–260 | The root process and every descendant, or [] when the root is gone or was reused. | |
| `_io` (def) | 263–272 | (no docstring) | |
| `_fds` (def) | 275–287 | (no docstring) | |
| `holder` (def) | 290–311 | The root of the processes that hold `path` open on stdout or stderr: the shell the host started for the command (it is a session leader whose fds 1 and 2 are that file). | |
| `snapshot` (def) | 315–320 | (no docstring) | |
| `active` (def) | 323–336 | Why the tree moved between two samples, or None when it did not. | |
| `_sockets` (def) | 339–352 | Inodes of `kind` sockets (`tcp`, `tcp6`, `unix`) in state `want`, with the remote end. | |
| `_remote` (def) | 355–363 | (no docstring) | |
| `excused` (def) | 366–397 | Why this idle tree is idle by design, or None. | |
| `diagnose` (def) | 400–447 | What the stalled tree is blocked on, as short lines of fact. | |
| `output_tail` (def) | 450–457 | (no docstring) | |
| `_paths` (def) | 461–462 | (no docstring) | |
| `clear` (def) | 465–471 | (no docstring) | |
| `notify` (def) | 474–488 | (no docstring) | |
| `step` (def) | 491–523 | Sample once. | |
| `watch` (def) | 526–549 | (no docstring) | |
| `sample` (def) | 552–566 | One `step` against a saved state, the fixture seam: the state names its spec, and the flag is written beside the state file and printed. | |
| `start` (def) | 570–598 | Launch the one watcher for a backgrounded Bash call. | |
| `_alive` (def) | 601–609 | (no docstring) | |
| `render` (def) | 632–645 | (no docstring) | |
| `pending` (def) | 648–676 | Every STALLED flag this recipient has not been told yet, as context text, or "". | |
| `main` (def) | 679–687 | (no docstring) | |

#### `workforce/bin/wf-catalog` (2943 lines)

Purpose: wf-catalog — resolve an evaluator catalog, from the install rather than from a copy. wf-catalog --root <tree> every kind: where it resolved, version, size wf-catalog --root <tree> --kind text --path the resolved directory, one line, for …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `design_record` (def) | 142–147 | The project's design record for `kind`, or None. | |
| `slurp` (def) | 184–189 | (no docstring) | |
| `config_root` (def) | 192–196 | Personal config root. | |
| `scopes_collapse` (def) | 199–211 | Are `<root>/.claude` and the personal config root the SAME directory? | |
| `walk_up_to_project` (def) | 214–241 | The nearest directory at or above `start` carrying a `.claude/`, or None. | |
| `install_candidates` (def) | 244–260 | Ordered places the shipped catalogs can live, in the SAME order and for the same reasons as `wf-seed._slot_candidates` — project install, maintainer source tree, then personal install. | |
| `install_dir` (def) | 263–324 | The shipped corpus for `kind`, or None when workforce is installed nowhere. | |
| `additions_file` (def) | 327–364 | The shipped additions slot for `kind`, or None. | |
| `corpus_bearing` (def) | 373–394 | Does this directory still hold catalog content, as opposed to only its shell? | |
| `installer_owned` (def) | 397–423 | Did a run of `install` write this evaluator skill, by its own record? | |
| `project_skill_dir` (def) | 426–454 | The project's own evaluator skill directory — corpus or not — or None. | |
| `project_dir` (def) | 457–479 | The project's OWN copy of this catalog — never a shipped skill — or None. | |
| `project_anchors` (def) | 482–506 | Every project house-rules file for `kind`, as `[(label, path)]`, in skill-name order. | |
| `catalog_files` (def) | 509–523 | Markdown in a catalog directory, recursively, sorted. | |
| `anchor_version` (def) | 526–538 | The integer a catalog stamps itself with, or None when it carries no anchor. | |
| `anchor_version_in` (def) | 541–548 | The integer a single FILE stamps itself with, or None. | |
| `seeded_version` (def) | 562–581 | The additions version a project COPY carries, or None when it carries none. | |
| `corpus_files` (def) | 584–594 | Every file a reader of this corpus reads: the catalog directory, plus the shipped additions slot when the answer came from the install. | |
| `norm` (def) | 597–619 | A corpus file reduced to the form two copies of the SAME shipped file share. | |
| `install_index` (def) | 622–654 | The shipped corpus for `kind`, indexed BOTH ways: by basename, and by NORMALISED CONTENT. | |
| `shipped_content_match` (def) | 657–671 | Does ANY file in this copy carry content the install already ships for `kind`? | |
| `corpus_pairs` (def) | 674–719 | (project_file, install_file, identical) for every file in the copy that the install also ships under the same basename, plus the copy's files that match nothing. | |
| `all_files` (def) | 722–734 | EVERY file in a copy, not just markdown and not excluding `hooks/`. | |
| `has_user_span` (def) | 737–746 | The first file carrying the user's own words, by path relative to `d`. | |
| `resolve` (def) | 749–813 | Where this project reads `kind` from today, and everything a report needs to say so. | |
| `grep_sources` (def) | 824–887 | [(label, path)]` — every file a `--grep` for `kind` must read, layer-labelled. | |
| `grep_sources.add` (def) | 850–855 | (no docstring) | |
| `house_text` (def) | 970–1008 | The WF-HOUSE-RULES body — the precedence clause, then the derived register. | |
| `house_region` (def) | 1011–1014 | The WF-HOUSE-RULES region in `text`, or None. | |
| `house_wrap` (def) | 1017–1019 | The region as it sits in a file: markers, provenance line, body. | |
| `house_substance` (def) | 1022–1031 | A region reduced to what a staleness comparison may read. | |
| `house_clause` (def) | 1034–1041 | The precedence clause of a region: its substance up to the register heading. | |
| `house_dirs` (def) | 1044–1049 | Every project-scope directory that can hold this kind's house rules, in spelling order. | |
| `register_rows` (def) | 1052–1085 | ([row, ...], [(path, line), ...])` — the supersession register, DERIVED. | |
| `carried_rows` (def) | 1088–1098 | Register rows the previous region carried that this derivation did not produce. | |
| `table_rows` (def) | 1101–1115 | Every data row of the register table in `text` — header and separator excluded. | |
| `predecessor_form` (def) | 1118–1120 | How a predecessor match is named in a report: its marker, or `unmarked`. | |
| `house_predecessors` (def) | 1123–1129 | [(match, heading, line, rows)]` — every predecessor house-rules text in `text`. | |
| `stray_table_lines` (def) | 1132–1143 | Table data lines in a predecessor section that `table_rows` did not read as rows. | |
| `user_spans` (def) | 1146–1167 | Every `origin: user \| immutable: true` span in this copy, verbatim, with its source. | |
| `preserve_spans` (def) | 1170–1193 | Write every extracted span into `CATALOG-ANCHOR.md`, then READ IT BACK and compare. | |
| `anchor_append` (def) | 1196–1241 | Append `chunks` under `heading` in `CATALOG-ANCHOR.md`, then READ THEM BACK. | |
| `retire_seed_pin` (def) | 1247–1280 | Record the retirement in `CATALOG-ANCHOR.md`'s `additions-seeded:` pin. | |
| `file_keys` (def) | 1283–1306 | {normalised key: (line number, the line verbatim)}` — the comparable units of a catalog file: its headings and its table-row keys, the two things an evaluator greps (`HEADING_RX`, `ROW_KEY_RX`). | |
| `install_keys` (def) | 1309–1315 | Every heading and row key the SHIPPED corpus for `kind` carries. | |
| `capability_gap` (def) | 1318–1358 | What this project file carries that the SHIPPED file at the same relative path does not. | |
| `project_only_rows` (def) | 1361–1401 | {rel: [(line, text)]}` — the catalog rows a removable file carries and the install does not, which are the ones a live grader can still be grading on. | |
| `lift_rows` (def) | 1404–1415 | Write the project-only rows of every removed file into `CATALOG-ANCHOR.md`, verified. | |
| `lift_house_regions` (def) | 1418–1433 | Move a WF-HOUSE-RULES region out of a file the retirement removes, verified. | |
| `house_state` (def) | 1436–1552 | What this kind's house rules are, where they live, and what a refresh would do. | |
| `house_write` (def) | 1555–1639 | Write the region into `CATALOG-ANCHOR.md`, read it back, and clear any stray copy. | |
| `house_rules` (def) | 1642–1692 | --house-rules`: the producer for the region `audit` Step 4 and 6-E both require. | |
| `shipped_agents` (def) | 1695–1722 | The agent names the SHIPPED evaluator for `kind` carries, as a set. | |
| `clear_registrations` (def) | 1725–1767 | Remove `.claude/agents/<name>.md` links the retirement just broke. | |
| `archive_copy` (def) | 1770–1799 | Copy every file the retirement will remove into `.claude/workforce/retired/`. | |
| `classify` (def) | 1802–1910 | What of this project's copy comes out, and what stays. | |
| `_sibling` (def) | 1913–1928 | A sibling shipped script, imported by path, leaving no bytecode in the shipped `bin/`. | |
| `live_readers` (def) | 1952–2002 | [(relpath_from_root, text)]` for every file that can still READ a path in this copy. | |
| `_guarded` (def) | 2005–2013 | Those path forms as one pattern, each stopped at a word boundary on both sides. | |
| `_outside_citation_rx` (def) | 2016–2032 | How a reader OUTSIDE the copy names one of its files: the skill is in the path. | |
| `_inside_citation_rx` (def) | 2035–2041 | How a reader INSIDE the copy names one of its files: relative to itself, or to the skill root. | |
| `_cite_lines` (def) | 2044–2046 | Line numbers where `rx` — a pattern from one of the citation builders — matches. | |
| `cited_project_files` (def) | 2049–2132 | {rel: ["reader:line", ...]}` for every PROJECT-ONLY file in the copy a live reader cites. | |
| `hook_registrations` (def) | 2135–2226 | Settings hook entries whose command points inside a project evaluator copy. | |
| `report` (def) | 2229–2291 | (no docstring) | |
| `_install_spelled` (def) | 2299–2305 | Is the `skills/<sk>/` occurrence at `start` in `cmd` a path into the personal install? | |
| `registration_removal` (def) | 2327–2356 | How this registration meets the retirement of `verdict`: "removes" when it runs a file the retirement removes, "fail-closed" when it names the skill directory itself or a path this cannot read (a `$` or a `..` left after normalising), else … | |
| `refusal_rows` (def) | 2359–2366 | (verdicts by kind, hook registrations of `kinds` each carrying `removal`). | |
| `code_eval_stamper` (def) | 2376–2386 | The shipped stamper for a project's code-eval commit gate, or None. | |
| `code_eval_gates` (def) | 2389–2399 | The gates `wf-code-eval` finds, or None when it cannot be asked. | |
| `orphaned_stamp` (def) | 2402–2415 | The file in this retirement that is the project's only writer of `.code-eval-reviewed`. | |
| `migrate` (def) | 2418–2691 | (no docstring) | |
| `retired_state` (def) | 2705–2725 | (live references dir, newest retirement archive or None, live holds corpus). | |
| `restore_retired` (def) | 2728–2814 | Put a retired kind's archived reference files back into the project's own copy. | |
| `restore_retired.unlinked` (def) | 2763–2764 | (no docstring) | |
| `main` (def) | 2817–2939 | (no docstring) | |

#### `workforce/bin/wf-census` (1275 lines)

Purpose: wf-census — the registry, marker, and hook census `audit` runs on a host.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `config_root` (def) | 39–43 | Personal config root. $CLAUDE_CONFIG_DIR relocates the whole ~/.claude tree (scopes.md § Installing into a specific CLAUDE_CONFIG_DIR), so user-scope agents and settings must be read from there. | |
| `is_record_file` (def) | 122–135 | True when `path` is a record of what happened rather than something an employee reads. | |
| `report_rows` (def) | 138–161 | Every row set the report prints, in a STABLE order. | |
| `sacred_scope` (def) | 164–193 | (files, scratch_skipped): every `.md` under `<root>/.claude` whose sacred blocks the sidecar must stamp, sorted, plus the number of `.md` files in run scratch left out. | |
| `workforce_hook` (def) | 196–239 | A workforce hook row, resolved, or None. | |
| `_sh_option` (def) | 302–315 | sh/bash/zsh: a short cluster holding `c` is inline (`-ec`, `-xc`). | |
| `_python_option` (def) | 318–334 | python: `c` in a cluster is inline (`-c`, `-Bc`); `-W`/`-X` take an argument. | |
| `_node_option` (def) | 337–345 | node: `-e`, `--eval`, `-p`, `--print` are inline. | |
| `_pwsh_option` (def) | 348–357 | pwsh: `-Command`/`-c` are inline; `-File` names the script. | |
| `Census` (class) | 389–1126 | (no docstring) | |
| `Census.__init__` (def) | 390–402 | (no docstring) | |
| `Census.read` (def) | 405–413 | (no docstring) | |
| `Census.census_agents` (def) | 416–444 | Both resolving locations, plus AGENT.md under skills. | |
| `Census._agent_row` (def) | 446–465 | (no docstring) | |
| `Census.collisions` (def) | 467–536 | A name occupied anywhere in the union is occupied. | |
| `Census.duplicates` (def) | 538–540 | Same name, resolving locations, BYTE-IDENTICAL. | |
| `Census.shadowed` (def) | 542–574 | One copy per SCOPE, differing bytes. | |
| `Census._by_name` (def) | 576–619 | (collisions, duplicates, shadowed) — split by whether the copies differ, and then by whether a differing pair is one-per-scope (see `shadowed`). | |
| `Census.namespace` (def) | 621–632 | Same-named in-skill templates. | |
| `Census._dedupe_all` (def) | 634–644 | (no docstring) | |
| `Census.aliases` (def) | 646–654 | Distinct paths resolving to one file — reported, never a collision. | |
| `Census.census_skills` (def) | 657–673 | Every installed skill, by directory holding a SKILL.md. | |
| `Census.load_ignore` (def) | 676–710 | Declared corpus exclusions from `.censusignore`. | |
| `Census.ignored` (def) | 712–729 | True if `path` matches a declared pattern. | |
| `Census.census_markers` (def) | 731–811 | Every marker family, and pairing. | |
| `Census.shell_segments` (def) | 814–860 | The commands in a shell line, in execution order, unwrapped. | |
| `Census.resolve_hook_command` (def) | 862–895 | The script a hook command would run, and whether it is on disk. | |
| `Census.undecidable_why` (def) | 897–922 | Why a registration resolved to no file, in words a reader can act on. | |
| `Census._resolve_segment` (def) | 924–926 | The one file a single command runs, or None when it cannot be decided. | |
| `Census._segment_verdict` (def) | 928–971 | (path, None) for the one file a single command runs, or (None, why). | |
| `Census._interpreter_operand` (def) | 973–1002 | (script_token, None) for the file an interpreter runs, or (None, why). | |
| `Census.owning_skill` (def) | 1004–1023 | Which skill directory this hook's script lives in, exactly. | |
| `Census.census_hooks` (def) | 1025–1074 | Wired hooks from both settings scopes, with the resolved command path. | |
| `Census.summary` (def) | 1077–1126 | (no docstring) | |
| `main` (def) | 1129–1271 | (no docstring) | |

#### `workforce/bin/wf-changes` (182 lines)

Purpose: wf-changes — what changed between two releases, without loading the whole record. wf-changes from this org's chart stamp to the installed version wf-changes --from 1.28.0 from that version to the installed one wf-changes --from 1.28.0 --to …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `vkey` (def) | 46–47 | (no docstring) | |
| `installed_version` (def) | 50–56 | (no docstring) | |
| `chart_stamp` (def) | 59–73 | The release that last indexed this project's org, from the chart header. | |
| `read_index` (def) | 76–92 | Parse index.md into rows. | |
| `main` (def) | 95–178 | (no docstring) | |

#### `workforce/bin/wf-checkrun` (1255 lines)

Purpose: wf-checkrun — resolve the check a handbook names, and report what is declared.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_blank` (def) | 152–154 | Same length, same newlines, no content — so offsets and line numbers survive. | |
| `mask_regions` (def) | 157–311 | Blank fenced blocks, HTML comments and indented code, preserving offsets. | |
| `is_file_reference` (def) | 314–326 | Whether this token unambiguously names a file, and may therefore be resolved. | |
| `load_census` (def) | 329–357 | Import wf-census for its command resolver — one owner, never a second copy. | |
| `section_span` (def) | 360–387 | (start, end) of the section, located on the MASKED text. | |
| `candidate_tokens` (def) | 390–408 | Every path-like token the section names, from fences AND inline backticks. | |
| `_shell_words` (def) | 479–515 | The words of one shell line, as its commands, or None when the line does not lex. | |
| `_option` (def) | 518–537 | (spec, joined value) for one option word, getopt-style. | |
| `_parse_args` (def) | 540–576 | Walk one command's arguments by its option table. | |
| `_command_args` (def) | 579–618 | The words of one command that may name a file, in order: the command word itself, the files its options name, and its operands, with every program slot dropped. | |
| `_line_tokens` (def) | 621–649 | The words of one shell line that may name a file, with every program dropped. | |
| `_substitutions` (def) | 652–666 | The command line inside each outermost `$( … )` of one word. | |
| `_filter_tokens` (def) | 669–692 | (no docstring) | |
| `stand_ins` (def) | 704–711 | Names a handbook writes alone in backticks, in capitals: `S`, `OUT`, `ROOT`. | |
| `resolve_token` (def) | 714–736 | (abspath, exists) for a path-like token, or (None, None) when undecidable. | |
| `Report` (class) | 739–752 | (no docstring) | |
| `Report.__init__` (def) | 740–743 | (no docstring) | |
| `Report.add` (def) | 745–749 | (no docstring) | |
| `Report.count` (def) | 751–752 | (no docstring) | |
| `rep_add_unbackticked` (def) | 755–768 | A `Check:` whose command carries no backticks — reported, never guessed at. | |
| `show` (def) | 771–778 | Tree-relative when it is inside the tree, absolute when it is not. | |
| `check_guardrails` (def) | 797–868 | Resolve the command tokens a `## Guardrails` bullet tells the reader to RUN. | |
| `check_handbook` (def) | 871–1099 | (no docstring) | |
| `check_handbook.flush_heuristic` (def) | 987–1001 | Emit the deferred prose/fence rows for paths the mechanical pass did not claim. | |
| `main` (def) | 1102–1251 | (no docstring) | |

#### `workforce/bin/wf-chooser` (446 lines)

Purpose: wf-chooser — a decision put to the user arrives as a chooser, or the turn does not stop.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_sibling` (def) | 119–133 | Share a sibling hook's transcript reader rather than write a second one. | |
| `parked` (def) | 280–314 | The classes this reply trips, with the words that tripped each. | |
| `asked_with_a_chooser` (def) | 317–338 | True when this turn called `AskUserQuestion`. | |
| `reason` (def) | 341–376 | The block payload. | |
| `chooser` (def) | 379–430 | The decision for this Stop, or None to say nothing at all. | |
| `main` (def) | 433–442 | (no docstring) | |

#### `workforce/bin/wf-claude-md` (479 lines)

Purpose: wf-claude-md — classify every line of a project's CLAUDE.md by who owns it.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `read` (def) | 107–112 | (no docstring) | |
| `owned_lines` (def) | 115–133 | Every line the org already states, from handbooks and extracted directives. | |
| `relocated_lines` (def) | 162–202 | Every line any component states. | |
| `evacuate` (def) | 205–226 | Per-line relocation ledger. | |
| `classify` (def) | 229–267 | (no docstring) | |
| `region` (def) | 270–317 | (no docstring) | |
| `ensure_region` (def) | 323–361 | Create-or-replace the generated region and NOTHING else. | |
| `main` (def) | 364–475 | (no docstring) | |

#### `workforce/bin/wf-code-eval` (311 lines)

Purpose: wf-code-eval — the shipped half of code-eval enforcement: the loop guard and the review stamp. wf-code-eval --root <tree> report the commit gates this project wires wf-code-eval --root <tree> --json the same, machine-readable wf-code-eval …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `config_root` (def) | 63–64 | (no docstring) | |
| `slurp` (def) | 67–72 | (no docstring) | |
| `settings_files` (def) | 75–87 | Project then personal settings, each real file once (a project that IS `$HOME` names the personal pair twice). | |
| `_sibling` (def) | 90–104 | A sibling shipped script, imported by path, leaving no bytecode in the shipped `bin/`. | |
| `refuse_write` (def) | 107–114 | True, after saying why, when `path` must not be written: `wf-settings-apply.write_refusal`, the one CWE-59 test. | |
| `gates` (def) | 117–161 | Every registered hook whose script reads `.code-eval-reviewed`, as dicts. | |
| `canonical_hash` (def) | 164–178 | The enforcer gate's hash: `{ git diff HEAD; git status --porcelain; } \| sha256sum`. | |
| `canonical_hash.git` (def) | 169–171 | (no docstring) | |
| `gate_argv` (def) | 181–205 | The argv that runs a gate script, decided by the gate and never by its file name. | |
| `stamp` (def) | 208–247 | (no docstring) | |
| `active` (def) | 250–266 | The loop guard every gate honours: while it exists the hooks skip, so the evaluator's own fixes never re-trigger the before-write and at-write gates. | |
| `main` (def) | 269–307 | (no docstring) | |

#### `workforce/bin/wf-code-origin` (276 lines)

Purpose: wf-code-origin — PreToolUse hook: before an edit, say who wrote the code being edited.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `git` (def) | 63–67 | (no docstring) | |
| `commit_origins` (def) | 70–90 | {sha: "ai" \| "human" \| "unknown"} for every commit. | |
| `read_note` (def) | 93–98 | (no docstring) | |
| `ranges` (def) | 101–115 | [3,4,5,9] -> '3-5, 9', capped. | |
| `describe_file` (def) | 118–149 | (no docstring) | |
| `describe_new` (def) | 152–165 | (no docstring) | |
| `unknown_hint` (def) | 168–172 | (no docstring) | |
| `mostly_ai_hint` (def) | 175–177 | (no docstring) | |
| `definition_root` (def) | 180–201 | (True, root)` when `path` defines an agent or a skill, else `(False, None)`. | |
| `_sibling` (def) | 204–219 | A sibling shipped script, imported by path, leaving no bytecode in the shipped `bin/` (`wf-catalog._sibling`, the same loader). | |
| `describe_lineup` (def) | 222–235 | (no docstring) | |
| `main` (def) | 238–272 | (no docstring) | |

#### `workforce/bin/wf-companion` (1426 lines)

Purpose: wf-companion — the producer for the Core-skill force-refresh, which had a rule and none. wf-companion --root <dir> report every Core skill's refresh state, write nothing wf-companion --root <dir> --execute refresh the machine-owned regions …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `wf_source_root` (def) | 124–126 | The shipped tree this script runs from — `<install>/`, parent of `bin/`. | |
| `installed_version` (def) | 129–142 | WORKFORCE-VERSION from the anchor, or None. | |
| `read` (def) | 145–152 | SHIPPED doctrine only, which this script never writes. | |
| `span` (def) | 155–179 | (start_index, end_index) of the machine-owned span INCLUDING both markers. | |
| `count_units` (def) | 182–184 | Numbered top-level items in a block — the legibility figure, never the verdict. | |
| `template_frontmatter` (def) | 187–214 | The literal ```yaml block under a `templates.md` section heading. | |
| `materialize_org` (def) | 217–285 | The full body of an ABSENT `/org`, assembled from shipped source only. | |
| `materialize_operating_principles` (def) | 288–315 | The constitution SCAFFOLD — the shipped items verbatim, the project's own blank. | |
| `materialize_personnel_ledger` (def) | 318–359 | The personnel data skill, from the contract table `personnel-templates.md` states. | |
| `_sibling` (def) | 370–388 | A sibling script in this `bin/`, loaded by path without bytecode, once per run. | |
| `_conform` (def) | 391–394 | wf-conform`. | |
| `load` (def) | 397–406 | (text with LF line ends, eol, error) for a file this script may rewrite. | |
| `write` (def) | 409–414 | Write `text` (LF line ends) atomically with `eol`, inside `root` only. | |
| `_sha256` (def) | 417–419 | (no docstring) | |
| `raw_bytes` (def) | 422–428 | The file's bytes, or None. | |
| `contract_gaps` (def) | 431–433 | The required data-skill sections `body` lacks, by the same test `wf-conform` uses. | |
| `shipped_section` (def) | 436–440 | heading` and its text from the materialized shipped body, or None. | |
| `append_hazard` (def) | 443–453 | Why appending at end-of-file is unsafe, or None. | |
| `frontmatter_ok` (def) | 456–474 | A generated companion opens with exactly one closed frontmatter block. | |
| `principle_items` (def) | 513–528 | [(first, end, number, text)] per numbered item. | |
| `origin_spans` (def) | 531–545 | [(open, close, origin)] by line index, or None when the markers nest or do not pair. | |
| `item_digest` (def) | 548–551 | sha256 of an item's comparison form — what `principles-history.md` records. | |
| `shipped_texts` (def) | 554–559 | The digest of every item text any release shipped, or None when unreadable. | |
| `lone_marker` (def) | 562–565 | True when exactly one of a marker pair is present, line-anchored. | |
| `_drop_block` (def) | 568–577 | text` without a marker block and the blank line before it. | |
| `_renumbered` (def) | 580–585 | One canonical item's own lines under a new number, continuation re-indented to it. | |
| `_split_plan` (def) | 588–612 | (matched, host_of, user_hosts, wf_hosts, why) — which items are shipped text, where each one sits, and every reason the split cannot be proved. | |
| `_supplement` (def) | 615–641 | The unprovable path: the shipped items the file lacks go into a block below it. | |
| `_longest_blank_run` (def) | 644–649 | (no docstring) | |
| `_tidy` (def) | 652–665 | The kept lines with outer blanks trimmed and no blank run longer than `longest`. | |
| `prove_split` (def) | 668–691 | None when `new` is `before` with only the `lifted` lines taken out and the shipped region put in; otherwise what failed, naming the line. | |
| `migrate_operating_principles` (def) | 694–779 | (state, detail, new_body, t2_blocks) for a constitution with no WF-PRINCIPLES region. | |
| `migrate_append_region` (def) | 782–790 | (state, detail, new_body, []) — a customized data skill gains its region at the end. | |
| `extract_first` (def) | 793–835 | T2: every block in `blocks` is in the directives file, verbatim, before a write. | |
| `_user_blocks` (def) | 838–841 | (no docstring) | |
| `migrate_write` (def) | 844–910 | Perform one MIGRATE or SUPPLEMENT, T2 first, and prove it. | |
| `write_and_prove` (def) | 913–949 | Write one companion's new body and prove the result. | |
| `refresh_drifted` (def) | 952–989 | Refresh every machine-owned region whose bytes differ from shipped source. | |
| `evaluate` (def) | 992–1016 | One row: (state, detail, installed_path, new_body_or_None, t2_blocks). | |
| `_evaluate_text` (def) | 1019–1115 | evaluate` on the installed text with LF line ends; None when there is no file. | |
| `objective_placeholder` (def) | 1140–1145 | The template's placeholder text, read from shipped `templates.md` — never restated. | |
| `_flat` (def) | 1148–1149 | (no docstring) | |
| `objective_state` (def) | 1152–1172 | (state, detail, path, text, placeholder-span-match-or-None). | |
| `draft_objective` (def) | 1175–1228 | Write `draft` over the placeholder. | |
| `main` (def) | 1231–1422 | (no docstring) | |

#### `workforce/bin/wf-conform` (4939 lines)

Purpose: wf-conform — the decidable half of `/workforce verify`, on a host.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_load_sibling` (def) | 36–69 | Import a sibling shipped script — `wf-census` for its exclusion loader and hook resolver, `wf-settings-apply` for the dead-row verdict — one owner, never a second copy, and one loader for both. | |
| `installed_version` (def) | 72–92 | The WORKFORCE-VERSION of the install this script runs from, or None. | |
| `version_tuple` (def) | 95–108 | 1.13.0` -> (1, 13, 0); None if it is not a dotted numeric version. | |
| `passages_advice` (def) | 114–145 | Advise on a RECORDED handbook's passages that are not current. | |
| `_is_path_argument` (def) | 326–336 | True when `/tok` reads as an absolute path in a shell example, not a command. | |
| `normalize` (def) | 347–349 | Trailing whitespace and final newline. | |
| `read_length_floors` (def) | 418–450 | ({handbook basename: floor}, [malformed line]) from `LENGTH_FLOORS_REL`. | |
| `_generated_lines` (def) | 462–485 | 0-based indexes of the lines no author writes: the frontmatter, every line of an `ORG-*` block (the `embed` step writes them) and the tier-ceiling line. | |
| `_clause_key` (def) | 518–519 | (no docstring) | |
| `_clause_extent` (def) | 522–534 | Lines in the paragraph or list item that starts at `i`: up to a blank line, a heading, an HTML comment or the next list item; a list item also ends at the first line that is not indented under it. | |
| `_clause_hits` (def) | 537–552 | [(clause, first line index, extent)] for every MANDATED_CLAUSES opener in `lines`, read inside the section the clause belongs to. | |
| `_template_clause_caps` (def) | 558–577 | {clause: lines it spans in the shipped IC template}, read once from the install's `references/handbook-templates.md`. | |
| `_mandated_clause_lines` (def) | 580–585 | 0-based indexes of the lines `MANDATED_CLAUSES` account for in `body`. | |
| `_without` (def) | 588–590 | (no docstring) | |
| `length_measure` (def) | 593–613 | What the length row measures, and what a recorded floor is measured in. | |
| `_ic_floor` (def) | 616–683 | (floor, mandated, breakdown) for an IC handbook's length. | |
| `Result` (class) | 686–738 | (no docstring) | |
| `Result.__init__` (def) | 687–691 | (no docstring) | |
| `Result.add` (def) | 693–694 | (no docstring) | |
| `Result.count` (def) | 696–703 | A population count, printed under the summary on EVERY run, zero included. | |
| `Result.advise` (def) | 705–720 | A finding that is reported and does NOT set the exit code. | |
| `Result.failed` (def) | 722–726 | Governed rows only. | |
| `Result.advisory_findings` (def) | 728–730 | (no docstring) | |
| `Result.adopted_findings` (def) | 732–734 | (no docstring) | |
| `Result.adopted` (def) | 736–738 | (no docstring) | |
| `section` (def) | 741–771 | Text under a HEADING — line-anchored, never a bare substring search. | |
| `peers_problems` (def) | 783–815 | What is wrong with a present `## Backed by peers`, as a list; empty when nothing is. | |
| `peers_problems.fold` (def) | 795–796 | (no docstring) | |
| `read` (def) | 818–824 | (no docstring) | |
| `_digest` (def) | 827–833 | sha256 of a file, or None if unreadable. | |
| `_frontmatter_judge` (def) | 839–843 | The `wf-frontmatter` module, loaded once. | |
| `frontmatter_errors` (def) | 846–854 | (present, findings) from `wf-frontmatter`, the one YAML judge both this file and `bin/baseline` load. | |
| `frontmatter` (def) | 857–866 | (no docstring) | |
| `check_adopted` (def) | 869–912 | An agent workforce did not author. | |
| `check_handbook` (def) | 915–1688 | (no docstring) | |
| `check_handbook._harvest` (def) | 1579–1582 | (no docstring) | |
| `check_defects` (def) | 1691–1776 | Every DEF record names its class fix, and every record reaches the index. | |
| `class_fix_value` (def) | 1782–1798 | The `Class fix` field's value, or None when the record carries none. | |
| `def_record_findings` (def) | 1801–1825 | [(ok, name, detail)] for one DEF record: the ONE grammar verify reads (advisory) and `--def` reads (blocking, at write time). | |
| `swept_undo_paths` (def) | 1843–1878 | name` -> the paths its COMMITTED T8 sweep row records, for every swept target. | |
| `undo_tree` (def) | 1881–1937 | (the staged undo tree on disk or None, every path looked at for it). | |
| `undo_tree._cand` (def) | 1900–1907 | (no docstring) | |
| `check_removal_set` (def) | 1940–2075 | The removal set has exactly one producer, and every decided removal reaches it. | |
| `check_removal_extraction` (def) | 2078–2149 | T2 for a removal target: every sacred span inside it is extracted first. | |
| `undo_orig` (def) | 2152–2174 | (the staged `SKILL.md.orig` on disk or None, every path looked at for it). | |
| `_journal_path_shaped` (def) | 2177–2189 | Is this journal `path` cell a PATH, as opposed to the name of a class of edits? | |
| `_journal_skill_target` (def) | 2192–2207 | Does this journal `path` cell name a SKILL — the one target whose undo is `SKILL.md`? | |
| `strip_prohibitions` (def) | 2210–2249 | text` with its prohibition CLAUSES removed, rather than the whole lines holding them. | |
| `check_journal` (def) | 2252–2384 | Every T7 and T7s row's `.orig` exists on disk and hashes to its prior-sha. | |
| `check_catalogs` (def) | 2387–2417 | Every evaluator carries a catalog anchor before the sweep can remove the source. | |
| `_personal_root` (def) | 2430–2451 | Is `cfg` really somebody's personal config root? | |
| `_second_copy` (def) | 2454–2472 | Where ELSE this session runs the same hook on the same event, or None: the other project settings file, another row in this one, or the running account's user settings. | |
| `check_hook_wiring` (def) | 2475–2540 | Every hook registered in this project's settings resolves to a file on disk. | |
| `_hook_rows` (def) | 2543–2551 | (event, matcher, hook)` for every command hook in one settings object. | |
| `is_data_skill` (def) | 2578–2580 | (no docstring) | |
| `data_skills` (def) | 2583–2600 | [(skill_dir, body)] for every data skill under `<root>/.claude/skills`, sorted. | |
| `_template_rx` (def) | 2603–2620 | A schema path template as a regex. | |
| `record_patterns` (def) | 2623–2640 | [(regex over a root-relative `/`-path, skill_dir)] for every record path a data skill's `## Schema` declares. | |
| `is_record` (def) | 2643–2650 | True when `path` is a file some data skill's `## Schema` declares. | |
| `check_skill_frontmatter` (def) | 2653–2681 | Every project skill's `SKILL.md` frontmatter, judged as YAML. | |
| `check_install` (def) | 2684–2723 | The install this script runs from: its `SKILL.md` `version:` mirror, and the frontmatter of every `SKILL.md` it ships. | |
| `check_data_skill` (def) | 2726–2741 | (no docstring) | |
| `check_sidecar` (def) | 2744–2912 | Verify immutable-block digests against the sidecar, in the CANONICAL format. | |
| `check_canary_record` (def) | 2943–3009 | A recorded canary PASS must have the durable record it licenses. | |
| `companion_scopes` (def) | 3070–3083 | Skill roots a companion may resolve from, project first. | |
| `org_edges` (def) | 3093–3104 | (parent, children) as the ORG-RECORD comment states them, or (None, set()). | |
| `check_org_edges` (def) | 3107–3156 | Every `reports-to` has a matching `direct-reports`, and the reverse. | |
| `check_anti_gaslight` (def) | 3162–3184 | The 2026-09-02 directive: never report information missing before searching Sources. | |
| `_catread_kept` (def) | 3216–3244 | Is this citation one the migration leaves readable? | |
| `check_catalog_read` (def) | 3247–3297 | INV-CATREAD — a handbook still reaching its catalog by literal path. | |
| `check_retired_kind_read` (def) | 3300–3332 | A handbook reading a catalog kind `wf-catalog` no longer serves, by `--kind <kind>`. | |
| `check_design_direction` (def) | 3342–3388 | A UI-producing handbook carries both halves of the direction contract for its tier. | |
| `check_catalog_pins` (def) | 3396–3439 | A handbook's `<kind>-ref-version: N` pin against the anchor its catalog now carries. | |
| `_unfenced_lines` (def) | 3479–3492 | Lines outside fenced code blocks. | |
| `_unfenced_headings` (def) | 3495–3503 | Every `## ` heading outside a fence — a handbook that quotes the template would otherwise be measured against its own illustration. | |
| `_same_heading` (def) | 3506–3514 | ## Verification` cites the section headed `## Verification (mechanical)`. | |
| `_substitution_coverage` (def) | 3517–3540 | {cited heading -> the set of step/row numbers that citation covers}. | |
| `_add_spans` (def) | 3543–3550 | (no docstring) | |
| `_covered_nums` (def) | 3553–3558 | (no docstring) | |
| `check_probe_substitution` (def) | 3561–3618 | Every section, Procedure step and Verification row has a row in the probe's substitution table. | |
| `_bullets` (def) | 3621–3650 | Each markdown list item in `text`, joined across the lines it wraps onto. | |
| `check_exit_criteria_defers` (def) | 3661–3711 | A `## Exit criteria` that promises it never restates a value must not write one. | |
| `_path_tokens` (def) | 3747–3771 | Backticked tokens that name a file or a tree, normalized for comparison. | |
| `ownership_claims` (def) | 3774–3803 | (claimed, attributed, exclusive) — what this handbook says about who owns what. | |
| `_quote` (def) | 3806–3809 | One line of evidence, short enough to read in a report. | |
| `check_ownership_conflicts` (def) | 3812–3902 | One concern, two handbooks, two different owners — the org's routing, contradicted. | |
| `split_sentences` (def) | 3952–3964 | text` cut into sentences by SENTENCE_SPLIT_RX, except inside a code span or a glob. | |
| `_unfenced_sentences` (def) | 3967–3974 | Sentences outside fenced code, each as one line of readable evidence. | |
| `_banned_objects` (def) | 3977–3995 | Path tokens this sentence forbids acting on, or an empty set. | |
| `_ordered_objects` (def) | 3998–4007 | Path tokens this sentence orders an act ON, or an empty set. | |
| `_forbids` (def) | 4010–4019 | True when a banned token covers a target token — exact, or a `/**` prefix. | |
| `check_self_contradiction` (def) | 4022–4079 | A handbook that orders a write its own guardrail forbids. | |
| `_permitted_objects` (def) | 4142–4155 | For "NEVER edit files outside A, B and C": {A, B, C} — where writing IS allowed. | |
| `write_allow_list` (def) | 4158–4189 | (tokens, sentence) — the write list a § Guardrails carve-out names, or (set(), None). | |
| `_split_glob` (def) | 4192–4198 | (directory, pattern) — pattern None for a token with no glob component. | |
| `_same_dir` (def) | 4201–4205 | .claude/skills/ynab/scripts` and `scripts` name one directory; a relative token in a grounding file is written from the playbook it describes. | |
| `_covers` (def) | 4208–4223 | True when write-list token `a` covers target `t` — glob, directory, or the tail of a longer path that a relative target is written against. | |
| `_covers.one` (def) | 4214–4217 | (no docstring) | |
| `_file_index` (def) | 4226–4234 | basename -> [root-relative paths] for every file under `.claude/`, copies excluded. | |
| `_resolve` (def) | 4237–4242 | The project files a work order's file name can mean — [] when it names none. | |
| `_order_lines` (def) | 4248–4261 | task:` and `exit-criteria:` of a `.spawn` edge — the two fields that say what to do. | |
| `_managed_ics` (def) | 4264–4283 | The ICs `lead` manages: every other handbook under `.claude/agents/` whose ORG-RECORD names `lead` as its `reports-to`. | |
| `_narrow_lead_list` (def) | 4289–4307 | THE LEAD'S PERSONNEL AND WORK CARVE-OUTS ARE ITS OWN (i2 round 7, R225). | |
| `_bind_ic_slots` (def) | 4310–4321 | THE AMEND-PATH CARVE-OUT IS BOUND TO THE LEAD'S OWN ICs. | |
| `check_write_list` (def) | 4324–4518 | The § Guardrails write list, held against what orders this employee to write. | |
| `check_skill_scope_names` (def) | 4525–4551 | A skill named in a form only another root resolves (pythom-space row 1, 2026-10-04). | |
| `check_companions` (def) | 4554–4618 | INV-COMPANIONS — after an audit, every core companion skill is on disk. | |
| `main` (def) | 4621–4935 | (no docstring) | |

#### `workforce/bin/wf-context` (428 lines)

Purpose: wf-context — what a spawn actually receives, measured by layer.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `config_root` (def) | 85–90 | Personal config root. | |
| `read` (def) | 109–115 | (no docstring) | |
| `claude_md_chain` (def) | 118–137 | Every CLAUDE.md a spawn inherits: project, ancestors, and user scope. platform.md fact 6 — injected with no per-agent opt-out, so this is the floor under every employee and it is the one number the org does not control. | |
| `split_sections` (def) | 140–152 | Body bytes per '## ' section, in document order. | |
| `ceilings` (def) | 155–170 | {kind: bytes for each of CEILING_KINDS, "source"}: a flag, else the project's org-config.md `context-ceiling-*:` line, else the named default. | |
| `shipped_skills` (def) | 173–190 | The skill names this workforce install ships beside itself: the ones its installer recorded in `.installed-external`, and, in the distribution checkout, `workforce/skills/*`. | |
| `standing` (def) | 193–195 | What one spawn carries before its work order: identity, routing and reference. | |
| `oversized` (def) | 198–221 | Every size over its ceiling, one dict per (kind, key): `bytes`, `ceiling`, `who` (the spawns it reaches) and `shipped` (a preloaded skill workforce ships). | |
| `oversized.add` (def) | 205–212 | (no docstring) | |
| `over_budget` (def) | 224–237 | The ceiling lines a row breaks, each naming the bytes over. | |
| `project_claude_md` (def) | 240–246 | The bytes of the project's own `CLAUDE.md`, or None when it has none. | |
| `preload_bytes` (def) | 249–269 | skills:` injects a skill's FULL content at startup (platform.md fact 10). | |
| `measure` (def) | 272–331 | (no docstring) | |
| `main` (def) | 334–424 | (no docstring) | |

#### `workforce/bin/wf-dispatch-guard` (397 lines)

Purpose: wf-dispatch-guard — PreToolUse hook on Bash and the edit tools: the main session stays free.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `bash_changes_files` (def) | 119–132 | True when this command edits a file in place, has an interpreter write one from a heredoc or an inline `-c`/`-e` script, or redirects a heredoc into one. | |
| `_real` (def) | 136–137 | (no docstring) | |
| `_under` (def) | 140–141 | (no docstring) | |
| `exempt_roots` (def) | 144–162 | The places a main-session change is never stopped in, as real paths. | |
| `path_exempt` (def) | 165–171 | (no docstring) | |
| `parent_paths` (def) | 186–193 | The `..` paths whose base is the payload's `cwd`: those before the command's first `cd`, and that `cd`'s own target. | |
| `names_elsewhere` (def) | 196–218 | True when the command names any place outside the project, or an exempt one inside it, or a `mktemp` directory, or runs in a shell whose directory is outside the project, so it is not read as a project edit. | |
| `file_change` (def) | 221–231 | True when this main-session call changes a file half 2 guards. | |
| `_lines_backward` (def) | 235–251 | The file's complete lines, newest first, reading at most `limit` bytes. | |
| `_opens_turn` (def) | 254–262 | True for a user row the user (or the host on the user's behalf) opened a turn with. | |
| `_spawns` (def) | 265–269 | (no docstring) | |
| `current_turn` (def) | 272–292 | (key, spawned) for the main session's open turn, or None when it cannot be found. | |
| `first_in_turn` (def) | 295–311 | True the first time this turn is asked; False after, and False when unsure. | |
| `has_org` (def) | 315–324 | True when the project holds the chart `org index` writes. | |
| `dispatch_target` (def) | 327–333 | (no docstring) | |
| `deny` (def) | 354–357 | (no docstring) | |
| `decide` (def) | 360–379 | The hook's output for one payload, or None. | |
| `main` (def) | 382–393 | (no docstring) | |

#### `workforce/bin/wf-due` (697 lines)

Purpose: wf-due — does THIS project need `/workforce audit` after an update?

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_sibling` (def) | 142–151 | A sibling script, imported so its readers are shared rather than restated. | |
| `Reason` (class) | 154–163 | A reason line that also carries what the session-start line says of it (`brief`): its `kind`, the names it counts (handbooks, releases, skills), and a measured `size` and `files` where the kind is a quantity. | |
| `Reason.__new__` (def) | 160–163 | (no docstring) | |
| `handbooks` (def) | 166–176 | The `.md` files under `.claude/agents/`, or None when the directory exists and cannot be listed. | |
| `handbook_stamps` (def) | 179–197 | (authored, unstamped, unreadable) over the handbooks workforce authored. | |
| `release_reach` (def) | 200–214 | {path: [names] \| None} from a release record's `audit-reach:` line, or None when the record cannot be read or carries no well-formed line: a change that cannot be placed. | |
| `place` (def) | 217–228 | [(kind, where)] for each name a release's reach carries; kind None when REACH cannot place it. | |
| `release_reasons` (def) | 231–258 | (reasons, chart_versions) for the `Org: yes` releases newer than `floor`, from what each changed outside the handbook text. | |
| `passage_findings` (def) | 266–310 | (fast, full, unsure): reasons, grouped per passage and state, naming the handbooks. | |
| `audit_runs` (def) | 328–336 | The `audit-*` run ids under `work/` that are not waves, newest first. | |
| `latest_audit` (def) | 339–342 | The newest `audit-*` run id under `work/` that is not a wave, or None. | |
| `release_reasons_of` (def) | 345–373 | (no docstring) | |
| `drop_limits` (def) | 393–405 | (bytes, files) past which the DROP set is a reason: org-config.md's lines, else the named defaults. | |
| `bloat_reasons` (def) | 409–451 | One BLOAT line per signal over its threshold, each with the measured number: the DROP set, nested handoffs, tracked run scratch, and the per-spawn sizes over their ceilings (`size_reasons`). | |
| `size_record` (def) | 471–485 | (run id, `wf-context` payload) from the newest audit run whose Step 6p recorded one, or (None, None). | |
| `said` (def) | 488–491 | One size as a reason or note names it. | |
| `size_reasons` (def) | 494–532 | One BLOAT line naming every size over its ceiling that the user has not answered for at that size; a note for the ones answered, and one per shipped skill over its ceiling. | |
| `is_distribution` (def) | 535–537 | (no docstring) | |
| `measure` (def) | 540–624 | (verdict, reasons, notes). verdict is 'none' \| 'fast' \| 'audit' \| 'unknown', where 'fast' is an audit whose every reason is a copied passage stale or missing. | |
| `_count` (def) | 630–631 | (no docstring) | |
| `brief` (def) | 651–663 | The reasons as one short clause list, each kind once, in the order found. | |
| `main` (def) | 666–693 | (no docstring) | |

#### `workforce/bin/wf-frontmatter` (553 lines)

Purpose: wf-frontmatter — is this `---` frontmatter block valid YAML?

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `block` (def) | 70–79 | (present, text). | |
| `_printable` (def) | 82–86 | msg` with every control character escaped. | |
| `_Stop` (class) | 89–90 | The first parse error. | |
| `_Scanner` (class) | 93–433 | A line scanner for the block YAML that frontmatter is written in. | |
| `_Scanner.__init__` (def) | 107–115 | (no docstring) | |
| `_Scanner.fail` (def) | 117–119 | (no docstring) | |
| `_Scanner.warn` (def) | 121–122 | (no docstring) | |
| `_Scanner._close_quote` (def) | 125–154 | Index just past the closing quote in `s` from `start`, or None if it stays open. | |
| `_Scanner._after` (def) | 156–163 | What may follow a closed quoted or bracketed value on its line: spaces, a comment. | |
| `_Scanner._flow` (def) | 165–192 | (depth, index past the closing bracket or None, open quote) after scanning `s`. | |
| `_Scanner._plain` (def) | 194–207 | One line of a plain (unquoted) value. | |
| `_Scanner.value` (def) | 209–264 | The value after `key:` or `- `. | |
| `_Scanner._key` (def) | 267–293 | (key, rest after the `:`) for a `key: value` line, or None when it is not one. | |
| `_Scanner.entry` (def) | 295–308 | One `key: value` line in mapping context `ctx`. | |
| `_Scanner.item` (def) | 310–327 | One `- ...` sequence entry whose dash is at column `col`. | |
| `_Scanner.line` (def) | 329–360 | (no docstring) | |
| `_Scanner.continued` (def) | 362–404 | True when `raw` belongs to a value opened on an earlier line. | |
| `_Scanner.run` (def) | 406–433 | (no docstring) | |
| `stdlib_errors` (def) | 436–438 | (parse errors, lint findings) from the stdlib scanner alone. | |
| `pyyaml_errors` (def) | 441–456 | Parse errors from PyYAML's safe loader, or None when PyYAML does not import. | |
| `backend` (def) | 459–467 | pyyaml' when it imports and the stdlib path is not forced, else 'stdlib'. | |
| `errors` (def) | 470–475 | Every finding for one frontmatter block's text, parse errors first. | |
| `body_errors` (def) | 478–485 | (present, findings) for a whole file body. | |
| `_files` (def) | 488–494 | Every `*.md` under `root`, sorted, `.git` and bytecode caches skipped. | |
| `main` (def) | 497–549 | (no docstring) | |

#### `workforce/bin/wf-heal` (1316 lines)

Purpose: wf-heal — put a project right at `SessionStart`, before its first request.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_sibling` (def) | 42–54 | A sibling hook, imported so its definitions are shared rather than restated: `wf-task-tag`'s guarded reader, and the classifiers in `wf-settings-apply` and `wf-companion`. | |
| `project_root` (def) | 73–81 | The project this hook fired for, as the harness names it, or None. | |
| `_open_nofollow` (def) | 84–99 | os.open` with `O_NOFOLLOW` added, so a planted symlink at `path` is refused. | |
| `heal_settings` (def) | 102–173 | Everything this project needs put right before its first request, in one carrier: the retired workforce hook ROWS, the retired pin guard's GIT hook, the machine-owned REGIONS a release moved on, and the retired commitments ledger. | |
| `_wsa` (def) | 179–183 | wf-settings-apply, imported at most once per process. | |
| `_retired_names` (def) | 191–201 | RETIRED_HOOKS read from wf-settings-apply's SOURCE — the one definition, without paying to execute it. | |
| `_heal_settings` (def) | 204–275 | (no docstring) | |
| `_heal_settings.names_retired` (def) | 237–238 | (no docstring) | |
| `_heal_git_hooks` (def) | 278–309 | The git half: unwire the retired pin guard from this repository. | |
| `_wsc` (def) | 315–319 | wf-companion, imported at most once per process — and only behind the stamp gate. | |
| `_stat_rows` (def) | 322–347 | (name, size, mtime_ns)` for each file in `d`, sorted; None when `d` cannot be listed. | |
| `_region_digest` (def) | 350–374 | The state `_heal_regions` last refreshed against, as one short line, or None when either side cannot be listed and no claim can be made. | |
| `_heal_regions` (def) | 377–448 | Refresh this project's machine-owned REGIONS to shipped source, at session start. | |
| `_git_varint` (def) | 451–480 | git's offset-encoded varint at `pos` — `(value, next_pos)`, or `(None, pos)` when the buffer ends inside it. | |
| `_index_scan` (def) | 483–540 | True when `target` is an entry in these index bytes, False when it provably is not, None when they do not parse as a version-`version` index of `hashlen`-byte ids. | |
| `_index_tracks` (def) | 543–562 | Is `target` an entry in `.git/index`? | |
| `_retired_ledger` (def) | 565–627 | Remove the retired commitments ledger from this project. | |
| `_heal_superseded` (def) | 639–666 | Move every recorded choice of a superseded model to its successor, once per project. | |
| `_template_digest` (def) | 672–684 | sha256 of the shipped template, read once per process and shared by both gates. | |
| `_heal_superseded_user` (def) | 687–710 | Move the USER-SCOPE `advisorModel` off a superseded model, once per config root. | |
| `_heal_directive_keys` (def) | 717–742 | Rewrite a position-keyed `.directives.sha` by content, once. | |
| `_heal_shipped_rows` (def) | 753–782 | Restamp the rows of a project-scope install's own files to the release now installed, once, after an `update` changed a shipped block. | |
| `_heal_web_fetch` (def) | 785–803 | Give each page-fetching handbook both fetch tools and the rule, and move each grant naming the server's retired name (`playwright-mcp`) to its current one (`e2e-proof-mcp`). | |
| `_defang` (def) | 826–829 | One line, at most JOB_LINE_CAP characters, with no double quote to close its quoting. | |
| `_read_job` (def) | 832–855 | JOB.md's fields as a dict, or None when there is no regular file to read. | |
| `_age` (def) | 858–869 | How old a job is: from its `created:` date, else from its folder's last change. | |
| `_newest_handoff` (def) | 872–899 | (folder name, the one line naming it), or None: the newest handoff not yet picked up. | |
| `jobs_context` (def) | 902–1008 | What the `working-files` jobs folder holds, as model context. | |
| `work_ignore` (def) | 1014–1052 | Write `.claude/workforce/work/.gitignore` in a project where git tracks nothing under `work/`. | |
| `_due_cache_path` (def) | 1081–1085 | The cache file, or None when the personal config root does not exist: a host with no config root is one this hook must not create one on. | |
| `_org_chart` (def) | 1088–1095 | True when the project holds an org chart that is a regular file, not a link. | |
| `due_key` (def) | 1098–1115 | [installed release, mtime_ns of each DUE_STAMPS path or None]. | |
| `_due_records` (def) | 1118–1122 | {project realpath: record} from the cache, {} when there is none to believe. | |
| `_due_write` (def) | 1125–1152 | Replace the cache whole: a private temp file beside it, then `os.replace`, so a reader never sees half a file. | |
| `_due_said` (def) | 1155–1160 | A cached line as printable text, or "": one line, ours by its prefix, capped. | |
| `_audited_since` (def) | 1163–1177 | True when an `audit-*` run folder changed after `when`: the cached verdict predates an audit, so the line it holds is not shown while the refresh measures again. | |
| `_due_spawn` (def) | 1180–1195 | Start `wf-heal --due-refresh` detached, with nothing to wait on; it ends itself within DUE_REFRESH_LIMIT. | |
| `due_line` (def) | 1198–1227 | The `AUDIT DUE` line for this project, or "". | |
| `due_refresh` (def) | 1230–1259 | Measure with `wf-due` now and record it: (verdict, line). | |
| `_due_cli` (def) | 1262–1272 | wf-heal --due-refresh --root <dir>`: refresh and print what the session start shows. | |
| `main` (def) | 1275–1312 | (no docstring) | |

#### `workforce/bin/wf-ledger` (982 lines)

Purpose: wf-ledger — the one door into the project record family of the personnel store.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_die` (def) | 142–144 | (no docstring) | |
| `store_dir` (def) | 147–148 | (no docstring) | |
| `record_path` (def) | 151–152 | (no docstring) | |
| `record_ids` (def) | 155–171 | Every record on disk, enumerated FROM THE FILESYSTEM. | |
| `legacy_records` (def) | 174–200 | [(rec_id, path)] for every record filed in a SUBFOLDER of the store. | |
| `read_text` (def) | 203–208 | (no docstring) | |
| `read_exact` (def) | 216–242 | (text, eol, error) for a file that may be rewritten. | |
| `inside_root` (def) | 245–249 | True when `path`, every symlink resolved, is `root` or below it. | |
| `atomic_write` (def) | 252–313 | Replace `path`'s bytes with `data`, or leave them exactly as they were. | |
| `header_of` (def) | 316–325 | The field lines only — never the body. | |
| `parse_fields` (def) | 328–334 | (no docstring) | |
| `split_tags` (def) | 337–339 | (no docstring) | |
| `is_project` (def) | 342–343 | (no docstring) | |
| `index_path` (def) | 348–349 | (no docstring) | |
| `carried_org_rows` (def) | 352–377 | The ORG family's existing index rows, verbatim, keyed by ID. | |
| `project_row` (def) | 380–390 | The generated row for one record: rebuilt from its header for the project family, the bare `- `ID` — TYPE` for the org family. | |
| `render_index` (def) | 404–414 | (no docstring) | |
| `hand_kept` (def) | 417–429 | True when an index exists, holds text, and any line of it is outside the layout `render_index` writes. | |
| `unindexed_block_span` (def) | 432–441 | (start, end) of the WF-LEDGER-UNINDEXED block, markers included; None when there is none; "LONE" when only one marker is present — never guessed at, like every region. | |
| `outside_unindexed` (def) | 444–447 | text` with the WF-LEDGER-UNINDEXED block cut out: the Records Owner's own bytes. | |
| `indexed_ids` (def) | 450–466 | THE ONE INDEX READER: every record ID `text` indexes, as a set. | |
| `read_index` (def) | 469–496 | (rows, error). | |
| `do_new` (def) | 501–573 | (no docstring) | |
| `_sort_key` (def) | 576–581 | Newest first. | |
| `do_pending` (def) | 584–605 | (no docstring) | |
| `_read_record_for_rewrite` (def) | 608–618 | (text with LF line ends, eol, error) for a record a field is about to change in. | |
| `_set_status` (def) | 621–635 | (no docstring) | |
| `do_accept` (def) | 638–647 | (no docstring) | |
| `do_supersede` (def) | 650–670 | (no docstring) | |
| `do_consult` (def) | 673–749 | (no docstring) | |
| `render_unindexed` (def) | 752–782 | (new_text, missing_ids, error) for an index this tool did NOT generate. | |
| `do_index` (def) | 785–806 | (no docstring) | |
| `_index_hand_kept` (def) | 809–840 | (no docstring) | |
| `do_check` (def) | 843–890 | (no docstring) | |
| `build_parser` (def) | 893–943 | (no docstring) | |
| `main` (def) | 946–978 | (no docstring) | |

#### `workforce/bin/wf-live` (629 lines)

Purpose: wf-live — the liveness registry: what this distribution ships, read from the tree.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_root` (def) | 57–73 | --root <dir>` points the registry at another install; default is this one. | |
| `slurp` (def) | 170–175 | (no docstring) | |
| `names_in` (def) | 178–186 | (no docstring) | |
| `shipped_docs` (def) | 189–203 | Every markdown a reader is steered to, EXCLUDING `changes/`. | |
| `registry` (def) | 206–249 | (no docstring) | |
| `skill_dirs` (def) | 252–270 | Every shipped skill directory other than workforce's own, in either layout. | |
| `retired_names` (def) | 273–282 | {name: source} for every name the tree's own records say the distribution retired. | |
| `canary_pattern` (def) | 285–292 | wf-apply's own pattern for the throwaway fixtures workforce wrote, or None. | |
| `paragraph_spans` (def) | 295–321 | [(first, last)] per line index: the wrapped paragraph that line belongs to. | |
| `paragraph_spans.close` (def) | 306–308 | (no docstring) | |
| `sentence_at` (def) | 324–333 | The sentence (or table cell) of `text` holding [start, end). | |
| `artifact_names` (def) | 343–349 | The per-session hand-off files a source composes: `f"wf-x.{sid}…"` or a `-flag`. | |
| `code_chunks` (def) | 363–382 | (no docstring) | |
| `code_chunks._NoProse` (class) | 372–376 | (no docstring) | |
| `code_chunks._NoProse.visit_Expr` (def) | 373–376 | (no docstring) | |
| `function_roles` (def) | 396–425 | {function name, or "" for module code: {"writer", "reader", "clearer"}} for one file. | |
| `artifact_roles` (def) | 428–429 | (no docstring) | |
| `orphan_handoffs` (def) | 432–479 | Hooks that write a hand-off file nothing reads — a detector with no actor. | |
| `disagreements` (def) | 482–586 | Where one part of the tree contradicts another. | |
| `main` (def) | 589–625 | (no docstring) | |

#### `workforce/bin/wf-map` (672 lines)

Purpose: wf-map — where to go in the code, GENERATED ON EVERY CALL AND NEVER STORED.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `git_env` (def) | 105–107 | The environment every vcs call gets: no optional writes, no prompts. | |
| `clip` (def) | 141–144 | One line, no tabs, bounded — every row printed goes through here. | |
| `inside` (def) | 147–158 | The resolved path, or None when it escapes `root`. | |
| `read_capped` (def) | 161–172 | (text, truncated)` — or `(None, False)` when it cannot be read as text. | |
| `language` (def) | 175–191 | python` \| `shell` \| `markdown` \| `generic`, from the name then the shebang. | |
| `first_doc` (def) | 194–220 | The first docstring or comment line belonging to the definition on line `i`. | |
| `banner` (def) | 223–235 | The section title declared at line `i`, or "". | |
| `outline` (def) | 238–287 | Rows of `(lineno, depth, kind, label, note)`, in file order. | |
| `print_outline` (def) | 290–319 | (no docstring) | |
| `git_root` (def) | 322–332 | root` when it is inside a git work tree and git is usable, else None. | |
| `topic_git` (def) | 335–360 | Per-word hits from `git grep`, which honours .gitignore for free. | |
| `topic_walk` (def) | 363–407 | The no-git fallback: one bounded walk, text files only. | |
| `print_topic` (def) | 413–433 | (no docstring) | |
| `have` (def) | 436–439 | True when `rel` is a regular file inside `root` — read as a FACT, never run. | |
| `fixture_cases` (def) | 442–471 | Conformance cases naming `rel`, read STATICALLY out of `expectations.json`. | |
| `handbook_checks` (def) | 474–504 | Every handbook `Check:`/`Regression:`/`Negative:` line naming `rel` or its directory. | |
| `test_names` (def) | 527–532 | The basenames, extension stripped, that name a test of `stem`. | |
| `named_tests` (def) | 535–565 | Files whose NAME says they test `rel` — directories listed, nothing opened. | |
| `print_tests` (def) | 568–608 | What covers `rel`: the commands that answer it, the test files named after it, the fixtures a text read is sure of, and the handbook checks that name it. | |
| `main` (def) | 611–668 | (no docstring) | |

#### `workforce/bin/wf-memory` (429 lines)

Purpose: wf-memory — catch a rule kept in Claude Code's per-account memory, so it is applied in the project, and record which ones were. wf-memory --scan [--root <project>] wf-memory --record <memory file>...

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_sibling` (def) | 70–84 | A sibling shipped script imported by path, leaving no bytecode in `bin/`. | |
| `acct` (def) | 90–94 | (no docstring) | |
| `_line` (def) | 97–99 | (no docstring) | |
| `classify` (def) | 102–118 | (kind, type, hash, description) for one memory file. kind: index, personal, rule, or unreadable. | |
| `entries` (def) | 121–133 | Every memory file this project can be reached through, classified: [{cfg, proj, path, name, kind, type, hash, desc, ancestor}]. | |
| `ledger_dir` (def) | 137–151 | <root>/.claude/workforce/carried-memory`, or None. | |
| `load_ledger` (def) | 154–162 | (no docstring) | |
| `status` (def) | 165–171 | carried, changed or uncarried, for a rule entry against the ledger rows. | |
| `open_rules` (def) | 174–191 | The rules not carried, one per distinct content: [(entry, state, copies, accounts)]. | |
| `memory_target` (def) | 195–208 | (config dir, store name) when `file_path` is a memory file under a config dir's `projects/<store>/memory/`, else None. | |
| `on_write` (def) | 211–227 | (no docstring) | |
| `on_start` (def) | 230–247 | (no docstring) | |
| `hook` (def) | 250–266 | (no docstring) | |
| `_list` (def) | 270–298 | Print `es` folder by folder. | |
| `scan` (def) | 301–322 | (no docstring) | |
| `inside` (def) | 325–334 | path` relative to `root` when it lies inside it and is no link anywhere below; else None. | |
| `record` (def) | 337–373 | (no docstring) | |
| `backup` (def) | 376–400 | (no docstring) | |
| `main` (def) | 403–425 | (no docstring) | |

#### `workforce/bin/wf-model-lanes` (1255 lines)

Purpose: wf-model-lanes — keep every model-pinned file on the model its lane selects. wf-model-lanes --root <tree> plan: list, resolve, report, write nothing wf-model-lanes --root <tree> --judge PATH LANE WHY … plan with these lane judgments …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_unquote` (def) | 102–106 | (no docstring) | |
| `frontmatter` (def) | 109–140 | (fields, line index per key, the file's lines)` or None when there is no `---` block. | |
| `description_hash` (def) | 143–144 | (no docstring) | |
| `_model_cell` (def) | 149–152 | (no docstring) | |
| `_effort_cell` (def) | 155–157 | (no docstring) | |
| `_lane_of` (def) | 160–172 | The lane a row's first cell names, or None. | |
| `_header_cols` (def) | 181–191 | {"model", "effort", "tier"}` → column index, read off a table's header row, or None when the header names no Model column. | |
| `parse_lineup` (def) | 194–274 | ({lane: {"model", "effort"}}, {employee: {"model", "effort"}})` from an org-config. | |
| `parse_advisor` (def) | 277–301 | The advisor model an org-config records, or None. | |
| `lineup_source` (def) | 304–316 | (text, source label)` of the file the lineup is read from, or None when neither can be read. | |
| `load_lineup` (def) | 319–325 | (lanes, overrides, source label)`, or None when neither file can be read. | |
| `lineup_lines` (def) | 328–349 | The lineup as lines — each lane's model and effort and the work it is for, then the advisor — or None when no lineup can be read. | |
| `lineup_lines.note` (def) | 340–341 | (no docstring) | |
| `resolve` (def) | 352–385 | (model, effort, source)` for one file, per `org-config.template.md` § Resolution. | |
| `_realpath` (def) | 390–394 | (no docstring) | |
| `installer_paths` (def) | 397–408 | Every path a workforce install recorded writing, from both possible records. | |
| `candidates` (def) | 411–423 | Every file that could pin a model, in a stable order, project-relative. | |
| `_read` (def) | 426–431 | (no docstring) | |
| `enumerate_files` (def) | 434–467 | One row per distinct file that pins a model. | |
| `load_record` (def) | 472–478 | (no docstring) | |
| `save_record` (def) | 481–489 | (no docstring) | |
| `rewrite` (def) | 494–533 | Set `model:` and `effort:` in place and re-read; return the error, or None. | |
| `_symlinks` (def) | 536–537 | (no docstring) | |
| `superseded_map` (def) | 557–587 | {old: (successor, since)}` from the template's Superseded models table, each chain followed to its last successor. | |
| `_id_rx` (def) | 590–592 | The ID as a whole token: `claude-fable-5-1` never matches inside `claude-fable-5-10`. | |
| `config_hits` (def) | 595–641 | [(line index, old, label)]` — every recorded choice of a superseded ID in an org-config. | |
| `_sibling` (def) | 644–658 | A sibling shipped script, imported by path, leaving no bytecode in the shipped bin/. | |
| `_strict_json` (def) | 661–675 | The parsed object, or None when it is not one or carries a duplicate key: the harness keeps one of two duplicates, and a rewrite would silently choose for it. | |
| `_strict_json.pairs` (def) | 664–670 | (no docstring) | |
| `superseded_refusal` (def) | 678–699 | Why no recorded choice in this project may be moved, or None. | |
| `read_marker` (def) | 702–715 | {"template": digest, "moved": {old: {"to", "on"}}}` — what this project (or, given `path`, this config root) was moved off. | |
| `template_digest` (def) | 718–725 | sha256 of the shipped template's bytes. | |
| `find_superseded` (def) | 728–768 | Every recorded choice of a superseded ID in this project, read-only. | |
| `find_superseded.hit` (def) | 736–739 | (no docstring) | |
| `_move_config` (def) | 771–789 | Rewrite the found lines of the org-config in place, through a link to a target inside the project, and re-read. | |
| `_move_settings` (def) | 792–799 | A project settings file's `advisorModel`, moved by `_swap_advisor` once `wf-settings-apply`'s own per-file refusal lets it be written. | |
| `_swap_advisor` (def) | 802–825 | Change ONLY the value of the top-level `advisorModel` key — the characters of the old ID and nothing else, so every other byte of the file is as it was (never load-and-dump). | |
| `_write_marker` (def) | 828–842 | (no docstring) | |
| `heal_superseded` (def) | 845–938 | Move every recorded choice of a superseded model ID to its successor, ONCE per project. | |
| `heal_superseded_user` (def) | 945–1028 | Move the USER-SCOPE `advisorModel` off a superseded model to its successor, ONCE per personal config root. | |
| `main` (def) | 1033–1251 | (no docstring) | |

#### `workforce/bin/wf-org-chart` (925 lines)

Purpose: wf-org-chart — the producer for the org chart's header and Per-Employee Detail lines. wf-org-chart --root <project> report what the chart would become, write nothing wf-org-chart --root <project> --execute write it [--date YYYY-MM-DD] …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_load_sibling` (def) | 69–87 | Import a sibling shipped script by path, without leaving bytecode in `bin/`. | |
| `_clean` (def) | 130–132 | Untrusted text on its way into a chart line: one line, bounded, comment markers defanged. | |
| `_inside` (def) | 135–136 | (no docstring) | |
| `record_fields` (def) | 141–155 | {key: value}` from the ORG-RECORD block, first occurrence of each key, or None. | |
| `employees` (def) | 158–177 | [{name, rel, fields, body}]` for every agent file, sorted by name. | |
| `_cap` (def) | 180–184 | (no docstring) | |
| `fan_out` (def) | 187–214 | (headcount, departments, worst-case entry fan-out, orphans)` over governed handbooks. | |
| `fan_out.worst` (def) | 206–210 | (no docstring) | |
| `_when` (def) | 256–272 | (lo, hi, date)` in epoch seconds for an ISO date or date-time, or None. | |
| `_run_start` (def) | 275–283 | (epoch, date)` the run id encodes, or `(0, None)` when it encodes none. | |
| `_mtime` (def) | 286–290 | (no docstring) | |
| `_probe_target` (def) | 305–322 | (no docstring) | |
| `_table_rows` (def) | 325–345 | [(name, verdict)]` from a TSV or a markdown table, in file order. | |
| `_ev` (def) | 348–350 | (no docstring) | |
| `parent_run` (def) | 360–362 | (no docstring) | |
| `run_dirs` (def) | 365–373 | The run's own directory and each of its wave directories that exists, in order. | |
| `_cited_runs` (def) | 376–377 | (no docstring) | |
| `_close_superseded` (def) | 388–401 | (no docstring) | |
| `collect_verdicts` (def) | 404–503 | {name: [evidence]}` from every record above, for the agents in `names`. | |
| `_kind` (def) | 509–512 | (no docstring) | |
| `_at` (def) | 515–516 | (no docstring) | |
| `_shown` (def) | 519–523 | (no docstring) | |
| `latest_verdicts` (def) | 526–529 | The verdicts nothing supersedes: one supersedes another only when its time starts after the other's ends. | |
| `release_line` (def) | 532–561 | (line, state)` where state is PASS \| NOT-RELEASED \| NOT-PROBED \| UNRELEASED \| ADOPTED. | |
| `stamp_line` (def) | 564–582 | (line, drift)` — the contract-stamp state as `wf-stamp` computes it. | |
| `deny_line` (def) | 587–619 | The measured deny line: workforce-owned deny rules still live in the project settings. | |
| `harness_version` (def) | 622–633 | (no docstring) | |
| `set_header` (def) | 636–678 | Rewrite the owned header lines in place. | |
| `set_header.find` (def) | 645–646 | (no docstring) | |
| `rebuild_block` (def) | 683–708 | A block with its two owned lines replaced (continuation lines included) and the Role line left exactly as it was — or the UNWRITTEN marker where it has none. | |
| `set_detail` (def) | 711–760 | Rewrite `## Per-Employee Detail` in place. | |
| `_block_of` (def) | 763–771 | (no docstring) | |
| `release_states` (def) | 776–784 | {name: (Release line, state)}` for each readable agent file. | |
| `transform` (def) | 787–821 | (new text, report)`. | |
| `print_report` (def) | 824–856 | (no docstring) | |
| `main` (def) | 859–921 | (no docstring) | |

#### `workforce/bin/wf-org-sync` (859 lines)

Purpose: wf-org-sync — keep an org chart that already exists current with the files on disk.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_text` (def) | 134–141 | A file's text, or None when it cannot be read as UTF-8. | |
| `frontmatter` (def) | 144–164 | {name, model, effort, description}` from a `---` block, values only for keys present. | |
| `project_agents` (def) | 167–202 | ({name: relative path}, [unchartable])` for every agent file under `.claude/agents`. | |
| `safe_label` (def) | 205–211 | A name on its way into a note — and a note goes into the `Synced:` HTML comment and into the hook's own `additionalContext`. | |
| `summarize` (def) | 214–220 | The notes as one clause, bounded. | |
| `project_skills` (def) | 223–231 | [(name, description)]` for each project skill, generated ones excluded. | |
| `_norm_header` (def) | 234–235 | (no docstring) | |
| `_norm_name` (def) | 238–250 | A roster cell reduced to the name it states: a link's text, backticks and emphasis at the ends, and the `@agent-` prefix. | |
| `split_row` (def) | 253–261 | A markdown table row's cells, outer pipes dropped. | |
| `is_separator` (def) | 264–266 | (no docstring) | |
| `_table_at` (def) | 269–284 | (headers, header_index, last_data_index)` for the first table at or after `start`, stopping at the next `## ` heading. | |
| `find_roster` (def) | 287–317 | (header_cells, header_index, last_data_index)` for the ROSTER table, or None. | |
| `is_charted` (def) | 320–338 | Does `text` already name this agent, as a whole token? | |
| `is_org_chart` (def) | 341–343 | Does this file read as a workforce org chart? | |
| `chart_target` (def) | 346–360 | (realpath, refusal)` for the file the chart path names. | |
| `cell_value` (def) | 363–385 | The one cell an adopted row may carry for a column of this name. | |
| `escape_cell` (def) | 388–413 | One line, bounded, and unable to break out of the cell or the block it sits in. | |
| `section_body` (def) | 416–424 | The lines under `## heading` up to the next `## `, or "" when it is absent. | |
| `placement` (def) | 427–445 | Where the chart already places this skill: `Orchestrators`, `Mechanicals`, both, or `not yet classified`. | |
| `skills_table` (def) | 448–458 | (no docstring) | |
| `atomic_write` (def) | 461–492 | Replace `real`'s content, temp-file-and-rename in its own directory. | |
| `open_chart` (def) | 495–516 | (target, text, refusal)` — the file to write, its bytes, or why neither. | |
| `apply_skills` (def) | 519–568 | Rewrite the one marker-delimited `## Skills` block, in place in `lines`. | |
| `apply_roster` (def) | 571–627 | Adopt what is on disk and not charted; ghost what is charted and gone. | |
| `_set_cell` (def) | 640–654 | cell` with its value(s) replaced by `want` (one value, or a (model, effort) pair, either member None to keep what is there), every other byte kept. | |
| `apply_models` (def) | 657–741 | Keep every roster row's model and effort cells equal to its agent file's frontmatter. | |
| `sync` (def) | 744–777 | (new_text_or_None, notes, problems, target, stale)` for this project's chart. | |
| `emit` (def) | 780–793 | The one output channel. | |
| `main` (def) | 796–855 | (no docstring) | |

#### `workforce/bin/wf-passages` (833 lines)

Purpose: wf-passages — which template passages each handbook holds, named by ID and hash. wf-passages --root <dir> every governed handbook: each passage its tier carries, and whether it holds the current text.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_sibling` (def) | 135–142 | (no docstring) | |
| `slug` (def) | 145–146 | (no docstring) | |
| `section_key` (def) | 149–152 | A `## ` heading's name up to its first ` — ` or ` (`. | |
| `digest` (def) | 155–156 | (no docstring) | |
| `squash` (def) | 159–160 | (no docstring) | |
| `units` (def) | 163–199 | The matchable sentences of a copied passage, list markers stripped and whitespace collapsed. | |
| `parse` (def) | 202–258 | {id: {"kind", "tiers", "units", "hash"}} for one pair of template texts. | |
| `_read` (def) | 261–266 | (no docstring) | |
| `current` (def) | 269–274 | The installed templates' passages, or None when the handbook template cannot be read. | |
| `history` (def) | 277–289 | {id: [(since, hash or None, [unit text])]} oldest first, from `changes/passages.json`, or None when it is absent or malformed: past versions are then unknown, never empty. | |
| `build_history` (def) | 292–313 | The `changes/passages.json` object for [(version, passages)] oldest first: each passage's versions as (since, hash, units), a hash of None while it is absent, and every unit's text stored once. | |
| `vkey` (def) | 316–317 | (no docstring) | |
| `read_record` (def) | 321–336 | ({id: hash or '?'} from the ORG-RECORD's `passages:` line, None when it has none), or False when the line is there and does not parse: a record nobody can read. | |
| `record_span` (def) | 339–344 | (no docstring) | |
| `write_record` (def) | 347–361 | The body with its `passages:` line set to `record`, inside the ORG-RECORD block just before its END line; None when the block has no END. | |
| `tier_of` (def) | 364–367 | (no docstring) | |
| `stamp_of` (def) | 370–373 | (no docstring) | |
| `expected` (def) | 376–377 | (no docstring) | |
| `_regex` (def) | 380–383 | (no docstring) | |
| `finder` (def) | 386–396 | found(unit) over the handbook's text with whitespace collapsed. | |
| `finder.found` (def) | 391–395 | (no docstring) | |
| `evidence` (def) | 399–416 | found(unit), except that a unit the current version no longer has counts only where no current unit explains its match. | |
| `evidence.held` (def) | 409–415 | (no docstring) | |
| `versions_for` (def) | 419–430 | [(since, hash or None, units)] the handbook can hold, oldest first, current last. | |
| `introduced_with` (def) | 433–442 | The units brought in by each release that dropped one of `gone` from version `since` of a passage. | |
| `match` (def) | 445–494 | (state, since): which version of a passage the handbook's text holds. state is current \| stale \| missing \| unknown; `since` names the version found or the floor. | |
| `holdings` (def) | 497–531 | {id: (state, evidence, since)} for every passage the handbook's tier carries, or a str naming why it cannot be told. evidence is `recorded` or `matched`. | |
| `governed` (def) | 534–549 | ([(name, path, body)], [unreadable name]) for the handbooks workforce authored. | |
| `report` (def) | 553–577 | (no docstring) | |
| `show` (def) | 580–623 | (no docstring) | |
| `add_only` (def) | 626–634 | (the hash of version `since`, whether the current version only added to it and the text holds no unit any version has since removed or changed). | |
| `too_old` (def) | 637–662 | Why an own-words record of `pid` on this authority is held, or None. | |
| `record` (def) | 665–806 | (no docstring) | |
| `main` (def) | 809–829 | (no docstring) | |

#### `workforce/bin/wf-permissions` (245 lines)

Purpose: wf-permissions — a permission grant that does nothing is a defect, not a spare. wf-permissions --root <dir> report inert path grants, write nothing wf-permissions --root <dir> --apply repair the ones workforce owns WHY THIS EXISTS.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_load` (def) | 63–71 | (data, error). | |
| `_allow` (def) | 74–77 | (no docstring) | |
| `classify` (def) | 80–126 | Every inert path grant found, with who owns it and what to do about it. | |
| `apply_repairs` (def) | 129–180 | Rewrite settings and the sidecar together. | |
| `main` (def) | 183–241 | (no docstring) | |

#### `workforce/bin/wf-preflight` (409 lines)

Purpose: wf-preflight — find the settings and the env that would stop an audit before it starts. wf-preflight --root <tree> human table of mission-blockers + remedies wf-preflight --root <tree> --json machine-readable, for the settings-scout agent …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `config_root` (def) | 59–62 | Personal config root. $CLAUDE_CONFIG_DIR relocates the whole ~/.claude tree (scopes.md § Installing into a specific CLAUDE_CONFIG_DIR). | |
| `load` (def) | 70–77 | (no docstring) | |
| `project_scope_paths` (def) | 80–85 | The project-visible settings files. | |
| `grant_union_paths` (def) | 88–94 | For the missing-grants diff only: grants concatenate across scopes (platform.md fact 17), so a grant already in force in USER scope is not missing. | |
| `_rules` (def) | 97–100 | (no docstring) | |
| `_touches_workforce` (def) | 103–107 | A permission rule string that names one of the audit's write targets. | |
| `discover` (def) | 110–214 | (no docstring) | |
| § RUNTIME OVERRIDES — read from the process environment, reported, never blocking. | 217–229 | A `deny` rule refuses the audit's write. | |
| `runtime_overrides` (def) | 234–290 | The env vars that outrank an employee's frontmatter, as receipt rows. | |
| `probe_automode` (def) | 293–328 | Best-effort: does this CLI have an auto-mode config? | |
| `main` (def) | 331–405 | (no docstring) | |

#### `workforce/bin/wf-protect-directives` (227 lines)

Purpose: wf-protect-directives — PostToolUse hook guarding immutable directive blocks.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `emit` (def) | 69–72 | The only output channel. | |
| `normalize` (def) | 75–77 | Same normalization `checksums` uses: trailing whitespace and final newline. | |
| `main` (def) | 80–217 | (no docstring) | |

#### `workforce/bin/wf-prune` (2541 lines)

Purpose: wf-prune — what a project's run scratch holds, what of it is still needed, and the rest.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_sibling` (def) | 250–259 | A sibling script imported by path, as `wf-heal` imports `wf-task-tag`. | |
| `_posix` (def) | 262–263 | (no docstring) | |
| `_read` (def) | 266–275 | Text of a regular file that is not a link, or None. | |
| `_defang` (def) | 278–282 | One line of untrusted text: control characters out, whitespace collapsed, capped. | |
| `scan_scope` (def) | 287–318 | (tracked, note) for the findings scan outside `.claude/`. | |
| `scan_enters` (def) | 321–334 | True when a findings scan walks into folder `d` of project-relative `rel_dp`: the rule above CLAUDE_HOMES. | |
| `scan_reads` (def) | 337–345 | True when a findings scan reads loose file `fn` of a folder it entered. | |
| `shipped_files` (def) | 348–353 | Real paths of the files a workforce install wrote into this project, from its record. | |
| `walk_entries` (def) | 356–382 | Every entry under `top`, never following a link: (rel, kind, size, mtime). kind is 'file', 'link' or 'dir'. | |
| `file_kind` (def) | 385–407 | The bloat class a file under a run is counted in, for the table. | |
| `eval_citations` (def) | 415–436 | Paths under `work/` that any file under `evals/` names, as relative paths or globs. | |
| `resolve_citations` (def) | 439–459 | {work-relative path: citation} for every existing path a citation names. | |
| `cited` (def) | 462–467 | The citation protecting work-relative `rel` (it, an ancestor, or a descendant). | |
| `read_job` (def) | 472–483 | The `key: value` lines of a JOB.md, as data, or None. | |
| `job_closed` (def) | 486–488 | A JOB.md whose `handoff:` line reads `consumed …` (picked up) or `closed …`. | |
| `open_job_refs` (def) | 491–507 | (paths, bare): the `work/<name>` and `jobs/<name>` paths, and the bare tokens, written in the JOB.md files of an open job that survive its flatten (`kept(rel)`): the top one, those in depth-1 `from-*` folders, and any it lifts. | |
| `job_ref` (def) | 510–514 | True when an open job's JOB.md names this `work/` or `jobs/` folder: by its path, or by its bare name when that name holds a digit (see RUN_ID_RX). | |
| `config_roots` (def) | 517–530 | (no docstring) | |
| `session_live` (def) | 533–545 | The handoff skill's held test: that session's transcript changed within the window. | |
| `last_write` (def) | 548–554 | When a folder's work last moved: its newest file. | |
| `from_depth` (def) | 557–573 | Deepest chain of nested `from-*` folders in a job, and the depth-2+ folders. | |
| `nested_of` (def) | 583–588 | The nested `from-*` tree (one of `nested`) a job-relative path lies in, or None. | |
| `job_cites` (def) | 591–609 | The members of `files` (job-relative file paths) that a JOB.md's text names. | |
| `lift_target` (def) | 612–620 | The handoff skill's step 3 rule for a file inside a nested fold-in: it goes to `from-<the innermost from-* folder on its path>/<the rest of its path>`, one level under the job. | |
| `plan_lifts` (def) | 623–666 | One open job's lifts: ({tree: [(rel, bytes, target)]}, {tree: [(rel, why)]}, unmatched). | |
| `gate_history_names` (def) | 671–686 | (no docstring) | |
| `stamp_queue_files` (def) | 691–729 | [(project-relative path, size, finished, [run names it names], is_queue)]. | |
| `outcome_ids` (def) | 734–741 | (no docstring) | |
| `report_summary` (def) | 744–759 | What the report says happened: a verdict line, else its first heading, else its first non-empty line. | |
| `outcome_line` (def) | 762–766 | (no docstring) | |
| `Plan` (class) | 771–778 | (no docstring) | |
| `Plan.__init__` (def) | 772–778 | (no docstring) | |
| `_subtree_units` (def) | 781–836 | Minimal delete units under a folder: whole subtrees with nothing kept, else files. | |
| `_subtree_units.sizes` (def) | 803–813 | (no docstring) | |
| `_subtree_units.visit` (def) | 815–825 | (no docstring) | |
| `classify` (def) | 839–1144 | The KEEP / DROP / PROPOSE plan. | |
| `tracked_counts` (def) | 1147–1161 | Files git tracks under work/ and jobs/, or None outside a work tree. | |
| `_fid` (def) | 1166–1167 | (no docstring) | |
| `_area` (def) | 1170–1175 | fixture', 'copy' or 'live' for a project-relative path. | |
| `_copy_dir` (def) | 1178–1181 | (no docstring) | |
| `_container` (def) | 1184–1201 | The copy folder a project-relative path lies in, or None for a live home. | |
| `_unmanaged` (def) | 1204–1229 | text` with the regions workforce writes removed: everything above `WF-PRINCIPLES END`, then each START marker (MANAGED_START_RX) through its own END. | |
| `_prose` (def) | 1232–1240 | True when quoted text `q` reads as something a person said: see PROSE_CODE_RX. | |
| `_quote_segments` (def) | 1243–1270 | (text, is_value) pairs a file's quotes are read from, managed regions removed (_unmanaged). | |
| `_quotes` (def) | 1273–1287 | Every distinct prose quote in a file, whitespace collapsed. | |
| `text_files` (def) | 1290–1313 | Project text files a record scan reads (`scan_enters`): (rel, text). | |
| `find_b1_files` (def) | 1316–1366 | Byte-identical copies, as B1 items for `b1_findings`: one per copy file whose bytes also live elsewhere, `live` False when no live file holds them. | |
| `newest_write` (def) | 1369–1382 | The newest mtime of the files at or under a project-relative path, links not followed, or None when it holds none. | |
| `b1_findings` (def) | 1385–1466 | (findings, summary): B1 per copy folder (`_container`), its duplicated items counted, and the action the plan already takes on that folder: `drop` when the plan deletes copies in it, `keep` when it keeps them all (held, open job … | |
| `b1_findings.under` (def) | 1403–1409 | (no docstring) | |
| `find_text_patterns` (def) | 1469–1564 | (findings, B1 quote items): B2, B3, B4 and B5 findings, and one B1 item per copy file holding a prose quote that a live file also holds. | |
| `work_texts` (def) | 1567–1582 | Text files under work/ and jobs/, for the quote-copy count (B1). | |
| `_prompt_bytes` (def) | 1585–1600 | (no docstring) | |
| `_home_rank` (def) | 1603–1610 | Where a shared quote's rule belongs, lowest first: a rule file (`_is_rule_file`), other Markdown under `.claude/`, other prose, then data. | |
| `_is_rule_file` (def) | 1613–1618 | (no docstring) | |
| `principle_findings` (def) | 1625–1672 | B3 trim findings for the project's own principles, the entries below the shipped block's end marker, by the four criteria `procedures/principles.md` § Entry shape names: over 600 characters from its number to the end of its `Source:` line … | |
| `_units` (def) | 1675–1687 | (heading, body) per `##`/`###` section and per top-level numbered item. | |
| `find_b5` (def) | 1690–1734 | Entity data scattered: a collection member's name found in many files outside it. | |
| `find_b6_b7` (def) | 1737–1789 | (no docstring) | |
| `find_b8` (def) | 1792–1838 | Preload growth: wf-context's per-spawn bytes against the ceilings, plus quote share. | |
| `guard` (def) | 1843–1868 | None when the unit at project-relative `rel` may be deleted, else the refusal. | |
| `remove_unit` (def) | 1871–1885 | Delete one unit that `guard` passed just before this call. sec-eval: guard-then-delete is two resolutions of one path (CWE-367). | |
| `lift_file` (def) | 1888–1939 | Move one file out of the nested tree `unit` to depth 1 of its job, after the backup and before the tree is deleted. | |
| `_inside` (def) | 1942–1944 | (no docstring) | |
| `_private_top` (def) | 1947–1960 | Make `top`, or accept it, only as a real folder this user owns that no one else can write into. | |
| `backup_location` (def) | 1963–2002 | (folder, note) for the one backup, outside the project, or raises naming every try. | |
| `backup_units` (def) | 2005–2053 | One verified zip of every unit, written outside the project. | |
| `append_outcomes` (def) | 2056–2071 | (no docstring) | |
| `work_ignore_text` (def) | 2076–2094 | work/.gitignore`: everything ignored except the eval-cited captures. | |
| `_gi` (def) | 2097–2104 | A path escaped for a .gitignore line: leading `#`/`!`, spaces at the end, globs. | |
| `cited_work_paths` (def) | 2107–2114 | Eval-cited paths that exist, as `work/`-relative POSIX paths, dirs ending in `/`. | |
| `untrack` (def) | 2117–2162 | (no docstring) | |
| `digest` (def) | 2177–2181 | (no docstring) | |
| `read_uncurated` (def) | 2184–2189 | The folders a `--uncurated` file names, one project-relative path a line; blank lines and `#` comments skipped. | |
| `keep_uncurated` (def) | 2192–2207 | Step 6p P3: a folder whose curation reader failed twice stays this run. | |
| `keep_uncurated.hit` (def) | 2196–2198 | (no docstring) | |
| `build` (def) | 2210–2256 | (no docstring) | |
| `_mb` (def) | 2259–2260 | (no docstring) | |
| `print_report` (def) | 2263–2338 | (no docstring) | |
| `execute` (def) | 2341–2465 | (no docstring) | |
| `execute.left_reason` (def) | 2363–2367 | (no docstring) | |
| `main` (def) | 2468–2537 | (no docstring) | |

#### `workforce/bin/wf-ratchet` (273 lines)

Purpose: wf-ratchet — monotonic improvement across audit runs, without a count. wf-ratchet --root <tree> compare findings to the baseline wf-ratchet --root <tree> --capture write the baseline from current findings, PRESERVING any hand-set `state` / …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `read` (def) | 50–56 | A diagnostic must not die on the input it exists to diagnose. | |
| `findings` (def) | 63–83 | (no docstring) | |
| `load_baseline` (def) | 92–98 | (no docstring) | |
| `split_cells` (def) | 123–125 | The cells of a table row, honouring `\\|` as a literal pipe. | |
| `unescape_cell` (def) | 128–130 | Markdown `\\|` back to the literal pipe the human meant. | |
| `escape_cell` (def) | 133–135 | A literal pipe back to markdown `\\|`, so the row it is written into parses. | |
| `annotations` (def) | 138–163 | The `state` and `why` a human wrote into an existing baseline, keyed the same way a finding is. | |
| `capture` (def) | 166–207 | (no docstring) | |
| `main` (def) | 223–269 | (no docstring) | |

#### `workforce/bin/wf-remainder` (830 lines)

Purpose: wf-remainder — the invocation manifest that makes a reduction a transform. wf-remainder --manifest <SKILL.md> print the invocable surface, sorted wf-remainder --diff <before> <after> exit 1 on ANY surface change wf-remainder …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_load_census` (def) | 72–96 | Import the sibling `wf-census` for its exclusion loader — one owner, never a second copy. | |
| `_load_sibling` (def) | 99–114 | Import a sibling shipped script by path, without leaving bytecode in `bin/`. | |
| `_section_span` (def) | 179–193 | (start, end) of a section by heading text, or None. | |
| `apply_cut` (def) | 196–208 | Remove each named section. | |
| `marker_state` (def) | 211–232 | (sacred, counts) — what a reduction must not disturb. | |
| `_connection_spans` (def) | 235–248 | Character ranges covered by a `## Connection` section. | |
| `manifest` (def) | 251–280 | The invocable surface, as a sorted list of typed tokens. | |
| `has_interface` (def) | 286–289 | True when the text already declares `## Interface` as a heading of its own. | |
| `add_interface` (def) | 292–338 | Insert the three-row `## Interface` section. | |
| `read` (def) | 341–343 | (no docstring) | |
| `_emit_diff` (def) | 346–362 | (no docstring) | |
| `dead_scripts` (def) | 413–455 | [(skill_path, token, verdict)] for path-shaped script tokens that do not resolve. | |
| `_config_root` (def) | 503–504 | (no docstring) | |
| `_text` (def) | 507–513 | A file's text, or "" when it is unreadable or not UTF-8 — a scan never dies on one file. | |
| `swept_skills` (def) | 516–533 | Names of skills the conversion journal records as swept, that are still gone. | |
| `_installer_paths` (def) | 536–542 | Every path a workforce install recorded writing, from both possible records. | |
| `swept_refs` (def) | 545–595 | (swept names, [(relpath, line, token, bucket)]) — surviving references to a swept skill. | |
| `main` (def) | 598–826 | (no docstring) | |
| `main.rel` (def) | 605–606 | (no docstring) | |

#### `workforce/bin/wf-runlength` (380 lines)

Purpose: wf-runlength — how long agents actually run, and how much context they peak at.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `config_root` (def) | 97–101 | Personal config root. | |
| `under_root` (def) | 104–106 | A relative path argument is relative to --root, absolute is used as given. | |
| `store_name` (def) | 109–117 | The store directory name Claude Code uses for a project path. | |
| `derive_store` (def) | 120–132 | Candidate store directories for a project root, in resolution order. | |
| `measure_file` (def) | 135–186 | (tool_calls, peak_context_tokens) for one transcript. | |
| `pct` (def) | 189–200 | NEAREST-RANK order statistic: a[ceil(p*n)], 1-based, clamped. | |
| `distribution` (def) | 203–209 | (no docstring) | |
| `crossings` (def) | 212–218 | (no docstring) | |
| `layer` (def) | 221–242 | (no docstring) | |
| `fmt_row` (def) | 245–253 | (no docstring) | |
| `fmt_row.f` (def) | 248–249 | (no docstring) | |
| `fmt_crossings` (def) | 256–261 | (no docstring) | |
| `report` (def) | 264–289 | (no docstring) | |
| `main` (def) | 292–376 | (no docstring) | |

#### `workforce/bin/wf-seed` (567 lines)

Purpose: wf-seed — propagate workforce-authored evaluator additions into an installed catalog. wf-seed --root <tree> dry run: report what each catalog would receive wf-seed --root <tree> --execute write the machine-owned additions region wf-seed …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_slot_candidates` (def) | 110–131 | Ordered places the shipped additions slots can live. | |
| `_slot_dir` (def) | 134–159 | The directory holding the shipped additions slot, or None. | |
| `_rel_candidates` (def) | 162–170 | The relative paths a catalog file may occupy inside an installed skill: the skill root, then `references/`. | |
| `_resolve_one` (def) | 173–178 | Relative path of `name` inside an installed skill; first existing wins. | |
| `_seeded_region_file` (def) | 181–186 | The file this catalog was last seeded into, from the anchor's `region-file=`. | |
| `_resolve_target` (def) | 189–207 | (relative, absolute, tried) for the catalog file that receives the region. | |
| `_slot_version` (def) | 210–217 | Read `<!-- <key>-additions-version: N -->` from the slot's first line. | |
| `_ends_inside_immutable` (def) | 220–229 | True iff end-of-file sits inside an open immutable span — the one condition that leaves no legal insertion point at the end. | |
| `_immutable_spans` (def) | 232–244 | (open_line, close_line) 1-indexed, for naming the spans in a refusal (§ When the catalog cannot be appended: 'name the file and the spans, or do not make the claim'). | |
| `_anchor_seeded` (def) | 247–256 | Parse the additions-seeded record wf-seed maintains. | |
| `_region_version` (def) | 259–262 | Version of the WF-ADDITIONS region already present in the target file, or None. | |
| `retired_anchor` (def) | 283–306 | anchor_text` with its `additions-seeded` record rewritten to `method=retired`. | |
| `plan_catalog` (def) | 309–441 | Compute the disposition for one evaluator directory without writing anything. | |
| `_render` (def) | 444–451 | Return target_text with the WF-ADDITIONS:<tag> region inserted or replaced at EOF. | |
| `_write_anchor_line` (def) | 454–463 | Place a fresh additions-seeded record: just after the top version anchor comment if present, else at the very top. | |
| `_write_anchor` (def) | 466–472 | Insert/replace the machine-readable additions-seeded record in the anchor. | |
| `apply_catalog` (def) | 475–486 | Perform the writes for a `seed` plan. | |
| `run` (def) | 489–507 | (no docstring) | |
| `main` (def) | 510–563 | (no docstring) | |

#### `workforce/bin/wf-settings-apply` (3741 lines)

Purpose: wf-settings-apply — the producer for the one write a human must run by hand. wf-settings-apply --root <tree> DISPLAY: print the exact edit, write nothing wf-settings-apply --root <tree> --execute --grants <file|-> wf-settings-apply --root …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_sibling` (def) | 78–94 | A sibling shipped script, imported by path. | |
| `read` (def) | 515–520 | (no docstring) | |
| `load` (def) | 523–531 | (data, error). | |
| `dump` (def) | 534–538 | (no docstring) | |
| `has_workforce_keys` (def) | 541–558 | True if this settings file already carries workforce-owned keys — the marker that it is the file a run has been writing to. | |
| `resolve_project_settings` (def) | 561–576 | The project settings file to write. | |
| `config_root` (def) | 579–584 | Personal config root. $CLAUDE_CONFIG_DIR relocates the whole ~/.claude tree (scopes.md § Installing into a specific CLAUDE_CONFIG_DIR); the installer exports it when a --config-dir install writes the auto-mode grant, so the grant lands in … | |
| `user_settings_path` (def) | 587–588 | (no docstring) | |
| `scopes_collapse` (def) | 591–605 | Are `<root>/.claude` and the personal config root the SAME directory? | |
| `union_settings_paths` (def) | 608–636 | Every settings file in force for `root`, deduped by realpath, project first. | |
| `union_allow` (def) | 639–654 | Every permissions.allow entry across the two project scopes and the user scope. | |
| `owned_root` (def) | 657–664 | Where the reversal record lives, by scope. | |
| `load_owned` (def) | 667–673 | (no docstring) | |
| `is_blanket_bash` (def) | 678–683 | A bare `Bash` or wildcard `Bash(*)` supersedes the user's scoped grants — never added (audit-setup.md § Step 0.8 rule 3b). | |
| `do_grants` (def) | 686–784 | (no docstring) | |
| `hook_script` (def) | 789–800 | The SCRIPT a hook key names, stripping any `@event` suffix. | |
| `hook_command` (def) | 803–836 | The shell-quoted command string for a shipped hook, and the path it names. | |
| `_norm_command` (def) | 839–865 | A hook command reduced to the one form two spellings of the same script share. | |
| `_same_command` (def) | 868–871 | Does this registered hook entry name the same command as `command`? | |
| `_wf_identity` (def) | 874–883 | (script, live)` when this entry names a workforce hook in any form workforce writes, else None — read from the shared resolver (`CENSUS.workforce_hook`). | |
| `_same_agent` (def) | 886–899 | Is this registered entry the SAME agent hook as `inner`? | |
| `_scan_hook` (def) | 902–946 | Is this hook registered in `data`, and does it carry a stale agent prompt? | |
| `_is_this_hook` (def) | 949–957 | Is registered entry `h` this command hook — by spelling, or by script from any live install? | |
| `_holds_on` (def) | 960–967 | Does `data` register this hook on exactly `matcher`? | |
| `_move_prior_matcher` (def) | 970–1006 | Take this hook's rows off every matcher PRIOR_MATCHERS retires; return `(old matchers, the inner hook dicts taken, deleted)`. | |
| `_retarget_records` (def) | 1009–1030 | Point the reversal records of moved rows at the new matcher, or drop the records of deleted ones. | |
| `_move_in` (def) | 1033–1074 | Run the prior-matcher move on one settings file, whose content was `text` when `data` was parsed from it. | |
| `settings_for_scope` (def) | 1077–1084 | The settings file the two wiring writers target, by scope. | |
| `count_registrations` (def) | 1087–1117 | How many times `name` is registered on its event, per scope. | |
| `report_duplicate_firing` (def) | 1120–1168 | Say out loud when a hook is registered in BOTH scopes, or twice in one. | |
| `do_wire_defaults` (def) | 1171–1204 | Wire every DEFAULT hook, in one call. | |
| `installer_rule_target` (def) | 1207–1217 | (settings file, install dir) for `scope`'s installer rule. | |
| `_rules_in` (def) | 1220–1229 | Every string in permissions.<key> across `paths`. | |
| `do_installer_rule` (def) | 1232–1305 | Allow the ONE update command for `scope`, exactly (INSTALLER_RULES). | |
| `undo_installer_rule` (def) | 1308–1343 | --unwire-defaults`'s half for the update rule: remove it only when the record names it, so a rule the user added by hand survives. | |
| `prune_dead_hooks` (def) | 1346–1377 | Remove the retired workforce rows from the file `--wire-defaults` is about to wire. | |
| `_style_file_present` (def) | 1388–1414 | Does any output-styles directory still hold a style called `name`? | |
| `clear_retired_style` (def) | 1417–1492 | Clear a USER-SCOPE `outputStyle` that selects a style workforce retired and whose file is gone. | |
| `move_superseded_advisor` (def) | 1495–1506 | Move a USER-SCOPE `advisorModel` that names a superseded model to its successor, once per config root, printing each `MODEL MOVED` line. | |
| `known_roots` (def) | 1509–1529 | Every personal config root this machine can name for the project: the running one, the default `~/.claude`, and every install the project's own rows point into. | |
| `_complete_install` (def) | 1532–1536 | Does `cfg` hold every currently shipped hook script? | |
| `dead_row_verdict` (def) | 1539–1580 | What a missing workforce row IS, decided by the distribution. | |
| `_load_strict` (def) | 1606–1627 | (data, text, err)`. | |
| `_load_strict.pairs` (def) | 1617–1623 | (no docstring) | |
| `_command_rows` (def) | 1630–1637 | (event, matcher, hook)` for every inner hook of a settings object. | |
| `_render` (def) | 1640–1645 | Serialise the reversal RECORD in its own style. | |
| `_spans` (def) | 1648–1713 | Parse JSON text into nodes that carry their character offsets, so a row can be cut out without re-serialising anything around it. | |
| `_spans.ws` (def) | 1655–1658 | (no docstring) | |
| `_spans.string` (def) | 1660–1668 | (no docstring) | |
| `_spans.value` (def) | 1670–1683 | (no docstring) | |
| `_spans.container` (def) | 1685–1708 | (no docstring) | |
| `_cut` (def) | 1716–1722 | The characters to delete to remove kid `k`: it and the separator on one side. | |
| `_member` (def) | 1725–1729 | (no docstring) | |
| `_retired` (def) | 1732–1733 | (no docstring) | |
| `_next_cut` (def) | 1736–1759 | The span to delete for the first doomed row in `text`, or None: a retired row unless the caller passes its own `doomed(hook)`. | |
| `_strip_rows` (def) | 1762–1779 | text` minus the retired rows' characters and NOTHING else — every other byte of a file the user owns stays as it was (second review, #10: a re-serialise expanded the user's compact `{"allow": [...]}`). | |
| `load_text` (def) | 1794–1805 | (data, text, error)`: `load`'s contract, plus the file's exact characters for a writer that edits in place. | |
| `_inline` (def) | 1808–1812 | Is this container written on one line? | |
| `_line_indent` (def) | 1815–1816 | (no docstring) | |
| `_kid_indent` (def) | 1819–1822 | The whitespace a multi-line container's members are indented by, read off one. | |
| `_value_text` (def) | 1825–1830 | value` as JSON text that starts at column `indent`, in the file's own style. | |
| `_insert_edit` (def) | 1833–1860 | (start, end, replacement)` that inserts `value` (under `key` in an object) as member `at` of container `node`, touching no character already there except, for an empty container, the whitespace between its brackets. | |
| `_next_settings_edit` (def) | 1863–1902 | The first character edit that moves `cur` (parsed from `node`'s text) toward `want`, or None when they are equal. | |
| `_surgical_text` (def) | 1905–1927 | text` edited until it parses to `want`, changing only the characters that must. | |
| `_no_duplicates` (def) | 1930–1937 | (no docstring) | |
| `_write_settings` (def) | 1940–1952 | Write `want` into settings file `spath`, whose content was `text` when it was read (None: absent). | |
| `_atomic_write` (def) | 1955–1993 | Replace `real`'s content. | |
| `_Lock` (class) | 2010–2051 | An exclusive flock on a DIRECTORY, so concurrent session starts in one project heal one at a time and the second finds nothing left to remove. | |
| `_Lock.__init__` (def) | 2017–2018 | (no docstring) | |
| `_Lock.__enter__` (def) | 2020–2046 | (no docstring) | |
| `_Lock.__exit__` (def) | 2048–2051 | (no docstring) | |
| `_record_refusal` (def) | 2054–2081 | Why the reversal record must not be written, or None. | |
| `_inside_project` (def) | 2084–2089 | Does `path` resolve INSIDE the project? | |
| `write_refusal` (def) | 2092–2116 | Why a shipped script must not write `path` for the project at `root`, or None. | |
| `_project_refusal` (def) | 2119–2135 | Why NOTHING in this project may be written, or None: its `.claude` is a personal config root (the project is $HOME, or CLAUDE_CONFIG_DIR points at it) or resolves outside the project, or the one reversal record every removal needs cannot … | |
| `_file_refusal` (def) | 2138–2168 | Why THIS settings file may not be written, or None. | |
| `_retired_rows` (def) | 2171–2178 | [(event, matcher, h, wh, verdict)]` for every missing workforce row, retired or not. | |
| `_without` (def) | 2181–2204 | data` minus the inner hooks whose id() is in `doomed`. | |
| `_record` (def) | 2207–2229 | Append the removals to the reversal record, AFTER the settings file is verified. | |
| `_scan` (def) | 2232–2251 | Read one settings file and classify it. | |
| `_heal_one` (def) | 2254–2278 | Under the lock: re-read, cut the retired rows out, write, verify, then record. | |
| `_run_heal` (def) | 2281–2317 | Classify without a lock; lock and apply only when something is retired. | |
| `_new_result` (def) | 2320–2322 | (no docstring) | |
| `_print_result` (def) | 2325–2348 | Every count, including the zeroes, unless `quiet` and there is nothing to say. | |
| `heal` (def) | 2351–2408 | Remove the project's workforce hook rows whose script the distribution RETIRED. | |
| `_catalog` (def) | 2431–2436 | wf-catalog, loaded once and only by `--unwire-copy`: its kind table and classifier are the one source this mode reads. | |
| `unwire_kind` (def) | 2439–2445 | The catalog kind `word` names, or None. | |
| `_user_refusal` (def) | 2448–2456 | Why a user-scope settings file may not be written here, or None. | |
| `do_unwire_copy` (def) | 2459–2540 | Remove the rows wf-catalog's refusal names for `kinds` in `scope`'s settings files. | |
| `_git` (def) | 2599–2614 | (returncode, stdout)`. | |
| `_pin_guard_possible` (def) | 2617–2641 | Could this repository carry the stranded guard? | |
| `_same_bytes` (def) | 2644–2652 | Content-identical? | |
| `_hooks_target` (def) | 2655–2676 | Where this repository's hooks live once core.hooksPath is gone: the recorded non-null `prior`, else the hooks directory of the repository's COMMON git dir. | |
| `_git_heal_plan` (def) | 2679–2772 | What the heal will do, in the order it does it: `(actions, kept)`. | |
| `_git_heal_plan.rel` (def) | 2691–2692 | (no docstring) | |
| `_copy_no_follow` (def) | 2775–2809 | Copy `src` to `dst`, preserving its mode, and REFUSE to write through a link. | |
| `_drop_hooks_path_record` (def) | 2812–2835 | Drop `git_config["core.hooksPath"]` from the sidecar whatever shape it is in, and drop `git_config` when that empties it. | |
| `_usable_prior` (def) | 2838–2880 | (effective, why_refused)` — the prior hooks path to APPLY, and why it was not. | |
| `_new_git_result` (def) | 2883–2885 | (no docstring) | |
| `heal_git_hooks` (def) | 2888–2971 | Unwire the retired wf-pin-check git hook from this project, carrying across whatever lived only in its directory. | |
| `_git_apply` (def) | 2974–3014 | Perform `out["plan"]`, in order, under the caller's lock. | |
| `_restore_hooks_path` (def) | 3017–3039 | Set core.hooksPath back to `prior`, or unset it, and RE-READ it. | |
| `_tracked` (def) | 3042–3060 | Which of `paths` git tracks, or **None when git could not be asked**. | |
| `_git_print` (def) | 3063–3104 | The planned or performed actions, then ONE line for the user naming every file. | |
| `_git_print.rel` (def) | 3065–3066 | (no docstring) | |
| `failure_state` (def) | 3107–3119 | A key for one settings file's CURRENT state — path, bytes and mode — so a failure that nothing has changed is announced once, not at every session start (second review, #4). | |
| `announce_once` (def) | 3125–3151 | True when at least one failure is in a state not announced before, and remember it. | |
| `clear_notice` (def) | 3154–3165 | Remove the notice once nothing is failing, so it is never residue (review 3, L6). | |
| `do_heal` (def) | 3168–3209 | --heal`: the CLI face of BOTH halves, printing every count including the zeroes. | |
| `do_unwire_defaults` (def) | 3212–3348 | Reverse exactly what `--wire-defaults` wrote, and nothing else. | |
| `do_wire_hook` (def) | 3351–3569 | (no docstring) | |
| `splice_defaults` (def) | 3574–3582 | Keep the "$defaults" splice and add entries that are not already present. | |
| `do_automode` (def) | 3585–3634 | (no docstring) | |
| `main` (def) | 3658–3737 | (no docstring) | |

#### `workforce/bin/wf-skill-match` (416 lines)

Purpose: wf-skill-match — which installed skills a role should be told to invoke.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `tokens` (def) | 103–106 | Lowercase alphanumeric tokens, minus the stoplist, in document order. | |
| `overlap` (def) | 109–119 | The distinct query tokens with an exact or stem match in `field`. | |
| `parse_skill` (def) | 122–160 | (name, description) from a SKILL.md body, or None when neither is there. | |
| `note` (def) | 163–164 | (no docstring) | |
| `scan_container` (def) | 167–187 | Every `<base>/<name>/SKILL.md`. | |
| `scan_plugins` (def) | 190–225 | Plugin skills, by DISCOVERY. | |
| `collect` (def) | 228–242 | Every candidate SKILL.md, with the scope it came from, plus what was scanned. | |
| `rank` (def) | 245–287 | Score every readable skill; return the matches, best first. | |
| `keyword_list` (def) | 290–298 | Accept `a,b,c`, `a b c`, or a JSON list. | |
| `main` (def) | 301–412 | (no docstring) | |

#### `workforce/bin/wf-stamp` (2997 lines)

Purpose: wf-stamp — the producer for `contract-stamp`, which had six readers and none. wf-stamp --root <dir> report every handbook's stamp state, write nothing wf-stamp --root <dir> --execute write the stamp where there is not one yet wf-stamp …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `normalize` (def) | 182–184 | Trailing whitespace and final newline. | |
| `section` (def) | 187–197 | Text under a HEADING — line-anchored, never a bare substring search. | |
| `declared_scripts` (def) | 200–249 | [(project-relative path, sha256 of its bytes or None if absent)] for every script a declared `Check:` or `Negative:` in `## Verification` runs, sorted and deduplicated. | |
| `contract_digest` (def) | 252–275 | sha256 over the normalized `## Procedure` + `## Verification` sections, plus the bytes of every script a declared check in `## Verification` runs (`declared_scripts`). | |
| `classify` (def) | 278–323 | (state, recomputed, recorded) for one handbook body. | |
| `write_stamp` (def) | 326–344 | Return body with the stamp line set to `digest`, or None if it cannot be placed. | |
| `_load_sibling` (def) | 374–393 | Import a sibling shipped script by path, without leaving bytecode in `bin/`. | |
| `scan_blocks` (def) | 396–425 | ({relpath: [sha256, …] in document order}, {every in-scope relpath that was read}). | |
| `read_sidecar` (def) | 428–442 | {relpath: {sha256}} from an existing sidecar. | |
| `parse_sidecar` (def) | 445–458 | read_sidecar`'s rows from the sidecar's text, wherever the text came from. | |
| `compare_file` (def) | 461–484 | (covered, unprotected, drift, gone) for one file, by content. | |
| `evaluate_sidecar` (def) | 487–509 | Every finding over the tree, from `scan_blocks` and `read_sidecar` output. {"covered", "unprotected", "drift": [(rel, index, digest)], "missing", "orphan": [(rel, digest)], "gone": {rel: [digest]}}. | |
| `directive_scope` (def) | 512–544 | (paths, authority) for a scoped `--restamp`, or (None, the reason it is refused). | |
| `sidecar_body` (def) | 547–551 | The canonical sidecar text for {relpath: {sha256}}: the header, then one row per distinct text, sorted by path and digest so a block that moves changes no line. | |
| `stamp_directives` (def) | 554–790 | Report or write `.directives.sha`. | |
| `stamp_directives.reaches` (def) | 599–608 | (True, "") when this restamp may rewrite `rel`'s rows, or re-pin `handbook`'s pin `pinned` on file `rel`; else (False, why). | |
| `stamp_directives.show` (def) | 634–648 | (no docstring) | |
| `migrate_sidecar` (def) | 793–867 | Rewrite a position-keyed `.directives.sha` by content. | |
| `shipped_stamps` (def) | 877–901 | {installed project-relative path: {sha256}} from the installed release's `.immutable.sha`, or None when it cannot be read as the release's word. | |
| `refresh_shipped` (def) | 904–1006 | Bring the rows of the project's INSTALLED copy of workforce to the release it now holds. {"refreshed": [rel], "line": what to tell the user ("" when there was nothing to do), "rc"}. | |
| `symlink_census` (def) | 1009–1040 | {basename: resolved target} for every symlinked handbook in `.claude/agents`. | |
| `report_symlink_drift` (def) | 1043–1059 | Print INV-SYMLINK and return the rows that regressed. | |
| `record_floor` (def) | 1062–1158 | Record a handbook's measured length floor in `wf-conform.LENGTH_FLOORS_REL`. | |
| `_sha_file` (def) | 1176–1180 | (no docstring) | |
| `directive_pins` (def) | 1183–1189 | [(directives path, pinned sha)] from `## Directives`, in order. | |
| `repin_body` (def) | 1192–1212 | Body with every pin of `rel` at `old` moved to `new`: the `## Directives` lines that name `rel`, and the ORG-RECORD `directives-sha:` line that carries `old`. | |
| `repin` (def) | 1215–1252 | Re-pin every governed handbook whose `## Directives` pins `rel` at `old` to `new`. | |
| `_source_blocks` (def) | 1255–1273 | [(rel, first line, last line, block text with markers, normalized body)] for every sacred block in every `.md` under one skill directory, in path order. | |
| `_lift_interface` (def) | 1280–1302 | (clean block, the `## Interface` section) when `block` is a mirror block with ONE `## Interface` section inserted into it, byte for byte; None otherwise. | |
| `_lift_write` (def) | 1305–1321 | Move `sec` out of `block` in `rel`, to just above the block's opener. | |
| `_lift_write.digest` (def) | 1319–1320 | (no docstring) | |
| `mirror_pass` (def) | 1324–1457 | Compare every extracted mirror with the live skill it came from; under `execute`, append a source block the mirror lacks. | |
| `pins_pass` (def) | 1460–1532 | Compare every governed handbook's `## Directives` pins with the files on disk. | |
| `staged_paths` (def) | 1539–1548 | Every place a staged draft of `name` may be, canonical first. | |
| `_rel` (def) | 1551–1552 | (no docstring) | |
| `select_targets` (def) | 1555–1583 | ([(name, path, kind)], [unresolved names]). | |
| `ledger_read` (def) | 1596–1618 | ([record], unreadable line count). | |
| `ledger_append` (def) | 1621–1651 | Append `records`, then read the file back. | |
| `git_head_stamp` (def) | 1654–1668 | The real digest git HEAD's copy of `path` carries, or None. | |
| `prior_stamp_evidence` (def) | 1671–1688 | Why an UNSTAMPED registered handbook is known to have been stamped before, or None. | |
| `degraded_mark_rx` (def) | 1700–1701 | (no docstring) | |
| `is_degraded` (def) | 1704–1722 | True when the handbook or its EMP file's Release Record carries the DEGRADED mark for `run`. | |
| `release_state` (def) | 1725–1735 | The `amended` record that has no `released` after it, or None. | |
| `run_probe_records` (def) | 1755–1785 | ({name: [verdict evidence]}, {name: [probe OUTPUT.md]}, [problem], {name: [open edge]}) for one audit run. | |
| `held_class` (def) | 1798–1809 | The `held:*` class the run's verdicts for one handbook put it in. | |
| `audit_gate` (def) | 1812–1851 | None when an audit's authority may stamp this handbook, else (class, reason). | |
| `verdict_section` (def) | 1862–1868 | The normalised section a FAIL or AMBIGUOUS verdict names, or None. | |
| `same_section` (def) | 1871–1873 | (no docstring) | |
| `split_record` (def) | 1886–1901 | The project-relative ORG record whose Trigger is `split-proposal`, whose Status is `proposed` or `ratified`, and whose Affects line names the handbook (`personnel-templates.md` § ORG), or None. | |
| `all_run_verdicts` (def) | 1928–1934 | wf-org-chart.collect_verdicts` over every run, once per invocation. | |
| `split_closed_at` (def) | 1937–1961 | (epoch seconds the handbook's latest closed split-proposal ORG record closed, or 0; [closed records that carry no readable `**Closed:** <UTC>` line]). | |
| `amd_verdicts` (def) | 1964–2004 | [(AMD authority, verdict evidence or None)] for the handbook's amendments since its latest closed split record, oldest first. | |
| `rule5_reason` (def) | 2007–2024 | The reason rule 5 applies, when the handbook's last two amendments both FAILed on one section and no live ORG record proposes its split, or None. | |
| `audit_hold` (def) | 2027–2046 | None, or (class, reason, unreleased record) for a handbook an audit's authority may not stamp. | |
| `resolve_authority` (def) | 2049–2083 | (kind, project-relative path, text) or (None, the reason it was refused, None). | |
| `audit_run_start` (def) | 2102–2105 | The epoch the audit run `rel` names began, or None when its id encodes no time. | |
| `run_backup` (def) | 2108–2136 | (an open zipfile.ZipFile, project-relative path) for the audit run's Step 0.2 archive, or (None, the reason there is none). | |
| `backup_bytes` (def) | 2139–2156 | ("absent" \| "present" \| "unresolved", bytes or None) for project-relative `rel` in the archive. | |
| `block_digests` (def) | 2159–2162 | The sacred blocks' digests in document order, as `scan_blocks` takes them. | |
| `contract_was_clean` (def) | 2165–2178 | (True, "") when the backed-up handbook agreed with its recorded stamp, or the run created it, so this run moved it; (False, why) when it was already drifted before. | |
| `moved_since_backup` (def) | 2181–2187 | True when this run moved `rel`: the archive lacks it, holds a link it cannot resolve, or holds other bytes. | |
| `sidecar_was_clean` (def) | 2190–2203 | (True, "") when the backed-up `rel` still held every block the backed-up sidecar recorded for it, or the sidecar recorded none; else (False, why). | |
| `pin_was_current` (def) | 2206–2212 | (True, "") when the backed-up directive file `rel` hashed to `pinned`, or the run created it; else (False, why). | |
| `authority_covers` (def) | 2215–2216 | (no docstring) | |
| `authority_covers_path` (def) | 2219–2222 | An audit run covers every file; an AMD record covers the files it names by path. | |
| `stamp_contracts` (def) | 2226–2568 | (no docstring) | |
| `org_record_span` (def) | 2582–2587 | (no docstring) | |
| `read_versions` (def) | 2590–2597 | (workforce-version or None, handbook-version int or None), ORG-RECORD only. | |
| `set_versions` (def) | 2600–2629 | Body with `workforce-version:` set and/or `handbook-version:` bumped, inside the ORG-RECORD block only; None when the block has no END marker. | |
| `_write_handbook` (def) | 2632–2635 | Write through a symlink, never over it: `open(path, "w")` follows the link, which is the sanctioned form `symlink_census` above records the reasoning for. | |
| `stamp_versions` (def) | 2638–2721 | (no docstring) | |
| `record_amendment` (def) | 2725–2783 | --amended <AMD> --agent <name>`: bump `handbook-version:` and record the amendment, so the handbook reads UNRELEASED until `--released` records its re-probe. | |
| `release_run_dir` (def) | 2799–2806 | <root>/.claude/workforce/work/<run-id>` holding the report `real`, or None when it is not inside one. | |
| `release_owner` (def) | 2809–2849 | None when the cited report may release `name`, else the reason it may not. | |
| `record_release` (def) | 2852–2905 | --released <probe report> --agent <name>`: the re-probe PASS that ends UNRELEASED. | |
| `main` (def) | 2908–2993 | (no docstring) | |

#### `workforce/bin/wf-task-tag` (5164 lines)

Purpose: wf-task-tag — classify the ask BEFORE the work, and name the sense that closes it.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| § TASK KINDS. Each row is (name, pattern, sense, why that sense and not another). | 51–969 | These are the kinds whose WRONG ANSWER this project has actually produced and paid for. | |
| `peer_request` (def) | 158–178 | (body, sender) for a peer session's request, or None for any other text. | |
| `peer_marker` (def) | 194–200 | (session prefix, issue id)` a peer's message names in its header or at the start of its `body`, or None. | |
| `names_session` (def) | 203–207 | Whether a marker's session `prefix` names session `key`: its start, at least eight characters of it, or all of a shorter one. | |
| `flat_sender` (def) | 210–212 | One sender field, flattened to one line and capped: it is another session's words. | |
| `peer_sender` (def) | 215–219 | Who a peer's request is shown as coming from: its `from-name`, else its `from` address, each through `flat_sender` again so a `peer` from anywhere reads the same. | |
| `delivery_id` (def) | 235–245 | (the UTC second, the agent-say process number, the id)` for one agent-say message id, `<YYYYmmddHHMMSS>-<pid>`, or None. | |
| `pointer_id` (def) | 248–251 | delivery_id` of the id a peer's pointer names, or None for any other text. | |
| `ask_text` (def) | 254–261 | The words an item, a row or the index shows for a message: the message flattened to one line, or for a peer's pointer a short label naming its sender and id, never the pointer. | |
| `stall_line` (def) | 711–729 | (no docstring) | |
| `count_asks` (def) | 781–812 | How many DISTINCT requests this prompt makes, when it says so. | |
| `classify` (def) | 815–836 | Every kind the ask matches, in the order the list declares them. | |
| `session_component` (def) | 842–851 | The session id as ONE filename component, for every per-session path the hooks build. | |
| `agent_component` (def) | 854–863 | The subagent's id as ONE filename component, or "" when there is no subagent. | |
| `state_component` (def) | 866–885 | The filename component EVERY per-turn hook file is keyed by: the session, and the agent too when one is stopping. | |
| `tag_path` (def) | 888–903 | Where the tag waits for `Stop`. | |
| `open_agent_tag` (def) | 906–928 | Open the starting agent's OWN tag, under its own name, and record nothing else. | |
| `checklist_title` (def) | 934–936 | The short title the session gave this message's issue, made safe for one line. | |
| `checklist_titles` (def) | 939–957 | The `"titles"` map the session wrote for EARLIER open issues, as `{id: title}`. | |
| `checklist_items` (def) | 960–967 | The items on a checklist: JSON objects with a non-empty string `ask`. | |
| § THE ISSUE LEDGER (K2c, K2d — user direction 2026-10-12). | 970–4433 | WHY IT EXISTS, in the user's words: *"the reason why we need to track multiple widening events is because you may actually be dealing with multiple issues at the same time, and you might have different sets of agents working on those … | |
| `project_root` (def) | 1105–1118 | The project this hook fired for, as the HARNESS names it, or None. | |
| `_open_nofollow` (def) | 1121–1131 | os.open` with `O_NOFOLLOW` added, so a planted symlink at `path` is refused. | |
| `read_json_nofollow` (def) | 1134–1175 | Parse a JSON object at `path`, never through a link. | |
| `write_json_atomic` (def) | 1178–1213 | Replace `path` atomically, and never through a link. | |
| `issues_dir` (def) | 1216–1274 | <project>/.claude/workforce/issues`, or None when the harness named no project. | |
| `ledger_path` (def) | 1277–1287 | This SESSION's ledger file inside the project's issues directory, or None. | |
| `load_ledger` (def) | 1290–1296 | This session's ledger, or an empty one. | |
| `save_ledger` (def) | 1299–1308 | Write this session's ledger and refresh the project's index. | |
| `refresh_index` (def) | 1311–1359 | Rewrite THIS PROJECT's `index.json` row for this session. | |
| `_proc_start` (def) | 1372–1382 | Field 22 of `/proc/<pid>/stat` (start time, in clock ticks since boot), or None when the process does not exist or the file cannot be read. | |
| `live_sessions` (def) | 1385–1417 | The ids of the sessions the harness's registry shows running, or None when it cannot say (`SESSIONS_DIR` above). | |
| `prune_dead_rows` (def) | 1420–1479 | Drop from OTHER sessions' index rows every issue their own file shows `stale`. | |
| `close_dead` (def) | 1482–1491 | Close, in a DEAD session's own ledger at `path`, every open issue `judge_issue` calls `closed` once its agents are over (`agents_over`), and write the file. | |
| `issue_items` (def) | 1494–1501 | The items on an issue: objects with a non-empty string `ask`. | |
| `session_items` (def) | 1504–1508 | The items THE SESSION wrote: `issue_items` without the hook's fallback. | |
| `item_done` (def) | 1511–1520 | Whether an item is FINISHED OR WITHDRAWN. | |
| `status_word` (def) | 1523–1527 | An item's status as one comparable word: stripped, lower-cased, no trailing full stop, or "" when it has none. | |
| `issue_agents` (def) | 1530–1537 | The agent entries on an issue: objects carrying a non-empty string `agent_id`. | |
| `utc_now` (def) | 1540–1542 | The ISO UTC second, the spelling transcript rows' `timestamp` compares against. | |
| `close_issue` (def) | 1545–1564 | Close `iss` and stamp WHEN, the first time it closes; a re-close keeps a fresh stamp. | |
| `item_key` (def) | 1567–1571 | The key an item's done time is filed under: a digest of its words, never the words, so the ledger holds each ask once (`stamp_item`). | |
| `stamp_item` (def) | 1574–1590 | Record WHEN an item was done, on its issue's `done_at` map keyed by `item_key`; an open item loses its entry. | |
| `mark_item` (def) | 1593–1596 | Set an item's status and record its done time (`stamp_item`). | |
| `reopen_issue` (def) | 1599–1606 | Reopen `iss`: its close time no longer says anything. | |
| `open_issues` (def) | 1609–1612 | Every issue not yet closed, oldest first. | |
| `current_issue` (def) | 1615–1644 | The issue a newly spawned agent belongs to when its order names none (`spawn_order`): the NEWEST open one that STILL HAS WORK OPEN, meaning an item not `item_done` (`issue_items`, so the hook's fallback for the message counts). | |
| `add_issue` (def) | 1647–1686 | Append an issue for THIS user message and return it, or None when the message opens no work. | |
| `related_issue` (def) | 1689–1720 | (session, issue id)` of an OPEN issue in another session of this project whose ask is the same as `ask`, or None. | |
| `fallback_item` (def) | 1723–1732 | The user's message as the hook's own item on its issue, or None for an empty one. | |
| `_iso_seconds` (def) | 1764–1769 | The epoch second of a `utc_now` stamp, or None. | |
| `issue_repeats` (def) | 1772–1775 | The `repeats` an issue records, objects only, oldest first. | |
| `repeat_of` (def) | 1778–1808 | The issue this peer delivery repeats (`REPEAT_WINDOW`), or None. | |
| `continued_issue` (def) | 1811–1830 | The issue of THIS session a peer's marker (`peer_marker`, kept as `peer_re`) names, or None. | |
| `foreign_marker` (def) | 1844–1855 | A peer's marker as `<session>/<issue>` when it names a session outside this project: not this one and not one ledger of this project's (`other_session_issue`). | |
| `reply_marker` (def) | 1858–1864 | The marker issue `iss` recorded for sender `who` (`record_reply_marker`), or None. | |
| `record_reply_marker` (def) | 1867–1881 | Record a peer's foreign marker on `iss` as its reply marker for that sender, newest last, at most `REPLY_MARKERS_MAX` senders. | |
| `continue_issue` (def) | 1884–1895 | Put a peer's reply on the issue it continues: the issue is reopened, the reply is its open item in the hook's fallback form, and the delivery is recorded under `replies`. | |
| `add_reply` (def) | 1898–1903 | Record one peer reply on `iss` under `replies`, newest last, at most `REPEATS_MAX`. | |
| `other_session_issue` (def) | 1906–1920 | (session, issue id)` for a peer's marker naming ANOTHER session of this project, or None. | |
| `note_reply_elsewhere` (def) | 1923–1940 | Record on another session's issue `ref` that its peer's reply landed here, on `iid`, under `replies`. | |
| `note_repeat` (def) | 1943–1947 | Record this delivery on the issue it repeats, newest last, at most `REPEATS_MAX`. | |
| `stale_empty` (def) | 1950–1954 | Whether an issue is open with no item and no agent: the shape no issue opened by `add_issue` can have, since it is seeded, and the shape older releases left behind. | |
| `stale_notice` (def) | 1957–1983 | Whether an issue is open, was opened by injected text, and holds nothing but that text: no agent, and every item either the hook's fallback or an ask `INJECTED` itself matches. | |
| `stale` (def) | 1986–1988 | Whether an open issue holds nothing to finish: `stale_empty` or `stale_notice`. | |
| `over_when_dead` (def) | 1991–2006 | Whether an open issue of a session that is NOT RUNNING holds nothing left to finish: what `judge_issue` makes of it with every `running` agent counted as over, read off a copy so the other session's record is never changed. | |
| `heal_empty` (def) | 2009–2039 | Close every open issue that is `stale`, its open items `superseded`. | |
| `absorb_items` (def) | 2042–2108 | Copy a finished checklist's items onto their issue, replacing what is there. | |
| `carry_forward` (def) | 2111–2150 | The still-open items of this session's EARLIER open issues, newest issue first, as the rows this turn's checklist carries. | |
| `untitled_issues` (def) | 2153–2171 | The ids of this session's open issues that have no title yet, oldest first. | |
| `absorb_titles` (def) | 2174–2189 | Set each title from `checklist_titles` on the OPEN, UNTITLED issue it names. | |
| `carried_items` (def) | 2192–2214 | The carried rows on a checklist: objects naming an `issue`, an `ask` and a `status`. | |
| `elsewhere_items` (def) | 2217–2227 | The carried rows of EARLIER SESSIONS on a checklist: `carried_items`' rule for a row that also names its `"session"`, validated as the one filename component it will be joined into (`absorb_elsewhere` writes that session's file). | |
| `absorb_carried` (def) | 2230–2267 | Write each carried row's STATUS back onto the issue it names. | |
| `working_label` (def) | 2270–2301 | working (<agent type>, ...)` for an issue an agent is RUNNING on, or "". | |
| `see_ref` (def) | 2304–2312 | (session, issue id)` of the other session's issue `iss` asks the same thing as (`related_issue`, `peer_marker`), or None. | |
| `see_label` (def) | 2315–2319 | see <session, first 8> <id>` for an issue linked to another session's (`see_ref`), or "". | |
| `shown_status` (def) | 2322–2328 | The status a work-list row prints: the item's own words, with `label` (`working_label`) in place of a bare `open`, or beside any other unfinished word. | |
| `earlier_sessions` (def) | 2331–2372 | This project's OTHER sessions' open issues, `[(session, issue, dead)]`, an issue an agent is working first and newest first after that. | |
| `aged_out` (def) | 2375–2379 | Whether an issue opened more than `AGE_OUT_DAYS` ago, or with no `opened_at` stamp. | |
| `_elsewhere_open` (def) | 2382–2401 | Every unfinished item of `earlier_sessions`, in its order, as `(session, issue, dead, ask, status)`. | |
| `carry_elsewhere` (def) | 2404–2419 | The open items of earlier sessions as carried rows, each naming its `"session"`, at most `ELSEWHERE_MAX`, how many more are open, and how many were left out as `aged_out`: `(rows, more, aged)`. | |
| `agents_over` (def) | 2422–2442 | A copy of `iss` with every `running` agent read as `returned`: what a session that is no longer running holds, since a subagent cannot outlive the session that spawned it. | |
| `agents_over.over` (def) | 2436–2440 | (no docstring) | |
| `absorb_elsewhere` (def) | 2445–2491 | Write each EARLIER SESSION's carried row's status back onto that session's own ledger, close the issues it finished, and take them off `index.json`. | |
| `edit_index_row` (def) | 2494–2517 | absorb_elsewhere`'s edit of session `key`'s row in `index.json`: every id in `closed` leaves it, every id in `touched` still open has its `items_open` recounted from `led`, and a row left empty takes the session off the index. | |
| `late_marks` (def) | 2528–2596 | Copy every FORWARD move the session wrote into this session's per-message lists onto the ledger: an item open there and finished in a list. | |
| `track_message` (def) | 2599–2659 | At the Stop ending a USER message's turn: retire earlier fallbacks, and record this message as one fallback item when the session itemized nothing. | |
| `_note_key` (def) | 2662–2664 | One intention's identity for merging: case, spacing and trailing punctuation aside. | |
| `note_intentions` (def) | 2667–2718 | Record what a reply SAID it would do next on the issue being worked, under `noted`. | |
| `plain_text` (def) | 2730–2736 | Session- or agent-written text made safe for one status line: one line, no control characters, cut to `limit`. | |
| `agent_meta` (def) | 2739–2760 | The harness's own record of an agent, as a dict, or None. | |
| `agent_task` (def) | 2763–2765 | The task description the session gave an agent when it started it, or "". | |
| `issue_named` (def) | 2768–2777 | The open issue a piece of text names by id (`i11`, `[i11]`), or None. | |
| `agents_stopped` (def) | 2780–2808 | Mark `stopped` every running agent the main transcript says was stopped. | |
| `agents_finished` (def) | 2816–2841 | Mark `returned` every `running` entry that is not a live round. | |
| `newest_entry` (def) | 2844–2854 | (issue, entry)` for the NEWEST entry carrying `aid`, or `(None, None)`. | |
| `link_agent` (def) | 2857–2885 | Link the starting agent to the issue being worked, as `running`. | |
| `relink_agent` (def) | 2888–2919 | Read a running agent's order again at its own tool call, and put its entry on the issue the order names, holding the items it names (`spawn_order`, `held_items`). | |
| `spawn_order` (def) | 2938–2963 | (issue id, [item numbers])` an agent's order names on its `SPAWN_ISSUE` line, or `(None, [])`. | |
| `call_prompt` (def) | 2966–2981 | The `prompt` of the tool call `tool_use_id` in transcript `lines`, or None. | |
| `held_items` (def) | 2984–2992 | The `item_key`s of the items numbered `numbers` (from 1, in the list's order) on `iss`. | |
| `agent_returned` (def) | 2995–3052 | Record the stopping agent's judgment ON ITS OWN ISSUE, and settle its state. | |
| `agent_resumed` (def) | 3055–3083 | Put a RESUMED agent back to `running` on its own issue. | |
| `held_by` (def) | 3107–3142 | The ids of `agent_type` agents this session cut and has NOT resumed yet. | |
| `name_agents` (def) | 3158–3175 | The ids safe to say out loud, as one string — or a phrase naming none of them. | |
| `name_labelled` (def) | 3178–3193 | name_agents` for the STATUS lines, which say `id (type)` or `id (state)`. | |
| `resume_action` (def) | 3196–3210 | The one action a cut agent's issue takes, naming the ids it can name. | |
| `unmet_asks` (def) | 3213–3215 | ONE issue's UNMET set — the asks the session itself has not marked done. | |
| `unmet_digest` (def) | 3218–3237 | A fingerprint of ONE issue's UNMET set — what is still open, in the session's words. | |
| `agent_handoff` (def) | 3240–3295 | Mark the agent that hit its TURN CAP `handoff` ON ITS OWN ISSUE. | |
| `judge_issue` (def) | 3298–3375 | One issue's verdict at the main `Stop`, as one of: ("hold"\|"handoff"\|"escalate"\|"kickback"\|"closed"\|"open", why). | |
| `close_finished` (def) | 3378–3384 | Close an issue `judge_issue` calls closed, and retire its `handoff` marks (`judge_ledger` says why). | |
| `judge_ledger` (def) | 3387–3412 | Judge EVERY open issue, close the finished ones, and return the verdict rows. | |
| `opens_issue` (def) | 3489–3497 | Whether this message opens an issue AND a checklist. | |
| `checklist_path` (def) | 3580–3598 | Where a message's asks checklist lives. | |
| `checklist_display` (def) | 3627–3668 | SHOW_LIST` and the list, for a PostToolUse to hand the session when this call wrote this session's asks checklist with items that differ from the last ones shown, or "". | |
| `sync_list` (def) | 3671–3697 | Land the list's items and titles on the ledger NOW, when they differ from it, and return the ledger. | |
| `_show_checklist` (def) | 3700–3761 | checklist_display` for one named file in directory `d`, or "": `SHOW_LIST` and the list, led by `PARTITION_LINE` when the list is the one that first reaches the count. | |
| `restore_carried` (def) | 3769–3808 | Put back every carried row the session's write dropped from the list at `path`. | |
| `issue_number` (def) | 3811–3813 | The number in an issue id (`i31` is 31), or -1 for an id `add_issue` never makes. | |
| `open_elsewhere` (def) | 3823–3872 | The session's open items outside the list `rec` names, grouped by issue in issue order: `[(id, title, [(status, ask)])]`, at most `DISPLAY_MAX` items in all. | |
| `earlier_sessions_lines` (def) | 3880–3914 | The `ALSO_EARLIER` block under a work list, or [] when no earlier session holds open work: each issue as `<session, first 8> <id> <title>` with its open items under it, an issue an agent is working first (`earlier_sessions`), at most … | |
| `previous_checklist` (def) | 3917–3924 | The checklist record the last tag carried, or None. | |
| `earlier_records` (def) | 3931–3959 | The records the tag being replaced held, newest first, for the new tag's `earlier`. | |
| `start_checklist` (def) | 3962–4153 | Replace last turn's checklist with an empty one for this ask. | |
| `dispatch_line` (def) | 4222–4239 | DISPATCH_LINE` (and `DISPATCH_LEADS` when the chart names a Lead), `DISPATCH_NO_ORG` when the project has no org, or "" when the hook was given no project at all. | |
| `checklist_head` (def) | 4242–4245 | CHECKLIST_HEAD` for the file at `p`, its key set naming `"titles"` exactly when `earlier_lines` will say the titles line. | |
| `earlier_lines` (def) | 4248–4263 | The sentences about this session's EARLIER issues, each said only when it has something to name, and each with its leading space. | |
| `inline_line` (def) | 4266–4273 | INLINE_LINE` for a ledger mark `wf-widen` wrote, or "" for anything else: the ledger is a file in the project, so its shape is checked before a word of it is said. | |
| `agent_say_line` (def) | 4309–4335 | The marker sentences for a turn on issue `iss`: the reply to this turn's peer first, when a peer sent it, then the rule and this session's own marker (`AGENT_SAY_LINE`). | |
| `live_list` (def) | 4350–4356 | The record of issue `iid`'s list when a turn no `Stop` has ended is still writing it and its file is on disk, or None: a repeat and a continuation hand that list back rather than write over it. | |
| `continue_checklist` (def) | 4359–4387 | The file and the line for a turn a peer's reply opened on issue `cont`: that issue's list, its items already in it, keyed to it, so what the session adds lands on it and nothing it held is lost when the list is absorbed (`absorb_items` … | |
| `carry_only_checklist` (def) | 4390–4431 | The file and the line a message that opens no asks of its own still gets, when this session has earlier issues with open items or no title. | |
| § AN INJECTED TURN IS JUDGED ON THE USER'S WORDS FOR THE WORK IT SERVES. | 4434–4636 | A hand-back or a task notification is not the user's ask, and `classify` keeps refusing it (`INJECTED`). | |
| `_row_text` (def) | 4459–4469 | A user row's text, or None for a tool result or a row with none. | |
| `opener_of_call` (def) | 4472–4516 | The text that opened the turn which issued `tool_use_id`, or None. | |
| `served_ask` (def) | 4519–4551 | {"issue", "prompt", "via"}` for the user ask an injected `text` serves, or None. | |
| `_issue_id` (def) | 4554–4558 | The issue's id when it has this hook's shape (`i12`), else None: the ledger is a file in the project, and its id is said back to the session. | |
| `transcript_lines_of` (def) | 4561–4574 | The transcript's lines, or [] when it cannot be read. | |
| `ask_words` (def) | 4588–4619 | ASK_WORDS` for this call's open issue, or "" when no user ask can be named. | |
| `inherited_hits` (def) | 4622–4634 | (hits, docket_from) for an injected turn: the user's words for the work it serves, classified like any message, each hit marked `inherited`. | |
| § A TURN WITH NO DOCKET OF ITS OWN IS TRIED ON THE OPEN WORK IT CARRIES. | 4637–4691 | MEASURED 2026-11-09 in mutze-studio `30e77777` by `bin/replay-seating`: Stops 2007 and 2203 were opened by a peer's message that asked for nothing, and both replies restated the state of the session's running work ("the third run ... is … | |
| `carried_docket` (def) | 4666–4689 | {"hits", "issues"}` for the open issues this turn carries (`carry_forward`), or None when none of their words summon a sense. | |
| § THE DIRECTIVE CHECK, MOVED OFF THE AGENT AND ONTO THIS EVENT (K6). | 4692–5164 | Every handbook this distribution writes makes the EMPLOYEE hash its own bound directive files and STOP on a mismatch (`handbook-templates.md`, `## Directives`). | |
| `bare_name` (def) | 4726–4738 | True when `name` is safe to join into a path as ONE component. | |
| `_read_capped` (def) | 4775–4792 | The bytes at `path`, never through a symlink, or None. | |
| `_inside` (def) | 4795–4812 | True when `path` RESOLVES inside `root`. | |
| `handbook_path` (def) | 4815–4827 | <root>/.claude/agents/<agent_type>.md`, or None when that is not one safe name. | |
| `declared_directives` (def) | 4830–4843 | The `(path, declared-sha)` pairs the handbook's `## Directives` section declares. | |
| `directive_line` (def) | 4846–4888 | ONE line for the starting employee about its bound directives, or "" for silence. | |
| `main` (def) | 4891–4971 | (no docstring) | |
| `open_turn` (def) | 4979–5091 | Open this message's checklist and issue, write the turn's tag, and return the context the session is handed: `head`, the checklist line, and the senses the ask needs. | |
| `relayed_words` (def) | 5123–5141 | The user's words in a `ReadNotifications` result, each cited message's body with its indent removed, joined by a blank line; "" when it carries none. | |
| `relayed_turn` (def) | 5144–5160 | The context for a main-session `ReadNotifications` call whose result carries the user's own words (`relayed_words`), or "" when it carries none, which leaves today's turn as it is. | |

#### `workforce/bin/wf-turn-budget` (1373 lines)

Purpose: wf-turn-budget — tell a capped employee it is near its turn limit, once, in time to write.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `warn_at` (def) | 92–93 | (no docstring) | |
| `final_at` (def) | 96–97 | (no docstring) | |
| `counted` (def) | 127–136 | One stored counter off `count.json`, validated WHERE IT IS READ. | |
| `turn_round` (def) | 139–159 | (turn within this allowance, which allowance, the count the allowance started at)`. | |
| `keyed` (def) | 162–171 | The claim name for one round of `marker`. | |
| `final_pending` (def) | 174–196 | True when THIS round's warning or final notice has already gone out. | |
| `code_only` (def) | 361–392 | command` with its quoted strings and heredoc bodies removed. | |
| `launched_background` (def) | 395–407 | True when this `Bash` call started a job in the background. | |
| `bare` (def) | 436–439 | True when `name` is safe to join into a path as one component. | |
| `config_root` (def) | 442–445 | The personal config root, which is where a user-scope agent registration lands. | |
| `read_cap` (def) | 448–484 | The `maxTurns` in this agent's handbook, or None. | |
| `agent_transcript` (def) | 487–498 | Where this subagent's own transcript sits, derived from the parent's path. | |
| `count_turns` (def) | 528–676 | What the tail of this agent's transcript says, as a dict: turns turns in the rows just read, or None when nothing could be read off the offset to resume from seen how many times each of `needles` appeared writes `WRITE_TOOLS` calls in … | |
| `fold_tail` (def) | 679–716 | Apply one `count_turns` read to the stored counters, in place. | |
| `_safe_dir` (def) | 749–766 | Create or accept `path` as a private directory of ours. | |
| `state_dir` (def) | 769–784 | The verified counter directory for this agent, or "" when none can be had. | |
| `_open_nofollow` (def) | 787–793 | os.open` with `O_NOFOLLOW` added, so a planted symlink at `path` is refused. | |
| `read_state` (def) | 807–829 | The stored counters, as a dict of `STATE_KEYS` — zeros for anything unreadable. | |
| `write_state` (def) | 832–858 | Replace the counter atomically, and never through a link. | |
| `claim` (def) | 861–878 | True for the ONE caller that creates `marker`. | |
| `emit` (def) | 881–883 | (no docstring) | |
| `_task_tag` (def) | 907–926 | wf-task-tag` as a module, loaded from beside this file. | |
| `_ledger_write` (def) | 929–949 | Run one of `wf-task-tag`'s ledger writers and save when it recorded something. | |
| `_ledger_read` (def) | 952–964 | Run one of `wf-task-tag`'s ledger READERS. | |
| `mark_handoff` (def) | 967–974 | Mark this agent `handoff` on its issue, with the work it produced this round. | |
| `last_claim` (def) | 990–1013 | The newest round-keyed `marker` claimed under `path`, or "" when none was. | |
| `relink_once` (def) | 1028–1044 | Run `wf-task-tag`'s `relink_agent` for this agent once, claimed in its state directory `path`, saving when it moved anything. | |
| `mark_running` (def) | 1047–1049 | Put this agent back to `running` on its issue after a resume. | |
| `guard_spawn` (def) | 1093–1136 | Refuse an `Agent` spawn of a role this session has a cut agent of. | |
| `checklist_shown` (def) | 1149–1163 | Hand the session the checklist display for this main-thread call when there is one, as `PostToolUse` `additionalContext` (`checklist_display` says why not `systemMessage`). | |
| `relayed_asks` (def) | 1172–1182 | Hand the session the asks checklist for the user's relayed words, as `PostToolUse` `additionalContext`. | |
| `ask_words` (def) | 1191–1197 | Hand the call the open issue's user words as `additionalContext`. | |
| `main` (def) | 1200–1364 | (no docstring) | |
| `main.once` (def) | 1291–1304 | True for the one call that gets to say this, ONCE PER ROUND. | |

#### `workforce/bin/wf-turn-ledger` (577 lines)

Purpose: wf-turn-ledger — report what this turn actually looked at, before the reply lands.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `mask_code` (def) | 258–260 | (no docstring) | |
| `emit` (def) | 263–265 | systemMessage — the channel the USER sees. | |
| `read_targets` (def) | 268–295 | What a tool call actually LOOKED AT, for the distinct count. | |
| `current_turn` (def) | 298–317 | Index of the row that opens THIS turn: the last genuine user message, else 0. | |
| `reply_transcript` (def) | 344–354 | The transcript holding THIS stop's reply: on SubagentStop, the subagent's own. | |
| `_read_lines` (def) | 357–365 | The transcript's lines, or None when there is no file to read. | |
| `last_assistant_blocks` (def) | 368–382 | The content blocks of the last assistant row at or after `start`, or []. | |
| `_texts` (def) | 385–386 | (no docstring) | |
| `confirmed_reply` (def) | 389–437 | The stop's final reply and how it was established: (reply, how). confirmed the field is the transcript's last assistant row unmatched it is not, even after the wait; reply is None and nothing may judge it unverified no transcript file to … | |
| `turn_counts` (def) | 440–515 | Walk THIS turn and return (reads, distinct, setreads, outside, direct, wrote, reply), or None. | |
| `main` (def) | 518–573 | (no docstring) | |

#### `workforce/bin/wf-upstream` (1247 lines)

Purpose: wf-upstream — the inbox for the rows a project cannot fix, because workforce owns them. wf-upstream --root <tree> report which deferred rows belong upstream wf-upstream --root <tree> --execute write one file per row into the inbox …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `config_root` (def) | 64–68 | Personal config root. | |
| `inbox_dir` (def) | 71–72 | (no docstring) | |
| `safe_part` (def) | 92–100 | One path component, from untrusted text. | |
| `inbox_path` (def) | 103–123 | (path, None)` or `(None, why)` — the file this row owns, verified to be INSIDE the inbox. | |
| `declaration` (def) | 217–225 | (declared, names_workforce)` for a whole queue file. | |
| `flat` (def) | 228–230 | text` with every whitespace run collapsed to one space, for multi-word matching only. | |
| `split_row` (def) | 233–248 | Cells of a Markdown table row, or None. | |
| `_col` (def) | 251–258 | Index of the first header whose text contains one of `wanted`, or None. | |
| `plain` (def) | 261–264 | A cell with Markdown emphasis and backticks removed, for matching only. | |
| `read_rows` (def) | 267–281 | (rows, note)` — every queue row in `deferred.md`, in either shape. | |
| `parse_rows` (def) | 284–326 | (rows, note)` for the text of one queue file — `read_rows` without the read. | |
| `shipped_scripts_named` (def) | 329–343 | Scripts THIS distribution ships that `text` names, in the order it names them. | |
| `shipped_files_named` (def) | 346–369 | Reference files THIS distribution ships that `text` names, read off the shipped tree. | |
| `names_workforce` (def) | 372–387 | What in `text` names THIS distribution, described, or ''. | |
| `closed_reason` (def) | 390–403 | Why the project itself has already closed this row, or ''. | |
| `classify` (def) | 406–461 | (is_upstream, shape, why)` for one row. | |
| `citations` (def) | 464–472 | Evidence `path:line` citations in the row, de-duplicated, in the order they appear. | |
| `current_run` (def) | 480–511 | The run id this project is inside, or ''. | |
| `installed_version` (def) | 514–525 | (no docstring) | |
| `version_key` (def) | 528–532 | The numeric release `1.77.5` → `(1, 77, 5)`, or None. | |
| `is_newer` (def) | 535–542 | True only when both are releases and `measured` is strictly the later one. | |
| `remeasured` (def) | 552–569 | What in this re-filing says the row was MEASURED on a release after `claimed`, or ''. | |
| `header_fields` (def) | 572–582 | The `key=value` pairs of an inbox file's marker comment. | |
| `verbatim_block` (def) | 585–588 | The row as the inbox file holds it. | |
| `render` (def) | 591–640 | The inbox file for one row. | |
| `_sibling` (def) | 666–681 | A sibling shipped script, imported by path, leaving no bytecode in the shipped `bin/`. | |
| `maintainer_marker` (def) | 695–696 | (no docstring) | |
| `maintainer_mode` (def) | 699–705 | True when a maintainer session reads this machine's inbox: `root` is the workforce source checkout (`SKILL.md` § Dev Path Discipline's test, asked of `wf-due.is_distribution`, which already decides it for the Self-Exclusion Rule), or … | |
| `_clean` (def) | 708–709 | (no docstring) | |
| `issue_draft` (def) | 712–743 | (title, body)` for one row. | |
| `issue_command` (def) | 746–777 | (title, body, kind, text)`: the one `gh issue create` command when `gh` is on PATH, else the prefilled new-issue URL. | |
| `issue_command.url_for` (def) | 761–763 | (no docstring) | |
| `print_issues` (def) | 780–804 | The block an audit quotes in its closing report: one issue per row this run filed that is new or whose text changed, and one line per row already drafted on an earlier run. | |
| `record` (def) | 807–933 | Write (or refresh) one inbox file per upstream row. | |
| `open_rows` (def) | 936–954 | [(path, fields, text)]` for every inbox file, resolved and open alike. | |
| `do_list` (def) | 957–994 | (no docstring) | |
| `resolve_targets` (def) | 1005–1053 | (hits, refusal)` — the inbox rows `--resolve <want>` names, or why it named none. | |
| `do_resolve` (def) | 1056–1101 | (no docstring) | |
| `inbox_row` (def) | 1126–1143 | (root, row)` rebuilt from an inbox file's own text; `row` is None when it carries none. | |
| `recheck_one` (def) | 1146–1163 | (taken, shape, why, read_from)` — the harvest rule applied to one filed row. | |
| `do_recheck` (def) | 1166–1212 | (no docstring) | |
| `main` (def) | 1215–1243 | (no docstring) | |

#### `workforce/bin/wf-web-grant` (439 lines)

Purpose: wf-web-grant — give every page-fetching employee the primary fetch tool and its fallback. wf-web-grant [--root <dir>] report this host's path and each handbook's state wf-web-grant [--root <dir>] --execute and bring each handbook to the …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_uses_fetch` (def) | 105–111 | True when `line` names a fetch tool anywhere outside a search pattern. | |
| `config_root` (def) | 135–136 | (no docstring) | |
| `_load` (def) | 139–145 | (no docstring) | |
| `_claude_json_paths` (def) | 148–153 | The config root's `.claude.json`. | |
| `detect` (def) | 156–181 | -> (server, where, searched). | |
| `fallback_denied` (def) | 184–196 | Every settings file whose `permissions.deny` names the bare `WebFetch` tool. | |
| `_section` (def) | 199–205 | (start, end) of the text under `heading`, up to the next `## ` heading. | |
| `fetches` (def) | 208–219 | True when `## Procedure` or `## Verification` uses a page fetch on a line that is not a prohibition. | |
| `names_the_server` (def) | 222–224 | True when one grant entry names the server, under its name or a retired one. | |
| `current_names` (def) | 227–240 | tokens` with each entry under a retired name rewritten to the same entry under the current one, in its place, or dropped where that entry is already granted. | |
| `want_tokens` (def) | 243–253 | The same grant on every host. | |
| `_comma_list` (def) | 256–261 | The entries of a frontmatter list line, or None when it is not a comma list. | |
| `names_server` (def) | 264–274 | True when the frontmatter's `tools:` or `disallowedTools:` names the server, under its name or a retired one. | |
| `plan` (def) | 277–325 | -> (state, new_body, changes). state: ok \| change \| skip:<why> \| none. | |
| `_write` (def) | 328–336 | Replace `path` with `text`. | |
| `handbooks` (def) | 339–350 | The project's own handbooks. | |
| `run` (def) | 353–394 | -> (exit code, lines). | |
| `heal` (def) | 397–422 | wf-heal`'s entry: execute, and return the lines to show, or "" when nothing moved. | |
| `main` (def) | 425–435 | (no docstring) | |

#### `workforce/bin/wf-webfetch-guard` (90 lines)

Purpose: wf-webfetch-guard — PreToolUse hook on WebFetch: where e2e-proof-mcp is configured, a page is fetched through it, and `WebFetch` is refused.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_sibling` (def) | 47–56 | A sibling script imported by path, so its definitions are shared, not restated. | |
| `decide` (def) | 59–72 | -> the deny reason, or None to allow. | |
| `main` (def) | 75–86 | (no docstring) | |

#### `workforce/bin/wf-widen` (3959 lines)

Purpose: wf-widen — decide at Stop whether the channels an ask needed were opened.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_sibling` (def) | 83–104 | Share a sibling hook's definitions rather than restate them. | |
| `widen_flag` (def) | 115–139 | Path to the hand-off file the WIDENING AGENT reads. | |
| `peer_sent` (def) | 142–169 | What the stopping turn sent back by `SendMessage` to the peer session that asked, oldest first; [] when the ask was not a peer's or nothing went back. | |
| `conclusion_for` (def) | 172–178 | The jury's `conclusion`: the reply, then each `peer_sent` message under a label naming where it went. | |
| `said_earlier` (def) | 192–214 | The turn's text blocks before its final reply, oldest first; [] when there are none. | |
| `_ask_prompt` (def) | 223–229 | The user's words the jury tries the turn on: an injected turn's inherited ask (`docket_from`), else the tag's own prompt. | |
| `_relayed_note` (def) | 232–237 | The pointed-at message under a label, for a peer's pointer; "" otherwise. | |
| `raise_flag` (def) | 240–319 | (no docstring) | |
| `task_tag` (def) | 322–339 | The tag `wf-task-tag` set on this turn's ask, or None. | |
| `answered_record` (def) | 342–380 | The record in `tag` for the message the stopping turn answered: the tag itself, or one of its `earlier` records. | |
| `earlier_of` (def) | 393–396 | The tag's `earlier` records that are objects, newest first; [] for any other shape. | |
| `turn_user_rows` (def) | 405–438 | The stopping turn's user rows, newest first, as (normalised texts, typed). | |
| `transcript_lines` (def) | 444–456 | TL._read_lines`, read once per process while the file is unchanged. | |
| `_tool_result` (def) | 459–464 | Whether a transcript row is a tool result, which is a user row and not a message. | |
| `turn_rows` (def) | 467–493 | The stopping turn's rows as parsed objects, newest first, from the last assistant row back to the turn's bound. | |
| `tag_file` (def) | 496–502 | Path to the tag `wf-task-tag` writes for this stop: keyed by session AND agent, since a subagent carries its parent's `session_id` (fact 22b c). | |
| `own_tag` (def) | 505–529 | The tag belonging to the thing that is STOPPING, or None when it has none. | |
| `spawn_prompt` (def) | 532–564 | The stopping agent's own work order, verbatim, or "". | |
| `resolve_agent_ask` (def) | 567–600 | Write the stopping agent's own work order onto the tag opened for it, and return it. | |
| `instruments` (def) | 603–622 | What was available to widen with, read off the machine at the moment of the Stop. | |
| § THE SECOND TRIGGER: A TURN THAT SAYS IT IS CONTINUING, AND ENDS. | 659–3959 | This is NOT a sense failure and it is not filed as one. | |
| `report_back_only` (def) | 812–816 | True when the tail promises a report-back and nothing else. | |
| `just_finished` (def) | 819–829 | True when a background task's completion notification OPENED this turn. | |
| `declared_hold` (def) | 832–859 | Why this turn is a declared HOLD rather than a stop mid-work, or None. | |
| `unfinished` (def) | 862–881 | True when the turn announced it was continuing and then ended anyway. | |
| `_flat` (def) | 1025–1027 | One line of model-authored text, at most `n` characters. | |
| `_norm_agent` (def) | 1030–1036 | One spelling for one agent. | |
| `_row_text` (def) | 1039–1076 | The text a transcript row carries, for the literal strings this check reads. | |
| `_block_text` (def) | 1079–1091 | One content block's text. | |
| `closeout_facts` (def) | 1094–1184 | Walk one transcript and return the close-out facts it states, as literals. teammates name -> what it was spawned for, for spawns that carried a `name` AND whose tool result says the spawn took handed every agent id or teammate name whose … | |
| `agent_transcripts` (def) | 1187–1204 | Every spawned agent's own transcript beside the session's: id -> path. | |
| `closeout_path` (def) | 1207–1223 | Path to the once-per-session record of what has already been reported. | |
| `closeout_reported` (def) | 1226–1244 | What this session has already been told about. | |
| `closeout_record` (def) | 1247–1254 | Add to the record. | |
| `closeout` (def) | 1257–1325 | What this session started and never closed, or None. | |
| `stop_remedy` (def) | 1382–1394 | One instruction that stops background shell `sid` with Bash alone, or with TaskStop. | |
| `closeout_subagent` (def) | 1397–1447 | Background shells THIS agent started and has not closed, or None. | |
| `order_output` (def) | 1553–1616 | Absolute path of the `OUTPUT.md` THIS agent's order named for it, or None. | |
| `in_project` (def) | 1619–1632 | path` as the PROJECT names it, which is how every line below says it. | |
| `read_report` (def) | 1635–1656 | The head of the report at `path`, or None when there is nothing readable there. | |
| `order_report` (def) | 1659–1673 | What is at `path`: "ok", "unmarked", "unfinished" or "absent". | |
| `_turn_budget` (def) | 1679–1687 | wf-turn-budget`'s definitions, loaded at most once per process and only where they are needed — the cap half below, on a `SubagentStop` that already has a report to account for. | |
| `cap_stop` (def) | 1693–1748 | What this stop's own turn counter says, read once per process: `(turn within this allowance, cap, which allowance)` the round ran into its budget `()` the round ended under it `None` nothing measurable was found THREE ANSWERS AND NOT TWO … | |
| `_cap_stop` (def) | 1751–1797 | cap_stop`'s one reading of the counter, the transcript and the handbook. | |
| `at_cap` (def) | 1800–1808 | cap_stop`'s triple at a cap stop, else None — the half most callers want. | |
| `_ours` (def) | 1811–1829 | True when `path` IS a `want` (`stat.S_ISDIR` or `S_ISREG`) that belongs to us. | |
| `counter_state` (def) | 1832–1878 | ({stored counters}, directory)` for this agent, or `({}, "")` when not OURS. | |
| `perf_store` (def) | 1889–1913 | The personnel store under `root`, created if need be, or "" when a LINK is on the way to it. | |
| `cap_perf` (def) | 1916–2058 | File the `PERF` a cap hit owes, and say so. | |
| `stop_report` (def) | 2074–2092 | (ask, marks, path, state)` for the report THIS stop's order named — read once. | |
| `report_delivered` (def) | 2095–2116 | True when this stop left the report its own order named, with nothing left UNMET. | |
| `stop_tail` (def) | 2127–2159 | (hand-back message or None, the agent's working directory or "")` for this stop. | |
| `came_back` (def) | 2162–2170 | True when this stop is a hand-back whose verdict is not `HANDOFF` — a finished run. | |
| `report_elsewhere` (def) | 2173–2202 | The order's report at the same project path inside the agent's OWN working tree, when that tree is not the project and the report there is complete. | |
| `order_expectation` (def) | 2205–2274 | The stopping agent's report against the expectation its own order set, or None. | |
| `senses` (def) | 2285–2339 | Report ONLY the senses this claim needs. | |
| `describe` (def) | 2342–2379 | One sentence: what kind of claim, which channels it needed, which opened. | |
| `widen_reason` (def) | 2382–2416 | The block payload: which required channel is shut, and what is here to open it. | |
| `_runs` (def) | 2438–2440 | (no docstring) | |
| `relayed_claims` (def) | 2443–2467 | The reply's sentences that RESTATE a hand-back's COUNTED claim: each shares a run of `RELAY_RUN` words with the testimony, and carries a count or a quantifier THE TESTIMONY ALSO CARRIES, so the number came from the hand-back and not from … | |
| `_sentences` (def) | 2470–2471 | (no docstring) | |
| `question_only` (def) | 2474–2477 | True when every sentence of the reply is a question to the user: it passes nothing on. | |
| `hold_only` (def) | 2480–2485 | True when every sentence of the reply says what it is waiting on, or asks: a declared hold that MAKES NO CLAIM. | |
| `claim_trips` (def) | 2488–2512 | Every claim the reply trips. | |
| `_new_text` (def) | 2552–2559 | (no docstring) | |
| `image_work` (def) | 2562–2614 | (images, placed_in): the image paths this turn produced, edited, selected or placed, and the files it placed them in, each in first-seen order and bounded. | |
| `image_work.add` (def) | 2569–2571 | (no docstring) | |
| `always_seated` (def) | 2617–2620 | Whether this docket is tried every time rather than 1 in WF_AUDIT_SAMPLE: a docket from the user's words (`TAG:`), or a seat-only claim trip (`JURY_ONLY_TRIPS`). | |
| `seating` (def) | 2623–2651 | (applicable, gate, why, incident) for a turn: every sense its reply's claims and its docket ask for, and the subset whose zero count blocks (`gate`). | |
| `delivered_midturn` (def) | 2657–2666 | The texts of messages delivered INTO the stopping turn, each a `queued_command` attachment row inside it (`turn_rows`). | |
| `_result_text` (def) | 2672–2677 | (no docstring) | |
| `relayed_body` (def) | 2680–2705 | What a peer's message said when its envelope only said where to read it, or "". | |
| `docket_hits` (def) | 2708–2751 | The tag hits this Stop is tried on: its own record's, and the records of messages delivered into the turn while it ran. | |
| `widen` (def) | 2754–3082 | (no docstring) | |
| `audited` (def) | 3085–3104 | True once the Stop that raised the flag has finished every hook, the agent's included. | |
| `_host_stamp` (def) | 3107–3131 | Epoch seconds from a transcript `timestamp`, parsed on the Python 3.6 floor. | |
| `checklist` (def) | 3134–3167 | This turn's asks checklist and the tag's record of it: (checklist, record). | |
| `mark_ended` (def) | 3170–3198 | Record on the tag that a `Stop` ended the turn this checklist belongs to. | |
| `hand_checklist_to_jury` (def) | 3201–3231 | Put the checklist and the reply in front of the widening agent, so a bad split or a blended reply is judged by a reader that did not write it. | |
| `with_checklist` (def) | 3234–3286 | Hand this turn's asks checklist to the widening agent, once. | |
| `capture` (def) | 3312–3330 | Every intention the reply states, in order. | |
| `section_count` (def) | 3354–3361 | The best-supported section count in a reply — the MAX family, never the sum. | |
| `asks_line` (def) | 3364–3387 | The ASKS line for this main `Stop`, or "". | |
| `handoff_brief` (def) | 3453–3518 | Section 1 of the newest `HANDOFF.md` this employee wrote, flattened to one line. | |
| `handoff_action` (def) | 3521–3559 | (the ONE action this issue asks for, the agent's own words for the user, or ""). | |
| `bash_writes` (def) | 3590–3604 | Whether a Bash command changes the tree, its checklist writes not counted. | |
| `worked_inline` (def) | 3607–3635 | {"items": n, "issues": [ids]}` when this turn worked a partitionable backlog in the main thread, else None. | |
| `silent_agents` (def) | 3651–3686 | One `SILENT` line per running agent whose own transcript has not changed for `SILENT_AFTER` and whose harness meta does not say it finished. | |
| `ledger_verdict` (def) | 3689–3901 | The issue ledger's half of this stop (K2c), as (the block, the agent-written quote). | |
| `main` (def) | 3904–3955 | (no docstring) | |

### Top-level installers

#### `install` (1303 lines)

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| § Version helpers | 46–87 | Version helpers | |
| `read_workforce_version()` | 56–64 | WORKFORCE-VERSION lives in references/version.md (§ header of that file). | |
| `version_is_older()` | 69–80 | Is dotted version $1 strictly OLDER than $2? | |
| § Scope selection | 88–173 | Scope selection | |
| § Personal config root | 174–205 | Personal config root | |
| § Census both locations before deciding anything | 206–279 | Census both locations before deciding anything | |
| § A project install BOOTSTRAPS .claude/ when it is absent | 280–330 | A project install BOOTSTRAPS .claude/ when it is absent | |
| § Downgrade guard | 331–1303 | Downgrade guard | |
| `is_workforce_slot()` | 429–434 | Remove what the manifest no longer lists. | |
| `kept_slot_due()` | 436–446 | (no leading comment) | |
| `still_bundled()` | 464–479 | THE BUNDLE GUARD. | |
| `physical_path()` | 492–497 | A RECORDED PATH IS DELETED ONLY INSIDE THE ROOT BEING INSTALLED. | |
| `in_prune_scope()` | 502–508 | True when a physical path lies in this scope's skills root, agents dir or output-styles dir, each resolved the same way. | |
| `prune_scope()` | 510–755 | (no leading comment) | |
| `verify_scope()` | 763–832 | Post-install completeness pass. | |
| `install_to_scope()` | 834–1206 | (no leading comment) | |

#### `install.ps1` (1074 lines)

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `Install-ClaudeWorkforce` (function) | 23–1072 | (no leading comment) | |

### `manifest.txt` — the flag vocabulary

#### `manifest.txt` (697 lines)

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| flag `(no flag)` | 9–9 | fetch unconditionally, overwriting any existing copy | |
| flag `keep` | 10–10 | fetch only if absent on the host (user-editable file; never clobber) | |
| flag `hook` | 11–12 | fetch unconditionally; chmod +x. Registered to a harness event by `/workforce hooks --execute`; `verify` reports whether it is wired | |
| flag `exec` | 13–14 | fetch unconditionally; chmod +x. Invoked by a procedure for its exit code; registered to nothing | |
| flag `style` | 15–18 | fetch unconditionally into <config-root>/output-styles/ (personal) or .claude/output-styles/ (project) — NOT the skill directory. | |
| flag `canary` | 19–23 | fetch unconditionally into <config-root>/agents/ (personal) or .claude/agents/ (project) — NOT the skill directory. | |
| flag `sibling` | 24–27 | fetch into <skills-root>/<name>/ (personal or project skills root), BESIDE skills/workforce/ and never inside it: a whole skill of its own, found only at <skills-root>/<name>/SKILL.md. | |
| flag `exec-sibling` | 28–28 | as `sibling`, plus chmod +x | |
| flag `agent` | 29–32 | fetch the named AGENT.md into <config-root>/agents/<dir>.md (personal) or .claude/agents/<dir>.md (project), <dir> being the agent's directory. | |
| flag `retired` | 33–37 | NOT fetched, and not a shipped file. | |

### `workforce/references/` — doctrine

#### `workforce/references/audit-setup.md` (1504 lines)

Purpose: Everything `audit` does before Step 1: backup, companion skills, model and effort setup, VCS, the canary readiness check, and the ownership preflight.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit setup — the question budget and the gates before the survey | 1–1504 | Everything `audit` does before Step 1: backup, companion skills, model and effort setup, VCS, the canary readiness check, and the ownership preflight. | |
| H2 The question budget — one slot, and it is a ceiling | 16–168 | Companions are materialized from shipped doctrine on absence (never copied — the distribution ships no companion directory; § Step 0.3). | |
| H3 Rendering the calls — one per message, in the table's order | 109–131 | BLOCKING — when more than one `AskUserQuestion` call is owed, each call is the ONLY tool call in its message, and the next is issued only after the previous one is answered.** The table above is the order: consent, then the backup, advisor … | |
| H3 What "pre-selected" means on screen — a label, never a position | 132–168 | AskUserQuestion` has no default and no pre-select field.** Every place this file says an object's value is *pre-selected*, it means the rendering below — nothing else — and it keeps two properties: keeping the current value costs **one … | |
| H2 Step 0.01 — The RUN ORDER: capture the ask verbatim, resolve the root, echo both | 169–237 | This runs before every other gate, and nothing writes until it has printed. | |
| H3 The root is RESOLVED ONCE and never re-derived | 204–220 | Resolve it here, write it into the RUN ORDER, and read it from there for the rest of the run.** Every shipped block spells the root `${CLAUDE_PROJECT_DIR:-$PWD}`, `CLAUDE_PROJECT_DIR` is **measured unset in the Bash tool** (`wf-conform` … | |
| H3 Constraints are FORWARDED, not merely honored here | 221–237 | Every dispatch this run makes carries the `Constraints:` block, verbatim.** That is the `REQUEST (verbatim)` rule the dispatch CHECKPOINT already imposes on every work order an org issues (`procedures/org.md`), applied to the audit's own … | |
| H2 Step 0 — Consent  (question 1 of 6) | 238–282 | Ask before proceeding.** One object: proceed, or stop. | |
| H2 Every writing gate declares its `--review` behavior | 283–296 | --review` writes nothing **anywhere** (`procedures/audit/modes.md` § `--review`). | |
| H2 Step 0.05 — Settings preflight (runs before every writing gate) | 297–366 | Runs right after the backup and before anything that writes** — before the ownership preflight (0.7), the permissions review (0.8), agent registration, and the model rewrite. | |
| H2 How every question is worded — plain language, no exceptions | 367–406 | A reader at question 2 of 6 has installed a skill and typed one command. | |
| H2 Step 0.2 — Backup  (question 2 of 6) | 407–518 | Ask, then take the backup** (`procedures/backup.md`) — before any other gate writes anything. | |
| H2 Step 0.3 — Companion skills | 519–656 | Six companions, owed in two scopes, and only the first group is this step's to write.** No question, no checklist. | |
| H3 Three states, not two — and the third is the common one | 602–656 | All present → a one-line notice"* was the whole rule for a present companion, and it treats a retargeted skill as if it were the shipped one. | |
| H2 Step 0.4 — Model budget, effort budget | 657–924 | Before the first budget call, move every recorded choice of a superseded model to its successor** (`org-config.template.md` § Superseded models), so no budget object offers a value the pool replaced as the project's `(current)` one: | |
| H3 Step 0.4a — Model budget, Call A  (question 3 of 6 · 3 objects) | 699–712 | The structural call: the three non-creative lanes. | |
| H3 Step 0.4b — Model budget, Call B  (question 4 of 6 · 2 objects) | 713–807 | The creative call: the two generative lanes. | |
| H3 Step 0.4c — Effort budget, Call A  (question 5 of 6 · 3 objects) | 808–817 | The structural call: the same three lanes as the model budget's Call A, in the same order. | |
| H3 Step 0.4d — Effort budget, Call B  (question 6 of 6 · 2 objects) | 818–871 | The creative call: the same two lanes as the model budget's Call B. | |
| H3 Which departments are in which lane is NOT a question | 872–924 | It is derived at Step 2 from the work, then reported — never asked, because a per-department question scales with headcount and the fixed-object budget exists to prevent exactly that. | |
| H2 Step 0.5 — VCS preflight | 925–933 | Report whether the project is version-controlled and whether the tree is dirty. | |
| H2 Step 0.6 — Tier-canary readiness (writes nothing) | 934–956 | Registration requires a tier-canary result (`procedures/hire.md` § Preconditions). | |
| H2 Step 0.7 — Ownership and collision preflight (detect, then degrade — stated) | 957–1029 | Runs after the backup** (§ Step 0.2), because everything it finds changes what the run may write and the backup must predate all of it. | |
| H3 Read the succession marker here, and name the lever | 978–1029 | its value changes what Step 3 may convert. | |
| H2 Name collisions — LIVE blocks, NAMESPACE advises, and they are different questions | 1030–1077 | A same-named pair is only a collision where the harness resolves names.** Agents resolve from `.claude/agents/` and `~/.claude/agents/` and nowhere else (`platform.md` fact 5). | |
| H2 Permissions | 1078–1436 | The org has to be able to run once the audit ends, and nothing was checking that it could.** `update` and `vendor` write permission keys; `verify` reports on two of them. | |
| H3 What the harness actually does — DOCUMENTED, not measured | 1109–1124 | platform.md` owns these facts; this table cites them and states what each one costs *here*.** They are facts **14–17**, all DOCUMENTED and none canaried, so they **may inform this procedure and may not block anyone's run** (`platform.md` § … | |
| H3 A FILE-PATH GRANT IS `Edit(path)` — never `Write(path)` | 1125–1178 | MEASURED 2026-08-04, from the harness's own warning on a real tree it had granted: | |
| H3 The design the second directive asks for, and the shape it actually takes | 1179–1195 | The directive asks that agents carry their own permissions so the user's file need not be overwritten. | |
| H3 BLOCKING — this command never ADDS or ENABLES an `env` key, and removes exactly one | 1196–1263 | No procedure in this project may add, edit, or enable an `env` key in any settings file.** The write surface is `permissions.allow` / `permissions.deny` and the `.settings-owned.json` sidecar that records what was added. | |
| H3 Under `--review` | 1264–1276 | Computes everything; writes nothing.** Resolve the settings file, compute the required set, diff it against the union, and **print the block below exactly as it would appear** — with every `+` rendered as `would add`. | |
| H3 Procedure — Step 0.8 | 1277–1307 | Runs at the end of Step 0, after the backup and before any writing gate. | |
| H3 When a write is refused ABOVE the permissions layer | 1308–1410 | Step 0.8's write can be refused by a layer the permissions file does not reach, and this is the defined response — without it a cold reader at this step has none.** `wf-permissions --apply` edits the rules that constrain agents, which is … | |
| H3 Where it is reported — last, and this is the directive | 1411–1436 | The permissions block is the final section of the run report, after the Execution Summary and after the findings.** Not a question, not a mid-run stop, not an interleaved warning. | |
| H2 Step 0.9 — Spawn capability preflight (the measurement everything downstream consumes) | 1437–1504 | Attempt one throwaway spawn. | |
| H3 `INV-SPAWN` — the line this gate owes | 1487–1504 | The attempt count is the point.** A run that printed `UNAVAILABLE` with zero attempts did not measure anything, and that is indistinguishable in every other respect from a run that did. | |

#### `workforce/references/claude-md.md` (247 lines)

Purpose: platform.md` fact 6: CLAUDE.md is injected into every non-fork subagent with no per-agent opt-out.** Its length is multiplied by fan-out.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 CLAUDE.md — the one context cost the org cannot control | 1–247 | platform.md` fact 6: CLAUDE.md is injected into every non-fork subagent with no per-agent opt-out.** Its length is multiplied by fan-out. | |
| H2 Evacuation — the file is emptied, then deleted | 19–100 | Superseding directive, 2026-08-05** (`SKILL.md` § Directives). | |
| H3 Where a line goes | 35–51 | The destination is **JUDGMENT** and is decided during the audit. | |
| H3 Whether a line arrived is MECHANICAL | 52–74 | A per-line ledger: every directive line is `relocated` or `UNPLACED`. | |
| H3 Reconcile the receiving component — the ledger cannot, and it is not trying to | 75–100 | A verbatim copy satisfies retention and says nothing about coherence.** The ledger answers one question — *does this line exist in a component?* — and a component that already paraphrased the rule now states it twice, while a component … | |
| H2 What changed, and what did not | 101–122 | Workforce now generates a marked region and may remove proven duplication.** It still may not delete the user's prose, and the distinction is mechanical rather than editorial. | |
| H2 The rule that keeps this safe | 123–133 | Under-removing costs tokens. | |
| H2 What this does not achieve, stated because it would otherwise be assumed | 134–151 | De-duplication alone does not make a CLAUDE.md sparse.** Measured against the first real org: **0 duplicated lines**, because its handbooks reference paths and directives rather than copying prose — which is good authoring, and it means … | |
| H2 The standing cold-reader request — a remedy that had no producer | 152–223 | THE DURABLE CARRIER WAS REMOVED, AND NOTHING REPLACED IT.** `wf-standing-request` was a `UserPromptSubmit` hook that re-injected the cold-reader request every turn; it went with the two personnel hooks in the simplification release, on the … | |
| H3 The region is still the carrier for one case, and that is a precondition on the evacuation | 190–223 | The generated region is now the live carrier for EVERY project that needs the request**, because the hook that would have replaced it does not ship. | |
| H2 Where it runs | 224–247 | Two calls, two moments, and they are not interchangeable. | |

#### `workforce/references/conversion-department.md` (258 lines)

Purpose: Classifying a mature project's skill content is genuine work, not a lookup.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 The Conversion Department — the judgment a regex cannot make | 1–258 | Classifying a mature project's skill content is genuine work, not a lookup. | |
| H2 Why a department rather than a default or a vote | 21–39 | Mechanical discriminators do not close the question.** Measured on a real 45-skill project: | |
| H2 The reframe that makes most of it tractable | 40–65 | The old question — *is this block SACRED or MACHINERY?* — conflates **who wrote it** with **what happens to it**, and only one of those is hard. | |
| H2 Structure | 66–119 | Three roles in a **pipeline**, not a panel. | |
| H3 A pipeline, because panels measured worse | 80–96 | The instinct here is a panel of judges voting on each block. | |
| H3 What the four-part contract requires | 97–103 | The same source: each subagent needs **an objective, an output format, guidance on tools and sources, and clear task boundaries** — *"missing any of the four causes the subagent to drift."* Both new handbooks carry all four explicitly, and … | |
| H3 Effort scaling is in the handbooks, not left to judgment | 104–119 | Also measured upstream: agents judge their own effort badly, and early versions spawned fifty subagents for simple queries. | |
| H2 Two decisions, not one | 120–132 | The ladder answers a narrower question than it first appears to, and separating them is what makes the hard cases tractable: | |
| H2 The evidence ladder | 133–159 | provenance-analyst` runs **every rung on every block** and reports the full vector. | |
| H2 Four outcomes, and why `IMMATERIAL` is the important one | 160–187 | A single `NO-EVIDENCE` bucket was hiding a clean split.** It collapsed "nothing fired" together with "something depends on this and I cannot tell" — states with completely different consequences. | |
| H2 What happens to each | 188–203 | The function conversion already happened** in every case. | |
| H2 What this department does not do | 204–215 | It never edits a block it is classifying.** Classification is an observation. | |
| H2 Its own check | 216–258 | The department demands a runnable check of every employee, so it has one. | |
| H3 The bias this department cannot fully escape, stated plainly | 242–258 | The LLM-as-judge literature is consistent that a judge should not share a model family with what it judges, and here it always does — the classifier, the analyst, and the auditor are all Claude, judging conversions performed by Claude. | |

#### `workforce/references/conversion-taxonomy.md` (884 lines)

Purpose: This file covers the on-ramp, not the main road.** Conversion applies only to projects that already have skills.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Conversion Taxonomy — what happens to each existing skill | 1–884 | This file covers the on-ramp, not the main road.** Conversion applies only to projects that already have skills. | |
| H2 The prime directive | 11–36 | > **An agent is not the goal. | |
| H2 The dispositions | 37–80 | SUPERSEDED is an annotation, not a seventh row** (§ SUPERSEDED). | |
| H2 SPLIT decomposes four ways | 81–118 | Workflow becomes a handbook; reference sections stay" describes almost nothing that happens to a real skill. | |
| H2 The two paths — and why ONE artifact serves both | 119–292 | Conversion splits a skill along an axis. | |
| H3 Skills are the gateway to their data structures | 149–159 | A skill that fronts a dataset is retained on that basis alone**, whatever else its disposition would have been. | |
| H3 The remainder test | 160–261 | Applied per skill, after the handbook is live and verified: | |
| H4 The cut is a JUDGMENT the audit makes per skill, not a lookup | 173–192 | Stated by the user 2026-08-04: *"It would have to be a judgement call by the ai during the audit to decide how to handle that with each skill and how they interface with agents."* That is the correct register and it is `SKILL.md` Core … | |
| H4 The interface is part of the judgment, not a consequence of it | 193–216 | How an employee calls the reduced skill and what it hands back is exactly where the two layers meet, and it is what the directive is about: *mechanically created context that is solid and dependable.* So **every reduced skill declares its … | |
| H4 BLOCKING — reduction is a transform, verified by the invocation manifest | 217–249 | Directive one makes preservation the floor: a converted system works **better** in the new format, never merely still exists. | |
| H4 The `## Connection` shape | 250–261 | A skill whose mechanism is a connection to an external tool declares it in one section: **the server, the auth mode, and its verbs split into read and write.** Nothing else in the distribution names this, and the evidence for it is … | |
| H3 What moves out is DELETED from the skill, in the same transaction | 262–292 | Reduction is subtractive and it is not optional.** Every span whose content became handbook text is removed from the `SKILL.md` in the transaction that registers the employee — not in a later pass, not "when we get to it". | |
| H2 Nothing is left behind | 293–328 | A converted skill is deleted when nothing invocable remains. | |
| H2 Runaway context — measure proneness, decompose the separable, keep the coherent whole | 329–395 | The dispositions above ask what a skill *is*. | |
| H3 Measure it during the survey — statically, and empirically where the record exists | 337–357 | Runaway-proneness is a reading the survey takes, never an impression it forms. | |
| H3 Convert toward the method — two moves, each with a home already | 358–372 | Decompose separable long-context work into shorter-lived spawns with real isolation boundaries.** The boundary is the point: a spawn returns its **goal and what failed as constraints**, never the thrash transcript — the negative results … | |
| H3 THE JUDGMENT GATE — not every long context is decomposed | 373–382 | Length is evidence, not a verdict.** Some work is one coherent long task where a handoff loses more than it saves — the **lossy-handoff risk**: a summary is not the context it summarises. | |
| H3 Preservation is the floor here too — a decomposition is a TRANSFORM, verified | 383–395 | Directive one makes preservation the floor, so a decomposition is never accepted on the author's account of it: **the converted architecture must still do everything the original did.** This is the transform-with-verification that governs … | |
| H2 ORCHESTRATOR | 396–482 | Qualifies when agent machinery is the skill's OUTPUT**, not one of its steps: | |
| H3 The removal test — decidable, and it is the whole section | 404–450 | > **Delete the spawn. | |
| H3 An orchestrator's dispatch ships with its missing-result handler | 451–482 | An orchestrator's whole function is to dispatch, so **the one thing it may never leave undefined is what happens when a dispatch returns nothing.** A spawn comes back empty for reasons the orchestrator does not control: the harness … | |
| H2 RETAIN — refusals, not judgments | 483–519 | No panel. | |
| H2 Hand-written intake — classify before touching, default to sacred | 520–559 | people-authored library that is most of the file; on a generator-managed one it is the ragged prose between managed spans. | |
| H2 SUCCESSION — when workforce is taking the library over | 560–855 | > **"We want to make sure that the skills/etc that are specifically installed from ~/lab/claude-enforcer > are completely upgraded with the systems provided here, including the data managed by them." | |
| H3 Succession is FROM a named predecessor — never from "the past" | 621–649 | succession: declared` was a boolean, and a boolean cannot say whom.** Rules 3 and 7 stand down on the premise that *"a retired owner never runs again"* — which is true of the generator being succeeded and says nothing about any other … | |
| H3 What stands down, and why | 650–656 | (heading only) | |
| H3 A declared succession retires nothing — the sweep does | 657–683 | MEASURED 2026-08-04, and it falsifies the premise as it was written.** `~/lab/claude-enforcer` is live: newest commit `4851b46`, dated 2026-08-03, installed and invocable. | |
| H3 What still refuses — and this list is the point | 684–713 | Succession is not "convert everything". | |
| H3 What succession removes — the half that was missing | 714–783 | Standing down two refusals only decides what may be *converted*. | |
| H3 What succession does not do | 784–855 | It does not delete arbitrary files, touch an immutable span, or convert an orchestrator (other than the superseded generator, which is removed entirely). | |
| H2 SUPERSEDED — redundancy is reported, never resolved | 856–884 | The six dispositions classify a skill by **what it is**. | |

#### `workforce/references/data-skills.md` (283 lines)

Purpose: A **data skill** holds a dataset: its schema, its invariants, the scripts that maintain it, and the contract for what happens when it is missing.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Data Skills — the artifact that holds an employee's records | 1–283 | A **data skill** holds a dataset: its schema, its invariants, the scripts that maintain it, and the contract for what happens when it is missing. | |
| H2 The data never moves | 24–45 | Conversion does not relocate a dataset.** The files stay at their existing paths; the data skill is written *around* them. | |
| H2 Required sections | 46–169 | A data skill that lacks any of these is a `verify` finding. | |
| H3 `## Schema` | 50–54 | The shape of each file, field by field, with types and units. | |
| H3 `## Invariants` | 55–86 | What may never happen. | |
| H3 `## Degradation` | 87–93 | Behavior when the data is **absent**, **empty**, **stale**, or **corrupt** — four states, each answered, and the safe direction named for each. | |
| H3 `## Owner` | 94–101 | Exactly one Records Owner employee; its Lead is the second key (`records-ownership.md`). | |
| H3 `## Git policy` | 102–108 | Tracked or host-local, **and the file the ignore rule lives in**, by path. | |
| H3 `## Seed` | 109–112 | What an empty instance looks like — the literal bytes for a fresh install. | |
| H3 `## Maintainers` | 113–121 | Every script and hook that reads or writes this data, by path, with one line on what it does and whether it is load-bearing. | |
| H3 The row shape, and the cell that does the work | 122–169 | Every maintainer is one row of four cells. | |
| H2 Naming, and the collision that resolves silently | 170–192 | One skill per dataset means a project can gain dozens of new skill names at once, in a namespace that already holds the user's own and where **a duplicate resolves by filesystem read order with no documented precedence** — the loser simply … | |
| H2 A predecessor's record system — converted, never re-typed | 193–222 | The commonest thing a superseded generator leaves behind is a knowledge base**, and it is the case most likely to be mishandled in both directions: stranded by a sweep that reads it as scaffolding, or mangled by a run that tries to … | |
| H2 Scope: one dataset, one skill | 223–236 | Scope a data skill to **one coherent dataset with one owner** — never to whichever skill happened to contain it. | |
| H2 What a data skill may not contain | 237–252 | > **Schema, data, scripts, and constraints — but no procedure that an employee performs. | |
| H2 Every data skill is reachable from a handbook | 253–263 | No dataset without a named reader or writer.** A data skill workforce wrote must be named as a dependency by at least one handbook. | |
| H2 The gateway survives every optimisation, not just the conversion | 264–283 | A skill fronting live data is the only sanctioned path to it, so removing the skill strands the data.** The files are not deleted — which is precisely what makes this failure quiet. | |

#### `workforce/references/deferred.md` (353 lines)

Purpose: Six shipped files instruct a run to **"queue a `review`"**, and one to queue a per-handbook rewrite.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Deferred Work — the queue six writers already assumed existed | 1–353 | Six shipped files instruct a run to **"queue a `review`"**, and one to queue a per-handbook rewrite. | |
| H2 Location and shape | 16–235 | ${CLAUDE_PROJECT_DIR}/.claude/workforce/deferred.md` — **project state, never inside the skill** (`scopes.md`), so one installed skill serves many projects without their backlogs merging. | |
| H3 DISCHARGED INTO A DETECTOR — the third closure path, and its guard | 55–235 | A row may be closed by moving its condition to a STANDING DETECTOR, and this is strictly better than holding the row.** A queue row is a *remembered* fact, read only by whoever opens this file, and it can outlive the thing it describes — … | |
| H2 Who writes rows | 236–254 | Adding a source means adding a row to this table in the same change.** A `queue` instruction with no row here points at a queue that will not know what to do with it — which is the state this file was written to end. | |
| H2 How a row is discharged, automatically | 255–296 | Two halves, and both are needed. | |
| H3 1. Every command surfaces the backlog — nothing is forgotten | 259–271 | The provenance header (`procedures/verify.md` § Provenance header) carries one line, printed by every command that prints the header, **always, including zero**: | |
| H3 2. Every command drains its own rows at entry — nobody has to remember which | 272–296 | At entry, before doing anything else, a command reads the queue and discharges every OPEN row whose `discharged by` names that command.** `review` discharges queued reviews; `verify` discharges the deferred canary; `model-map --execute` … | |
| H2 The row nobody discharges | 297–328 | The two halves above cannot make someone run a command. | |
| H3 What this honestly cannot do | 314–328 | It cannot run a command the user never runs. | |
| H2 The run invariant | 329–353 | INV-DEFERRED` (`references/invariants.md` row 12) counts **rows carried in, rows discharged, rows decided, rows added, rows AGED**, printed by `audit` Step 7 whether or not any is nonzero: | |

#### `workforce/references/directives.md` (696 lines)

Purpose: Moved byte-for-byte out of `SKILL.md` on 2026-11-10, so that ~9,000 words are not loaded on every `/workforce` invocation.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Workforce — the user's directives | 1–696 | Moved byte-for-byte out of `SKILL.md` on 2026-11-10, so that ~9,000 words are not loaded on every `/workforce` invocation. | |
| H2 Directives | 8–696 | Directives captured here are **sacred**: quoted verbatim, never reworded, paraphrased, summarized, or reordered. | |

#### `workforce/references/discovery.md` (197 lines)

Purpose: about it is trusted**, and binds that to what the audit is allowed to do.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Discovery — how much a finding is trusted, and what may be done about it | 1–197 | conversion-taxonomy.md` classifies **what a skill is**. | |
| H2 Reliability tiers | 13–31 | Every discovery signal carries one. | |
| H2 The directive-touch hard floor | 32–45 | > downgrade the finding to FLAG-ONLY — regardless of its class, its tier, or its severity. | |
| H2 Quarantine is counted, never silent | 46–66 | An artifact that cannot be parsed is **quarantined**: excluded from downstream work, and **included in every total**. | |
| H2 Both directions, always | 67–135 | Discovery that walks only one direction finds only one class of problem. | |
| H3 The reverse Sources census — who is wired to each reference root | 81–97 | The **sources** row is the twin of **records**, run over reference material instead of datasets. | |
| H3 Dead wiring | 98–114 | A hook registered at a path that no longer exists is **non-blocking at runtime and silently drops whatever it enforced**. | |
| H3 Count registrations, not unique scripts | 115–135 | Four numbers, because collapsing them loses the one that changes: | |
| H2 Intentional overlap is not a collision | 136–156 | An overlap is a **collision** only when it produces selection-shadowing, dispatch-bypass, suppression, or a mutation race — **and** no marker declares the co-presence intentional. | |
| H2 Fluency: every convention here is an example, never the population | 157–186 | The shapes below were learned from real projects. | |
| H2 Greenfield discovers from intent | 187–197 | A project with no existing artifacts is not a project with no evidence. | |

#### `workforce/references/enforcement.md` (337 lines)

Purpose: The single most important table in this project:

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Enforcement — what can actually be enforced, and what cannot | 1–337 | The single most important table in this project: | |
| H2 Why the chain of command cannot be enforced | 33–61 | Two mechanisms look like they should work. | |
| H2 The host can withdraw a capability this design depends on | 62–94 | Every guarantee here is conditional on capabilities workforce does not own**, and the sharpest case is subagent spawning: the cold-read probe, the tier canary, and every panel are spawns. | |
| H2 Three paths, or it does not propagate | 95–140 | A shipped mechanism needs all three of these, and the missing one is never obvious from the machine you are sitting at. | |
| H2 Nothing ships dormant — the rule the hook findings actually support | 141–256 | The default hook set is whatever `manifest.txt` § Hooks declares, and `procedures/hooks.md` § What is wired is the authority on the set** — each row there names its event, its matcher, and what it guards. | |
| H2 The machine-owned region — a sidecar, because **JSON has no comments** | 257–323 | anyway, alongside the correct instruction to *"parse, mutate, validate, write"* — two rules that cannot both hold, six lines apart. | |
| H2 Immutable directive blocks | 324–337 | summarized, reordered, or moved. | |

#### `workforce/references/evaluators.md` (846 lines)

Purpose: Four capabilities every project gets: **code quality review**, **text authenticity review**, **web-security review**, and **UI design review**.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Evaluators — code, text, and security quality review | 1–846 | Four capabilities every project gets: **code quality review**, **text authenticity review**, **web-security review**, and **UI design review**. | |
| H2 Why they matter here specifically | 35–50 | verification.md` ranks checks, and tier 4 — a second agent judging against stated criteria — is the weakest because it is still a judgment. | |
| H2 Skill *and* employee — at different tiers | 51–72 | The obvious design is "make them employees." That breaks on a measured constraint: **ICs carry `disallowedTools: Agent`** (`platform.md` fact 2c), so an IC can never dispatch to an evaluator. | |
| H2 The evaluators — three built catalogs and a seed | 73–136 | code-evaluator`, `text-eval`, and `security-evaluator` each ship a **built catalog**; `ui-design` ships a **seed spec** and becomes a built catalog on the first project that grows one. | |
| H2 An evaluator's handbook asserts NOTHING about its catalog's structure | 137–160 | Severity ladders, confidence tiers, clustering rules, `[hard]` classes — **each exists in some catalogs and not others**, and a handbook is where a wrong assumption becomes an unsatisfiable instruction handed to a cold executor. | |
| H2 An IC READS the catalog; it never INVOKES the skill | 161–253 | A catalog lives in a skill, and a skill routinely instructs spawning its own agents — `text-eval` directs `glyph-counter` and `voiceprint-examiner`. | |
| H2 Converting a customized evaluator — what "converts" actually produces | 254–409 | audit-setup.md` (§ Three states, not two) says a customized companion **converts**, and said nothing about what that yields. | |
| H3 The supersession register | 274–305 | The append rule says *"check whether the shipped entry is one the project has superseded"*, and until there is a register, that check is a fresh judgment made by reading prose on every run — which is the kind of check that quietly stops … | |
| H3 A register scoped by enumeration goes stale | 306–361 | Where a row's REASON is about a corpus, its SCOPE names the corpus — never the list of paths that happened to exist the day it was written.** An enumerated scope is correct on the day and silently wrong afterwards: every path added later … | |
| H3 House rules dominate, and the register is the sole source of a demotion | 362–409 | A project's house rules set the precedence; an evaluator's read of the file in front of it does not.** The house rules are two things: the supersession register above, and the catalog's own scope statements — each `[hard]` tell, the … | |
| H2 Where a catalog resolves from — `wf-catalog` | 410–526 | The corpus lives at the install; the house rules stay in the project.** `wf-catalog --root <tree>` answers "where does this project read the `code` / `text` / `security` catalog from", in one order: the project's own copy under … | |
| H3 Migration — `wf-catalog --migrate` | 441–526 | An existing copy is not left in place forever: residue is a defect in its own right (SKILL.md § Directives, *"I don't want to leave any of the old system still there"*). | |
| H2 Seeding the catalog | 527–635 | The catalogs originate in claude-enforcer, which this project supersedes. | |
| H2 Forcible propagation | 636–781 | claude-enforcer's third clause on this is the one to carry, because a growing catalog that does not reach installed copies is a catalog that only helps new projects: | |
| H3 Succession removes the source — reconcile BEFORE the sweep, not after | 657–696 | Forcible propagation compares the project's catalog against the predecessor's shipped one.** Under succession the predecessor is removed entirely (`conversion-taxonomy.md` § What still refuses), and it takes the source with it: the shipped … | |
| H3 When the catalog cannot be appended | 697–781 | > **"the audit should be able to modify any of these files" | |
| H2 Wiring into the org | 782–846 | audit`** — the evaluators are not installed by the companion gate; they ship in the user install and the gate checks each is reachable, project first (`references/audit-setup.md` § Step 0.3), while Step 6-F retires a project's own copy. | |

#### `workforce/references/handbook-templates.md` (715 lines)

Purpose: Three templates.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Handbook Templates — CEO, Lead, IC | 1–715 | Three templates. | |
| H2 Employees INVOKE skills — the second half of the two-path design | 39–89 | Skill` is already in the default grant** (see above). | |
| H3 A handbook read from more than one root | 61–89 | A handbook read from more than one root names each skill in a form every one of those roots resolves.** A nested project adopted into its parent's org by symlink has its handbook read from two roots, and the two list the same skill under … | |
| H2 CEO — the main session, not a spawned agent | 90–273 | The human and Claude in the main conversation are the CEO.** This keeps thinking transparent — you see the reasoning, not just a summary from a spawn. | |
| H1 Chief Executive [fenced] | 120–269 | You are <persona>. | |
| H2 Role [fenced] | 125–127 | <One paragraph: accountable for X; explicitly not accountable for Y.> | |
| H2 Scope [fenced] | 128–131 | IN: cross-department work orders; conflicts between departments; strategy; hiring proposals. - OUT: anything one department Lead can complete alone. | |
| H2 Directives [fenced] | 132–146 | These bind you and outrank every step below. | |
| H2 Sources [fenced] | 147–163 | The project's authoritative reference material this work draws on. | |
| H2 Chain of Command [fenced] | 164–177 | (The block sits here and is **generated**; its canonical text lives at `procedures/org.md` § Mode: `embed` — the one place `org embed` reads when it writes it. | |
| H2 Verification [fenced] | 178–189 | Check: `test -s .claude/workforce/org-chart.md` — expect exit 0 - Negative: `test -s /dev/null` — expect nonzero Before returning: (1) every dispatched work order returned a verdict and an artifact path that exists on disk; (2) every … | |
| H2 Guardrails [fenced] | 190–223 | NEVER re-specify a Lead's steps. | |
| H2 Exit criteria [fenced] | 224–227 | <Stated in verifiable terms before anything is dispatched.> You are done when every dispatched order returned PASS and the integrated result satisfies them. | |
| H2 Escalation [fenced] | 228–234 | If the ask conflicts with the Strategic Objective or the Principles, do NOT proceed — the conflict is a defect in the upper documents. | |
| H2 Probe [fenced] | 235–238 | Task: <a small cross-department ask, self-contained, requiring one dispatch and one integration.> Correct result: <a named artifact at the reporting path, plus a one-line conformance statement.> | |
| H2 Reporting [fenced] | 239–269 | Write the integrated result to `.claude/workforce/work/<run-id>/ceo/OUTPUT.md`. | |
| H2 Lead | 274–332 | tier: 2`, `reports-to: ceo`, and **no `## Procedure`** — a coordinator's job is judgment, and a numbered script for a coordinator is the over-specification failure. | |
| H2 Guardrails [fenced] | 292–330 | NEVER pass through. | |
| H2 IC | 333–627 | Never name a work product whose file name begins with REPORT, SUMMARY, FINDINGS or ANALYSIS and ends in `.md`, in any case.** The harness refuses a subagent's `Write` to such a basename (`platform.md` fact 25), so the employee's … | |
| H1 <Role> [fenced] | 360–606 | You are <persona>. <How a practitioner of this craft works, written from the dossier's masters.> | |
| H2 Backed by peers [fenced] | 364–377 | Your opening is held by leading practitioners of your own craft, in their own words. | |
| H2 Role [fenced] | 378–380 | <One paragraph: accountable for X; explicitly not accountable for Y.> | |
| H2 Scope [fenced] | 381–384 | IN: <the specific work> - OUT: <the adjacent work that belongs to someone else, named> | |
| H2 Directives [fenced] | 385–394 | These bind you and outrank every step below. | |
| H2 Sources [fenced] | 395–423 | The project's authoritative reference material for this work — where its truth lives. | |
| H2 Procedure [fenced] | 424–428 | <Literal step. | |
| H2 Verification [fenced] | 429–500 | Check: `<exact command>` — expect <exit 0 \| the exact expected result> - Regression: `<the project's full suite>` — expect <exit 0 \| the exact expected result> - Negative: `<the same command against an input that MUST be rejected>` — … | |
| H2 Guardrails [fenced] | 501–520 | NEVER edit files outside <the scope paths> **and your own reporting directory under `.claude/workforce/work/`**. | |
| H2 Exit criteria [fenced] | 521–523 | <Verifiable. | |
| H2 Escalation [fenced] | 524–528 | If this handbook does not cover the case, do NOT guess and do NOT work around it. | |
| H2 Probe [fenced] | 529–566 | Task: <a small self-contained task exercising the Procedure end to end.> Correct result: <the artifact, and the Verification check passing.> | |
| H2 Reporting [fenced] | 567–606 | Write your deliverable to `.claude/workforce/work/<run-id>/<name>/OUTPUT.md`. | |
| H2 Untrusted-content-facing IC | 628–706 | This covers every IC whose tools reach content it did not write** — a fetched web page (`mcp__e2e-proof-mcp` web_fetch, or `WebFetch`) AND an inbound correspondence, inbox, or calendar source (`mcp__*Gmail*`, `mcp__*Calendar*` … | |
| H2 Persona | 707–715 | Every employee gets a distinct persona — a stated point of view, not decoration. | |

#### `workforce/references/invariants.md` (374 lines)

Purpose: A normative claim in this project is one of three things, and **each kind has exactly one place it can be enforced.** Filing a claim under the wrong kind is how a rule ends up written and unwired.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Run Invariants — the promises a run must print, not just keep | 1–374 | A normative claim in this project is one of three things, and **each kind has exactly one place it can be enforced.** Filing a claim under the wrong kind is how a rule ends up written and unwired. | |
| H2 The rule | 29–37 | > **An invariant that cannot print its own evidence is not enforced — it is intended. | |
| H2 The set | 38–275 | Forty-eight, and the list is closed: adding a procedural invariant means adding a row here and a line to the report, in the same change. | |
| H2 When they are computed, and why that is not when they are printed | 276–357 | Compute and gate BEFORE the sweep. | |
| H2 Why this exists | 358–374 | Five defects of one shape, all found by running the system rather than by reading it: | |

#### `workforce/references/legacy-markers.md` (393 lines)

Purpose: A project workforce lands on may already be managed by another generator.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Legacy Markers — recognizing a predecessor system by what it emitted | 1–393 | A project workforce lands on may already be managed by another generator. | |
| H2 The marker table | 19–309 | Stated once. | |
| H3 A family MENTIONED is not a family PRESENT | 53–70 | The same run reported a fourth, `MODEL-SWITCH-GATE`, and **it was not there**. | |
| H3 `origin:` has at least five roles, and only one of them is a paired span | 71–111 | MODELLED, 2026-08-01** (`fixtures/f16-origin-roles`). | |
| H3 The five families this project emits are its OWN, and the class is load-bearing | 112–146 | Measured on the first completed audit, 2026-08-01. | |
| H3 Ownership must not require the word `origin:` | 147–176 | The foreign-owner regex keys on the literal `origin:`, so a generator using any other attribute name is invisible as an owner** — while its blocks are still found by the generic family detector. | |
| H3 The floor: a generator that emits no markers at all | 177–194 | Family-based ownership raises the floor; it does not reach it. | |
| H3 Unattributable is NOT unowned — and this is the rule that matters | 195–210 | The dangerous inference is the quiet one: *no marker → hand-authored → succession may take it.* That reasoning treats **absence of evidence of ownership as evidence of absence**, and it is how a markerless generator's output becomes … | |
| H3 A hand-edited generated block — the marker lies, and the sidecar is the only tell | 211–241 | Every rule here keys on the marker, and a marker says *who emitted the block* — never *who last wrote its contents*. | |
| H3 An unpaired marker is REPORTED, and repaired only inside a family workforce owns | 242–267 | An imbalance is excluded from the sweep (below) — and exclusion is not a resolution. | |
| H3 A file-scope ownership header is not an unterminated span | 268–284 | closes is declaring **the whole file** machine-owned. | |
| H3 Pairing is verified before any sweep, never assumed | 285–309 | Counting openers tells you how many blocks there are. | |
| H2 Disposition by category, never by authorship | 310–330 | The predecessor wrote it" is not grounds for deletion. | |
| H2 The protected class | 331–375 | inside* files a foreign generator owns. | |
| H3 Embedded user text is a counted gate, not a caution | 347–375 | Inline user wording inside a generated block** — a quoted phrase, a `Source directive:` preamble, a sentence in the user's voice inside machinery — is **extracted verbatim first**, and only then is the husk removed. | |
| H2 Unrecognized blocks quarantine | 376–386 | A block that looks machine-generated but matches no row above is **reported, never touched**. | |
| H2 Reporting | 387–393 | A succession run reports, per marker class: how many were found, how many removed, how many quarantined, and — for the protected class — how many extracted against how many censused. | |

#### `workforce/references/org-chart-format.md` (417 lines)

Purpose: skill (`scopes.md`), so one installed skill can serve many projects.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Org Chart Format | 1–417 | skill (`scopes.md`), so one installed skill can serve many projects. | |
| H2 ORG-RECORD — the per-handbook block | 31–66 | Immediately after frontmatter in every handbook. | |
| H2 `workforce-version:` on the header | 67–100 | The chart says which release built this org, in its first three lines. | |
| H2 Chart layout | 101–278 | The honesty line is **mandatory and verbatim** (Chain-of-Command Gate). | |
| H1 Org Chart [fenced] | 104–246 | Chain of command is enforced by prose plus permissions.deny. | |
| H2 Chain of Command [fenced] | 116–123 | ceo (T1) - eng-lead (T2) - eng-implementer (T3) - eng-test-writer (T3) - docs-lead (T2) - docs-writer (T3) | |
| H2 Orchestrators [fenced] | 124–128 | (heading only) | |
| H2 Mechanicals [fenced] | 129–231 | What the dispatcher reads before it picks a node** (`procedures/org.md` § Canonical Dispatch CHECKPOINT clause 2). | |
| H3 `Covers` is DERIVED, never authored [fenced] | 141–159 | > **A `Covers` cell is generated from what the command enumerates about itself. | |
| H3 Reduced skills are Mechanicals rows too [fenced] | 160–182 | A reduced skill is a one-off entry point that spawns nothing (`conversion-taxonomy.md` § The two paths), so it belongs in this table beside the shell commands — otherwise the quick path is invisible to dispatch and every mechanical ask … | |
| H3 `Scope` — the state that decides whether clause 2 may fire [fenced] | 183–206 | declared` costs a hop, never a capability.** The row stays in the table and stays dispatchable — a node's work order may name the command as a step. | |
| H3 What derivation does not establish, and why it is not ours to establish [fenced] | 207–231 | Enumeration says what the command **will execute**. | |
| H2 Roster [fenced] | 232–235 | (heading only) | |
| H2 Departments [fenced] | 236–241 | Lead: eng-lead · ICs: eng-implementer, eng-test-writer - Owned playbooks: /code-evaluator (owner: eng-test-writer) - Spawn budget: Lead ≤3 parallel | |
| H3 Engineering [fenced] | 237–241 | Lead: eng-lead · ICs: eng-implementer, eng-test-writer - Owned playbooks: /code-evaluator (owner: eng-test-writer) - Spawn budget: Lead ≤3 parallel | |
| H2 Per-Employee Detail [fenced] | 242–246 | Role: … · Scope: … · Exit criteria: … · Verification: … · Escalates to: eng-lead - Contract stamp: sha256:3f1c… (matches; wf-stamp OK) · handbook-version 3 · workforce-version <WORKFORCE-VERSION> - Release: probe PASS 2026-07-29 … | |
| H3 @agent-eng-test-writer [fenced] | 243–246 | Role: … · Scope: … · Exit criteria: … · Verification: … · Escalates to: eng-lead - Contract stamp: sha256:3f1c… (matches; wf-stamp OK) · handbook-version 3 · workforce-version <WORKFORCE-VERSION> - Release: probe PASS 2026-07-29 … | |
| H3 Adopted rows | 260–278 | An agent with no `ORG-RECORD` marker and no COMMITTED journal row is an adopted row (`procedures/org.md` step 1a). | |
| H2 What `wf-org-chart` writes | 279–331 | org index` step 6 runs `wf-org-chart --root <project> --execute`. | |
| H2 The generated `## Skills` block | 332–344 | A chart may carry a skills reference list, and it goes under `## Skills` — never inside `## Mechanicals`, which `procedures/org.md` reserves for rows with a coverage boundary and an exit code. | |
| H2 `Synced:` — what a hook changed, kept apart from `Generated:` | 345–362 | Generated:` says when a full `org index` last ran, and **nothing but an index may write it**. | |
| H2 Failure rows — loud, never silent absences | 363–387 | A skill or agent that cannot be represented gets a row saying so. | |
| H2 Regeneration | 388–406 | org index` globs `.claude/agents/**/*.md`, parses frontmatter + ORG-RECORD, diffs against the prior chart, and reports **NEW / REMOVED / UPDATED / UNCHANGED**. | |
| H2 ORG-CHAIN — the chart's data, pushed into handbooks | 407–417 | org embed` writes each employee's reports, escalation target, and spawn budget into its own handbook, between `<!-- ORG-CHAIN START/END -->` markers, reconciled NOOP / REFRESH / INSERT / REPORT-malformed. | |

#### `workforce/references/org-config.template.md` (664 lines)

Purpose: This is **your** file.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Org Config | 1–664 | This is **your** file. | |
| H2 Model statics — the pool the model budget proposes from | 20–196 | These are the only IDs `audit` and `model-map` may propose.** Anything else reaches a config by the user typing it into the budget's "Other" field. | |
| H3 Superseded models — the map a recorded choice is moved by | 149–196 | One row per model the pool replaced with a successor.** It is not part of the pool: no ID here is offered by any budget question, and the pool's `#` table above is the only list of what is offered. | |
| H2 Effort statics — the ladder the effort budget proposes from | 197–267 | The rungs are `max`, `xhigh`, `high`, `medium`, `low` (`references/platform.md` fact 12b — DOCUMENTED and unverified, and availability varies by model, so offer only rungs the selected model supports and never invent one). | |
| H2 Budget question wording — the four calls, stated once | 268–322 | The header and body of all four budget calls live here.** A caller reads the blocks below, prints them above its option set, and renders the WHOLE call — header, body, objects, options — verbatim, assembling no part of it by hand. | |
| H3 Wording: model / CALL A | 287–296 | > **Which model should each kind of agent use?** > Different work needs different models, and each agent is pinned to one so you never get asked again. > You can change any of these later with `/workforce model-map`. > > · **Agents that … | |
| H3 Wording: model / CALL B | 297–305 | > **Which model should the creative agents use?** > These agents produce the finished work — the writing, and the visuals — so they are pinned separately. > You can change either later with `/workforce model-map`. > > · **Writing & copy … | |
| H3 Wording: effort / CALL A | 306–313 | > **How hard should each kind of agent think?** > Higher settings are slower and cost more. | |
| H3 Wording: effort / CALL B | 314–322 | > **How hard should the creative agents think?** > Higher settings are slower and cost more. | |
| H2 The four lanes — and the creative split that makes five | 323–522 | Work is budgeted by **what kind of work it is**, not only by where the employee sits. | |
| H3 Analytical — the baseline  (EDIT THESE FREELY) | 352–411 | The Lead and IC defaults are the analytical selection.** There is no separate "tier" question: an employee with no lane override resolves to the analytical row for its tier. | |
| H3 Creative — two lanes, text and visual | 412–468 | The former single creative lane is split in two. | |
| H3 Code | 469–492 | A blank model cell falls to the analytical row for that employee's tier — the same meaning a blank has everywhere else in this file. | |
| H3 Session advisor | 493–514 | The advisor model runs alongside the main session only — it does not reach spawned employees, which is why it has no effort setting: nothing spawns at an effort level it controls. | |
| H3 Lane assignment is total, and its residual is reported | 515–522 | Every department lands in exactly one lane.** A department matching none falls to **analytical** — the baseline — and is **named in the run report as unclassified**, never silently defaulted. | |
| H2 Employee overrides (rare — one employee whose work differs from its department's) | 523–546 | Pins one employee's model and effort regardless of which department it sits in. | |
| H2 Resolution | 547–562 | Resolution order for any one employee: employee override → lane override → analytical tier default.** Stated once, here; every procedure reads it from this file rather than restating it. | |
| H2 Departments | 563–567 | (heading only) | |
| H2 Caps | 568–581 | Defaults live in `references/procedure-for-procedures.md`. | |
| H2 Per-project markers | 582–614 | Managed by `audit`. | |
| H2 Gate map | 615–634 | Per-project. | |
| H2 Coverage sets | 635–664 | Per-project. | |
| H3 The Sources map is derived, never re-listed here (anti-drift, load-bearing) | 654–664 | The handbook's `## Sources` is the ONE authored record of what each craft reads.** The reverse Sources census (`discovery.md` § Both directions, always — the sources row), the `INV-SOURCES` count (`invariants.md`), and the Sources `## … | |

#### `workforce/references/org-design.md` (410 lines)

Purpose: An org is derived from the work a project involves, not from the skills it happens to have.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Org Design — deriving a company from a project | 1–410 | An org is derived from the work a project involves, not from the skills it happens to have. | |
| H2 Three modes, one destination | 18–31 | Brownfield is greenfield **plus** conversion, never instead of it. | |
| H2 Evidence, ranked | 32–62 | Read in this order. | |
| H2 Provisional verification — roles whose check does not exist yet | 63–123 | The rule that a role without a nameable check is not hired is right, and where the tooling has not been built yet it drops every role that would have built it. | |
| H2 What actually signals a department | 124–145 | A department is warranted when work has a **distinct output, a distinct notion of done, and a distinct way of being wrong. | |
| H2 The minimum viable org | 146–168 | Hire the smallest company that can do the work, and let it grow from evidence. | |
| H2 Not every job needs an employee — create a skill instead | 169–202 | Before hiring anyone, ask whether the work needs judgment at all.** An employee is a document to maintain, a probe to run after every amendment, and a spawn to pay for on every dispatch. | |
| H2 Design against runaway context — the greenfield twin of decomposition | 203–221 | Runaway context is not only a conversion problem. | |
| H2 When the evidence runs out | 222–238 | Where the project cannot answer a question that changes the roster, **design from what is present**. | |
| H2 Where the greenfield org comes from, concretely | 239–281 | Gather evidence (above), and report what was found *and what was absent*. | |
| H3 The expected roster comes from the project's domain, not only its files | 263–281 | Derive the expected roster from the project's DOMAIN or TYPE**, using the recruiter on the domain itself — "a marketing/web build" implies front-end, a design critic, content, and QA/e2e before a single one of those files is read. | |
| H2 Wiring the org to its reference material — the Sources criterion | 282–410 | An org that cannot find the material it needs is gaslit by its own project. | |
| H3 Reference inventory — what authoritative material the project holds | 291–299 | Before wiring anyone, enumerate the material. | |
| H3 Who-consults-what — the reverse census | 300–306 | For every root in the inventory, name which employee's `## Sources` should carry it. | |
| H3 The Sources inclusion + wiring criterion | 307–372 | A root X is a source for craft E when ALL hold, each cited to evidence, none invented: | |
| H3 The project ledger is a type-2 source on every producing craft | 373–390 | Every producing craft is wired to the project ledger as a type-2 source**, `consult` mode scoped to that craft's subjects. | |
| H3 Seam-completeness — authority over structure | 391–410 | Wiring reads is half the seam; the other half is authority over what gets written and removed. | |

#### `workforce/references/org-doctrine.md` (116 lines)

Purpose: The organizational model is Sam Carpenter's *Work the System*, adapted where the medium differs.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Org Doctrine — the three documents and the loop that maintains them | 1–116 | The organizational model is Sam Carpenter's *Work the System*, adapted where the medium differs. | |
| H2 The three documents | 15–47 | The hierarchy is not decorative. | |
| H2 The coupled invariant | 48–63 | Strict execution and instant amendment are one rule, not two.** Neither half survives alone: rigidity without a fast amendment path produces circumvention; flexibility without rigidity produces drift. | |
| H2 Four mechanics worth understanding before reading the procedures | 64–92 | A question is a defect.** An employee that asks a clarifying question has found a hole in its handbook. | |
| H2 Where this system departs from the book | 93–107 | Recorded deliberately, so a future maintainer does not "restore" something that was removed on purpose. | |
| H2 The measure of a healthy org | 108–116 | Carpenter's own: **the share of time spent *fixing* systems falls over time, while time spent *maintaining* them rises.** `review --stats` reports that ratio from the personnel ledger. | |

#### `workforce/references/passes.md` (304 lines)

Purpose: An **optimization pass** recognises one defect class across any project's skills, scripts, hooks, and agents, and states what may be done about it.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 The optimization pass catalog | 1–304 | An **optimization pass** recognises one defect class across any project's skills, scripts, hooks, and agents, and states what may be done about it. | |
| H2 The admission rule | 11–25 | > **No pass enters this catalog without a `defect` citation that resolves to a recorded defect — > a `plan/` record, a `measurements/` file, or a transaction under `plan/transactions/`. | |
| H2 A detector ships with its fix | 26–28 | (heading only) | |
| H2 Directives | 29–51 | > **"You always have to produce the autoapply mechanism. | |
| H2 What a pass may do | 52–98 | Borrowed from compiler practice, where **legality and profitability are separate gates** — many transforms preserve behaviour while only a few improve anything. | |
| H2 The catalog | 99–223 | wf-apply --root <tree>` displays the exact edit; `--execute` applies it. | |
| H3 `PASS-DEAD-HOOK` — the first AUTO pass | 109–146 | wf-apply --root <tree>` displays the exact edit; `--execute` applies it. | |
| H3 `PASS-STALE-CANARY` — workforce's own residue, found by sweeping for it | 147–180 | A tier canary **workforce itself wrote**, whose fact is already measured. | |
| H3 `PASS-MARKER-GRAMMAR` | 181–201 | Every reader of a shared marker grammar must **accept the same blocks**. | |
| H3 `PASS-DEAD-SCRIPT` | 202–223 | manifest()` emits `script:` tokens and never stats one, so a `SKILL.md` naming a deleted script produces the same token on both sides of the T7b diff and the **blocking** reduction gate passes clean. | |
| H2 The apply mechanism | 224–254 | wf-apply --root <tree>` — **display by default, `--execute` is the consent.** Display prints the exact edit by path so it is read before it happens, the same shape `hooks.md` already applies to every write it makes. | |
| H2 The ratchet — improvement across runs, without a count | 255–286 | wf-ratchet --root <tree>` compares this run's findings to `.claude/workforce/pass-baseline.md` and exits `1` on a regression. | |
| H2 Adding a pass | 287–304 | Four artifacts, in one change. | |

#### `workforce/references/personas.md` (95 lines)

Purpose: Agent identity comes **only** from the `name:` frontmatter field.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Personas and Names | 1–95 | Agent identity comes **only** from the `name:` frontmatter field. | |
| H2 Names: collisions are silent, and that is the whole problem | 5–39 | Agent identity comes **only** from the `name:` frontmatter field. | |
| H2 Personas: a stated point of view, not decoration | 40–62 | Every employee gets a persona. | |
| H2 Uniqueness of personas | 63–73 | Each persona is used exactly once across the whole org.** Two employees with the same stance are two draws from the same distribution — and when they are used as a panel, agreement between them means nothing. | |
| H2 Panels | 74–95 | Where the audit needs judgment it convenes a panel rather than asking the user. | |

#### `workforce/references/personnel-templates.md` (557 lines)

Purpose: The layout is flat — one file per record, no subdirectories.** `ledger` and the index regeneration both enumerate the flat directory (§ line below, and `INV-LEDGER`), and the live tree is flat.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Personnel Record Templates | 1–557 | The layout is flat — one file per record, no subdirectories.** `ledger` and the index regeneration both enumerate the flat directory (§ line below, and `INV-LEDGER`), and the live tree is flat. | |
| H2 `personnel-ledger` — the skill that holds these records | 43–107 | This section exists because the name appeared in exactly one place in the whole distribution — Step 0.3's companion list — and nothing defined, templated, or created it.** A run following that gate literally had to install a skill it had … | |
| H3 What makes this better than the ledger it replaces | 89–107 | Not a rename. | |
| H2 EMP | 108–175 | (heading only) | |
| H1 EMP-<employee-name> [fenced] | 111–171 | > **"<the user's own words that created this role, verbatim — the ask `/org` clause 10(b) handed to > `hire`, or the request the user typed. | |
| H2 Originating Ask [fenced] | 125–145 | > **"<the user's own words that created this role, verbatim — the ask `/org` clause 10(b) handed to > `hire`, or the request the user typed. | |
| H2 Job Description [fenced] | 146–149 | <One paragraph. | |
| H2 Frontmatter of Record [fenced] | 150–156 | (heading only) | |
| H2 Release Record [fenced] | 157–163 | Cold-executor probe: PASS — `work/<run-id>/probe-<name>[_<n>]/OUTPUT.md`, YYYY-MM-DD - Executor: fresh isolated context, no project history - Tier canary at release: PASS — `work/<run-id>/canary.md` - **Not verified by probe:** model pin … | |
| H2 Performance History [fenced] | 164–166 | (heading only) | |
| H2 Amendment History [fenced] | 167–169 | (heading only) | |
| H2 Improvements Submitted [fenced] | 170–171 | (heading only) | |
| H2 PERF — the document is the default subject | 176–217 | If the responsible lines cannot be located, attribution is DOCUMENT by omission** — the handbook did not cover the case. | |
| H1 PERF-<slug>              # or PERF-YYYY-MM-DD-<slug> to disambiguate a recurring subject [fenced] | 179–210 | <The handbook's own output contract, quoted verbatim.> | |
| H2 What Was Expected [fenced] | 187–189 | <The handbook's own output contract, quoted verbatim.> | |
| H2 What Was Produced [fenced] | 190–192 | <Factual. | |
| H2 The Instruction That Produced It [fenced] | 193–195 | > <Verbatim quote of the lines the employee followed.> | |
| H2 Why That Instruction Permitted This Outcome [fenced] | 196–198 | <REQUIRED, and must be about the text. | |
| H2 Attribution Determination [fenced] | 199–205 | [ ] The text permits the observed outcome → DOCUMENT - [ ] The text forbids it and it happened anyway, forbidding line quoted verbatim below, containing a literal STOP/NEVER/MUST NOT, a second reviewer concurring, AND an AMD filed anyway → … | |
| H2 Amendment [fenced] | 206–210 | AMD: <id> · Detected → amended: <N> min - No amendment is valid for EXACTLY ONE reason: "rare/random — escalated to General Operating Principles § <n>", an entry in the shape `procedures/principles.md` § Entry shape sets. | |
| H2 DEF — a question is a bug report against the text | 218–302 | That last clause is the doctrine in one mechanical rule: **you may only blame the reader if you can point at the sentence. | |
| H1 DEF-<slug>               # or DEF-YYYY-MM-DD-<slug> to disambiguate a recurring subject [fenced] | 221–247 | > <Exactly what was asked. | |
| H2 The Question, Verbatim [fenced] | 228–230 | > <Exactly what was asked. | |
| H2 What the Text Currently Says [fenced] | 231–233 | > <Verbatim quote of the ambiguous passage.> | |
| H2 Which Reading Did the Employee Default To [fenced] | 234–236 | <If it proceeded on a guess, name the guess and its consequence.> | |
| H2 Disposition [fenced] | 237–247 | [ ] AMEND — genuinely ambiguous → AMD (default) - [ ] PRINCIPLE — rare/random; writing a procedure would be bloat. | |
| H3 `Class fix:` is mandatory, and it is the field that stops this repeating | 263–302 | A DEF is written at the exact moment someone is fixing an instance.** That is why the question belongs here and nowhere else: it is asked while the author is holding the defect, not remembered afterwards. | |
| H2 AMD — dual key | 303–351 | The five-minute target and the dual key genuinely conflict**, and the design resolves it rather than pretending: | |
| H1 AMD-<slug>               # or AMD-YYYY-MM-DD-<slug> to disambiguate a recurring subject; [fenced] | 306–337 | Both REQUIRED. | |
| H2 Dual-Key Sign-Off [fenced] | 315–322 | Both REQUIRED. | |
| H2 Change [fenced] | 323–326 | (heading only) | |
| H3 Before (verbatim) [fenced] | 324–324 | (heading only) | |
| H3 After (verbatim) [fenced] | 325–326 | (heading only) | |
| H2 Region Ownership [fenced] | 327–331 | [ ] `origin: workforce \| modifiable: true` — may be rewritten - [ ] unmarked hand-authored — append-only, the human's key required (`amend.md` Step 4) - [ ] `origin: user \| immutable: true` — **REFUSE. | |
| H2 Re-Release Gate (MANDATORY after any amendment) [fenced] | 332–335 | Cold-executor probe re-run: PASS/FAIL — <path> **An amended handbook is an unreleased handbook until it re-passes. | |
| H2 Latency [fenced] | 336–337 | Detected HH:MM → applied HH:MM = <N> min | |
| H2 RFI | 352–364 | Deliberately lightweight — a heavyweight record would kill the quota. | |
| H2 ORG — structural decision | 365–421 | The producer for the nine consumers that file one — `hire`, `retire`, `promote`, `transfer`, `reconcile` (a merge), `defect`/`principles` (a principle promoted into a handbook on its third firing), and `handbook`/`staging` (a split … | |
| H1 ORG-<slug> [fenced] | 375–413 | <One paragraph: the org shape before and after — a role added or removed, a tier changed, two roles merged, a principle promoted into a handbook and removed from the principles. | |
| H2 The Decision [fenced] | 383–388 | <One paragraph: the org shape before and after — a role added or removed, a tier changed, two roles merged, a principle promoted into a handbook and removed from the principles. | |
| H2 Why [fenced] | 389–392 | <The structural rationale. | |
| H2 Ratification [fenced] | 393–404 | A merge, a removal, or any `ORG-WIDE` change requires **the human as KEY 2** — a conflict is not consent (`reconcile.md`). | |
| H2 Application [fenced] | 405–409 | <split-proposal only, written by `procedures/split.md` Steps 4 to 6:> | |
| H2 Chart & Index [fenced] | 410–413 | [ ] `org index` regenerated - [ ] `org embed` refreshed the affected handbooks' chain-of-command blocks - [ ] every affected `EMP` file updated in the SAME change | |
| H2 The project family — DEC / INC / PAT / FLW | 422–439 | These four are about the project, not the org** (`procedures/ledger.md` § Two families, one ledger). | |
| H2 DEC | 440–463 | (heading only) | |
| H1 DEC-<slug> [fenced] | 443–461 | > <the user's own words where they said it, verbatim> | |
| H2 What Was Decided [fenced] | 451–453 | > <the user's own words where they said it, verbatim> | |
| H2 Why [fenced] | 454–456 | <the reason given at the time, or `(not stated)`> | |
| H2 What It Rules Out [fenced] | 457–459 | <the alternatives the decision closes off, or `(none stated)`> | |
| H2 Evidence [fenced] | 460–461 | > <verbatim quote from the turn or file that settles it, or `(not stated)`> | |
| H2 INC | 464–487 | (heading only) | |
| H1 INC-<slug> [fenced] | 467–485 | <factual account of what went wrong> | |
| H2 What Happened [fenced] | 475–477 | <factual account of what went wrong> | |
| H2 Cause [fenced] | 478–480 | <the cause as understood, or `(not established)`> | |
| H2 What Changed [fenced] | 481–483 | <what the incident changed — a fix, a rule, a record, or `(nothing yet)`> | |
| H2 Evidence [fenced] | 484–485 | > <verbatim quote from the turn or file that settles it, or `(not stated)`> | |
| H2 PAT | 488–511 | (heading only) | |
| H1 PAT-<slug> [fenced] | 491–509 | <the way this project does the thing, stated so it can be repeated> | |
| H2 The Pattern [fenced] | 499–501 | <the way this project does the thing, stated so it can be repeated> | |
| H2 When It Applies [fenced] | 502–504 | <the conditions under which this is the right move> | |
| H2 When It Does Not [fenced] | 505–507 | <the conditions under which it is the wrong move — the half that keeps it honest> | |
| H2 Evidence [fenced] | 508–509 | > <verbatim quote from the turn or file that settles it, or `(not stated)`> | |
| H2 FLW | 512–537 | (heading only) | |
| H1 FLW-<slug> [fenced] | 515–533 | <how the thing moves end to end, in order> | |
| H2 The Steps [fenced] | 523–525 | <how the thing moves end to end, in order> | |
| H2 The Seams [fenced] | 526–528 | <where it hands off, and what can be dropped at each seam> | |
| H2 Who Owns Each [fenced] | 529–531 | <the owner of each step or seam, so a gap has a name> | |
| H2 Evidence [fenced] | 532–533 | > <verbatim quote from the turn or file that settles it, or `(not stated)`> | |
| H2 index.md | 538–557 | By Department / By Employee / By Status / Statistics, in claude-enforcer's awareness-ledger shape so `ledger` reuses the proven index-scan-then-read triage. | |

#### `workforce/references/platform.md` (801 lines)

Purpose: Six files cite this section by name (`§ header`, `§ TIER-LIMIT`, `§ MEASURED-ON`) and it had **no heading**, so none of those citations resolved to anything.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Platform Facts | 1–801 | Six files cite this section by name (`§ header`, `§ TIER-LIMIT`, `§ MEASURED-ON`) and it had **no heading**, so none of those citations resolved to anything. | |
| H2 Header — the constants, stated once | 5–42 | Six files cite this section by name (`§ header`, `§ TIER-LIMIT`, `§ MEASURED-ON`) and it had **no heading**, so none of those citations resolved to anything. | |
| H2 MEASURED — confirmed on this host | 43–672 | A MEASURED FACT CARRIES THE CONDITIONS IT WAS MEASURED UNDER, AND MAY NOT BE APPLIED OUTSIDE THEM.** `MEASURED` says an observation was made; it does not say the observation generalises. | |
| H3 Fact 1 — Delegation bottoms out three layers below main ✅ | 85–103 | Evidence: `measurements/2026-07-29-depth.md` (2026-07-29). | |
| H3 Fact 2 — Background subagents DO receive the `Agent` tool ❌ (documentation says otherwise) | 104–121 | Evidence: `measurements/2026-07-29-background.md` (2026-07-29). | |
| H3 Fact 2b — entry depth does not cap an IC ✅ MEASURED | 122–136 | Depth alone does not cap an IC. | |
| H3 Fact 2c — `disallowedTools` overrides `tools:` ✅ MEASURED | 137–158 | Because entry depth cannot be relied on, every IC handbook carries `disallowedTools: Agent`, and the lint check that asserts it is **blocking**. | |
| H3 Fact 2d — a NAMED TEAMMATE spawn ignores `tools:` and `disallowedTools:` ✅ MEASURED | 159–216 | This is the condition on fact 2c, and it was not known when 2c was promoted. | |
| H3 Fact 3 — Agents and skills register on a DELAY, not on restart ✅ CORRECTED | 217–295 | This row was wrong twice before being measured properly. | |
| H3 Fact 4 — Observed tool grants diverge from the documented lists, in both directions ✅ | 296–372 | On this host, both foreground and background subagents received the same loaded set — `Agent, Artifact, Bash, Edit, Read, Skill, ToolSearch, Write` — with ~150 more names *deferred* behind `ToolSearch`. | |
| H3 Fact 4b — an explicit `tools:` list is exact, not a filter ✅ MEASURED | 373–389 | Evidence: `measurements/2026-07-29-ceiling.md` (2026-07-29), observed while measuring fact 2c. | |
| H3 Fact 13 — server-level MCP grants resolve, and `ToolSearch` makes them *worse* ✅ MEASURED | 390–425 | Evidence: `measurements/2026-07-29-mcp-grant.md` (2026-07-29). | |
| H3 Fact 13b — a grant for an ABSENT MCP server is dropped SILENTLY ✅ MEASURED | 426–450 | Evidence: `measurements/2026-08-03-mcp-absent-server.md` (2026-08-03, Claude Code 2.1.221). | |
| H3 Fact 21 — real run-length and peak context: subagents are not uniformly short, main sessions run past a 200k window ✅ MEASURED | 451–474 | Evidence: `measurements/2026-08-19-agent-run-length-context.md` (2026-08-19, Claude Code 2.1.233). | |
| H3 Fact 23 — a RUNNING agent's context size and wall time are readable live, from disk ✅ MEASURED | 475–505 | Evidence: `measurements/2026-09-07-live-agent-telemetry.md` (2026-09-07, Claude Code 2.1.263). | |
| H3 Fact 23b — `CLAUDE_CODE_SESSION_ID` names the store exactly, and an agent can identify itself ✅ MEASURED | 506–540 | Evidence: same file. | |
| H3 Fact 23c — `CLAUDE_EFFORT` reports the applied effort rung ✅ MEASURED (one reading) | 541–549 | Evidence: same file. | |
| H3 Fact 24 — `claude -p --agents <json>` definitions are spawnable by type, honor `disallowedTools` and `model`, and write no agent file ✅ MEASURED | 550–580 | Evidence: `measurements/2026-09-15-agents-flag-canary.md` (2026-09-15, Claude Code 2.1.268). | |
| H3 Fact 25 — a subagent's `Write` to a report-named Markdown file is refused ✅ MEASURED (read from the binary) | 581–608 | Measured 2026-09-15 on Claude Code 2.1.268, by reading the shipped CLI** (`~/.local/share/mise/installs/claude/2.1.268/claude`). | |
| H3 Fact 27 — `env.TZ` in a settings file sets the zone Claude Code shows its own times in ✅ MEASURED | 609–628 | Measured 2026-10-20 on Claude Code 2.1.302**, Linux, system zone US/Pacific. | |
| H3 Fact 28 — a `PostToolUse` `systemMessage` is recorded but not shown on the screen ✅ MEASURED | 629–656 | Measured 2026-10-29 on Claude Code 2.1.312** (`~/.claude/sessions/*.json` `version`), Linux, two interactive main sessions on this host. | |
| H3 Fact 29 — default mode denies the update command, and an exact `Bash(...)` rule allows it ✅ MEASURED | 657–672 | Measured 2026-10-30 on Claude Code 2.1.314**, Linux, `claude -p --settings <file>`, main session. | |
| H2 DOCUMENTED — not yet measured. Do not build blocking checks on these. | 673–713 | Facts 14–17 were researched together on 2026-08-03** for the settings review, and they are the reason that review **reports rather than blocks**. | |
| H2 Derived constants — stated ONCE, here | 714–743 | The numbers in the header block are the **single source of truth**. | |
| H3 The three declared exceptions | 730–743 | Each is unavoidable, and each is *declared* so it can be swept deliberately rather than discovered: | |
| H2 Staleness — what happens on upgrade | 744–788 | verify` compares `MEASURED-ON` against the running `claude --version`. | |
| H3 Two levels of measurement — shipped, and local | 758–781 | This file is a distribution channel for harness knowledge.** It ships with the release, carrying the maintainer's measurements and their version stamp. | |
| H3 Why `update` is safe to run often | 782–788 | update` is a **clean full replacement** of the skill directory, not a merge. | |
| H2 Adding a fact | 789–801 | Measure first.** Write a canary that reports what it *observes*, never what it expects. | |

#### `workforce/references/principles-history.md` (44 lines)

Purpose: an older constitution into the `WF-PRINCIPLES` region (`templates.md` § `operating-principles`).

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Shipped operating principles — a digest of every item text a release has shipped | 1–44 | wf-companion` reads this file to tell workforce's own principle items from a project's when it moves an older constitution into the `WF-PRINCIPLES` region (`templates.md` § `operating-principles`). | |

#### `workforce/references/principles.md` (169 lines)

Purpose: violated by well-intentioned changes, and records what each one is defending against.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Principles | 1–169 | SKILL.md` states its principles in a paragraph each. | |
| H2 1. Measure, don't assume | 10–30 | Documentation is a hypothesis. | |
| H2 2. Detection where prevention is impossible — and say so | 31–49 | are ignored inside subagent definitions, and `permissions.deny` has no "agent X may not spawn agent Y" axis. | |
| H2 3. Build for the next model | 50–75 | accumulating. | |
| H2 4. Resolve from the documents before you escalate | 76–112 | do is resolved by reading the authoritative sources — your own handbook, the relevant peer's handbook, the org chart, the referenced doctrine — before you stop. | |
| H2 5. What a record keeps | 113–154 | Every file an employee preloads is paid for on every spawn, so what a record holds decides what the whole org pays. | |
| H3 Keep what does the next job | 118–125 | in its home record, and the decision as one line with a pointer to its source. | |
| H3 One home per entity | 126–131 | other file names it by id. | |
| H3 Trim by form | 132–154 | is true and changes what an agent does next time, in any setting; when it is refined, it is rewritten in place. | |
| H2 The two failure modes this project cares about most | 155–169 | Everything above reduces to avoiding these: | |

#### `workforce/references/prior-art.md` (132 lines)

Purpose: The step that runs **before** `hire` decides anything.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Prior Art — search the user's own work before authoring a capability | 1–132 | The step that runs **before** `hire` decides anything. | |
| H2 Why this is not covered by anything already here | 21–32 | org-design.md` § Evidence, ranked reads the target project. | |
| H2 Deriving the search set | 33–62 | Mechanically, and never by invention** (Core Principle 5). | |
| H2 The three outcomes | 63–83 | NONE` is a measurement and it is reported with its denominator** — `prior art: searched 7 sibling project(s), no match`. | |
| H2 What a `PORT` obliges | 84–104 | A port is not a copy. | |
| H2 What this step must never do | 105–122 | Never read a sibling's data.** The search reads skill *definitions* — `SKILL.md` frontmatter and headings. | |
| H2 Where this is called from | 123–132 | Both doors an employee comes through, because a rule on one path only is the defect Core Principle 7c names: | |

#### `workforce/references/procedure-for-procedures.md` (442 lines)

Purpose: Carpenter's master document: the one procedure that defines the shape of all the others, including itself.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Procedure for Procedures — how every handbook is authored | 1–442 | Carpenter's master document: the one procedure that defines the shape of all the others, including itself. | |
| H2 File shape | 16–51 | A handbook is one file at `${CLAUDE_PROJECT_DIR}/.claude/agents/<name>.md`: | |
| H2 Directives | 52–94 | The user's own words bind the employee, and the employee has to be able to reach them. | |
| H2 Directives [fenced] | 72–76 | These bind you and outrank every step below. | |
| H2 The rules | 95–198 | 1. | |
| H2 Machine-owned vs. hand-authored regions | 199–214 | text has the strongest claim to user origin and is **append-only**, except that a split's narrowing removes an unmarked section the user's ratified shape table names: the ratification is the human key (`procedures/split.md` Step 5). | |
| H2 Release | 215–226 | A handbook is not released when it is written. | |
| H2 Authoring checklist | 227–442 | Sections present, in order, per the table. | |
| H3 The handbook length ceiling | 251–419 | 172 lines**, and this is the only place the number is written. | |
| H3 Description bytes — reported, never capped | 420–435 | Every registered employee's `description:` sits in the model's context on **every turn of every session**, whether or not that employee is ever dispatched to. | |
| H3 Total instruction volume | 436–442 | Sum of handbook bytes, per department. | |

#### `workforce/references/procedures/amend.md` (232 lines)

Purpose: The only path by which a handbook's text or a data skill's schema changes.** Strict execution and instant amendment are one invariant: an employee never works around its handbook, and a wrong handbook changes immediately.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 amend — change a handbook or a data skill, with two keys | 1–232 | The only path by which a handbook's text or a data skill's schema changes.** Strict execution and instant amendment are one invariant: an employee never works around its handbook, and a wrong handbook changes immediately. | |
| H2 Step 1 — Establish the trigger | 19–39 | Every amendment cites one: a `PERF`, a `DEF`, an `RFI`, an ablation result, an audit finding, or an `ORG` record for a split's narrowing or its revert (`procedures/split.md`). | |
| H2 Step 2 — Classify the region | 40–60 | An amendment whose edit span intersects an immutable block downgrades to FLAG-ONLY regardless of what else it would have done. | |
| H2 Step 3 — Determine blast radius | 61–64 | LOCAL` (one handbook) · `DEPARTMENT` · `ORG-WIDE`. | |
| H2 Step 4 — Collect both keys | 65–91 | Both required. | |
| H3 The five-minute target and the dual key genuinely conflict | 76–91 | Carpenter wants amendment in minutes. | |
| H2 Step 5 — Write the change | 92–107 | Before and after, **verbatim**, in the `AMD`, named as `personnel-templates.md` § AMD states: inside an audit unit, `AMD-YYYY-MM-DD-<slug>-<unit-label>`. | |
| H2 Step 6 — Re-release | 108–153 | An amended handbook is an unreleased handbook until it re-passes its probe.** Inside `audit`, every Lead unit that writes a handbook runs this step itself and dispatches its own re-probe: a DEF unit, a Step 6b repair, a Step 6-K unit and a … | |
| H2 Step 7 — Record | 154–175 | Step 7 never runs after a FAIL.** It runs in the unit whose re-probe passes. | |
| H2 The second reader — did the rule land with its enforcement? | 176–209 | Before closing, dispatch `wf-doctrine-auditor`** (`workforce/agents/doctrine-auditor/AGENT.md`, read in full and passed as its body) against the amended span. | |
| H2 Promote — owner-approved vision accumulates, it does not evaporate | 210–223 | When a run produces a rubric, spec, or acceptance-criteria set that the OWNER APPROVES, it does not stay in the throwaway `.claude/workforce/work/<run-id>/` where the next run starts blank.** PROMOTE it: move it into the role's bound … | |
| H2 What never happens here | 224–232 | A workaround.** If the proposed resolution lives outside the handbook — "the employee will handle it differently next time", "we'll remember to check that" — STOP. | |

#### `workforce/references/procedures/audit.md` (408 lines)

Purpose: The main entry point.** Surveys the project, decides what becomes an employee, builds the org, and executes its own recommendations.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — survey the project and build its company | 1–408 | The main entry point.** Surveys the project, decides what becomes an employee, builds the org, and executes its own recommendations. | |
| H2 The fast path | 30–74 | Run `"$WF/bin/wf-due" --root <root>` before anything else.** `NO AUDIT NEEDED`: report that line and stop, with nothing written. | |
| H2 Who runs what | 75–177 | The main session runs this procedure, Steps 0 through 7, and never hands the run to an agent.** It asks the setup questions, which reach the user only from the main session. | |
| H2 The step order | 178–263 | Steps 3 and 3a run in BROWNFIELD only; a CHARTER-FIRST or GREENFIELD run skips them (`audit/step-1-survey.md`, Step 1a). | |
| H2 The step files | 264–300 | (heading only) | |
| H2 Handing a unit to a Lead — the order carries the step's file | 301–408 | A Lead handed a unit of this audit (§ Who runs what says which) reads the file of the step that owes the unit, `procedures/amend.md`, this section and `staging.md` § Phase B, and nothing else of this procedure or of `audit-setup.md`.** The … | |

#### `workforce/references/procedures/audit/modes.md` (51 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — `--quick` and `--review` | 1–51 | Part of `/workforce audit`. | |
| H2 Contract | 5–20 | its run directory is in the session scratchpad (§ `--review`). - **Waits for:** Steps 0 through 0.9, as every run does. - **Runs beside it:** what the steps it runs dispatch. - **Asks the user:** `--quick` renders no question … | |
| H2 `--quick` | 21–28 | Frontmatter validity, chart-vs-disk drift, budget arithmetic, restated-constant scan. | |
| H2 `--review` — report, then offer to apply | 29–51 | --review` writes nothing. | |

#### `workforce/references/procedures/audit/step-0-setup-gates.md` (68 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Steps 0 through 0.9: the setup gates | 1–68 | Part of `/workforce audit`. | |
| H2 Contract | 5–22 | 0.01), the backup (0.2), absent companions (0.3), the budget answers and the `audit-disclaimer` marker in `org-config.md` (0, 0.4), and the settings grants and repairs (0.8). | |
| H2 Steps 0 through 0.9 — the setup gates | 23–68 | Specified in `references/audit-setup.md`, not here.** Backup (automatic), companion skills (automatic), consent and the backup (questions 1 and 2), the **settings preflight (Step 0.05)** — which runs right after the backup and before every … | |

#### `workforce/references/procedures/audit/step-1-survey.md` (228 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 1: survey the project, and Step 1a: the mode fork | 1–228 | Part of `/workforce audit`. | |
| H2 Contract | 5–32 | test tooling, git history, the README and docs, `.claude/skills/*/SKILL.md`, `.claude/agents/**/*.md`, any chart and personnel ledger, `.censusignore`, `deferred.md`, and the recruiting dossiers under `.claude/workforce/recruiting/`. | |
| H2 Step 1 — Survey the project | 33–165 | SKILL.md` § Self-Exclusion Rule declares `dev` the only escape, and until 2026-08-05 no procedure implemented it.** This file mentioned neither `dev` nor self-exclusion; `intent-router.md` only said never to synthesize the token. | |
| H3 `dev` mode — what it includes, and what it never does | 35–57 | SKILL.md` § Self-Exclusion Rule declares `dev` the only escape, and until 2026-08-05 no procedure implemented it.** This file mentioned neither `dev` nor self-exclusion; `intent-router.md` only said never to synthesize the token. | |
| H3 A declared test corpus is excluded, and the exclusion is counted | 58–144 | A repository's own test fixtures are not project content.** MEASURED 2026-08-05 on this project: both reported "unpaired markers (sweep hazards)" were corpora **built to be malformed** so the census could detect malformation, and **half** … | |
| H3 Work that needs nothing a later step produces is dispatched here | 145–165 | Work that reads only what exists before Step 1 is dispatched right after the survey's Gather list completes, and runs beside Steps 1a through 5.** The main session dispatches each item as a plain subagent that writes only its own file … | |
| H2 Step 1a — Mode fork | 166–228 | A new directory, Claude Code opened, `audit` run. | |
| H3 CHARTER-FIRST — a brand-new project | 174–228 | A new directory, Claude Code opened, `audit` run. | |

#### `workforce/references/procedures/audit/step-1b-census.md` (200 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 1b: the registry census | 1–200 | Part of `/workforce audit`. | |
| H2 Contract | 5–23 | under `.claude/skills/**`, the `hooks` of both settings scopes, `CLAUDE.md`, and `.claude/workforce/pass-baseline.md`. | |
| H2 Step 1b — Registry census: agents and hooks (before anything is staged) | 24–200 | Run the census; do not perform it by hand. | |

#### `workforce/references/procedures/audit/step-1c-objective.md` (79 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 1c: draft the Strategic Objective | 1–79 | Part of `/workforce audit`. | |
| H2 Contract | 5–20 | evidence: the README and docs first, then the manifests, the repository shape and the history. | |
| H2 Step 1c — Draft the Strategic Objective while it is still the template's placeholder | 21–79 | Fires on every audit whose `operating-principles` § Strategic Objective is still the placeholder** — after the survey has the evidence and before any design panel, probe, or handbook reads it. | |

#### `workforce/references/procedures/audit/step-2-design.md` (143 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 2: design the org | 1–143 | Part of `/workforce audit`. | |
| H2 Contract | 5–23 | headcount-skeptic`, premortem analyst) as plain subagents and writes each `.spawn` edge just before the spawn. - **Reads:** all of Step 1's evidence, Step 1b's census, `references/org-design.md`, `org-config.md`, `org-config.template.md` § … | |
| H2 Step 2 — Design the org (panel) — both modes | 24–143 | Full method: `references/org-design.md`. | |
| H3 When the evidence exceeds the cap — the evidence wins, loudly | 35–143 | A real project can present five or six domains that each pass the three-pronged test. | |

#### `workforce/references/procedures/audit/step-3-dispositions.md` (273 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Steps 3, 3a and 3b: dispositions, the Conversion Department, datasets and connections | 1–273 | Part of `/workforce audit`. | |
| H2 Contract | 5–26 | three roles (`content-classifier`, `provenance-analyst`, `conversion-auditor`) as plain subagents and writes each `.spawn` edge just before the spawn. - **Reads:** every skill, `conversion-taxonomy.md`, `conversion-department.md`, Step … | |
| H2 Step 3 — Dispositions (panel) — BROWNFIELD ONLY | 27–157 | Skipped entirely in greenfield: there is nothing to classify, and that is not a finding. | |
| H1 Dispositions — <project>, audit <run-id>, <date> [fenced] | 76–85 | 45 skills · 2 ORCHESTRATOR · 41 RETAIN · 1 SPLIT · 1 PROMOTE · 0 CHARTER · 0 ADOPT Sum 45 of 45. ✓ | |
| H3 Step 3a — Convene the Conversion Department | 127–157 | Dispositions above decide what each *skill* becomes. | |
| H2 Step 3b — Datasets and connections | 158–273 | Two censuses that decide what the org can actually reach. | |
| H3 Datasets — enumerate, then classify by exclusion | 163–254 | Every persistent-state file gets a **data skill** and exactly one owner (`data-skills.md`) — **except two classes the census already flags and nothing was reading. | |
| H3 Connections | 255–273 | Enumerate the MCP servers and connectors the host **actually has configured**, and write the list into `org-config.md` — **or, under `--review`, print it and write nothing. | |

#### `workforce/references/procedures/audit/step-4-chain-of-command.md` (189 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 4: chain of command and Records Owners | 1–189 | Part of `/workforce audit`. | |
| H2 Contract | 5–20 | references/evaluators.md`, the installed evaluator catalogs, and the shipped Core skill source. - **Writes:** the tiers, `reports-to` edges, spawn budgets, Records Owners and evaluator wiring into the design the Step 5 authors receive; and … | |
| H2 Step 4 — Chain of command and Records Owners | 21–189 | Assign tiers, `reports-to`, spawn budgets, and exactly one Records Owner per retained playbook and per data skill. | |

#### `workforce/references/procedures/audit/step-4b-canary.md` (51 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 4b: the tier canary | 1–51 | Part of `/workforce audit`. | |
| H2 Contract | 5–18 | (`staging.md` § Phase C). - **Reads:** Step 0.6's record check and `platform-local.md`. - **Writes:** `.claude/workforce/platform-local.md` on `PASS` (`--execute`), and the `INV-CANARY` reading for the chart header. | |
| H2 Step 4b — Tier canary (the last step before anything is registered) | 19–51 | Run `staging.md` § Phase C now — after the org is designed, before a single handbook is authored or registered. | |

#### `workforce/references/procedures/audit/step-5-author.md` (139 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 5: ratify, then author | 1–139 | Part of `/workforce audit`. | |
| H2 Contract | 5–30 | handbook.md` under `hire.md` § Transaction Order, and one cold-read probe per handbook, in waves. - **Reads:** the design from Steps 2 through 4, Step 4b's canary verdict, `hire.md`, `handbook.md`, and `staging.md` § Phase B. - **Writes:** … | |
| H2 Step 5 — Ratify, then author | 31–139 | No ratification question.** The panel designs the org from evidence, and the audit builds it. | |
| H3 The dispatch brief states WHEN registration happens, and what the author may not touch | 46–139 | BLOCKING — every authoring brief carries these three lines verbatim.** Reported 2026-08-05, and the attribution was the brief rather than the agent: | |

#### `workforce/references/procedures/audit/step-5-iface.md` (60 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 5-IFACE: backfill `## Interface` on reduced skills | 1–60 | Part of `/workforce audit`. | |
| H2 Contract | 5–17 | each reduced skill's `SKILL.md`. - **Writes:** `## Interface` in each backfill-due skill (`wf-remainder --interface-only`). - **Waits for:** Step 5d. - **Runs beside it:** Step 1's early dispatches. - **Asks the user:** nothing. - **Owes … | |
| H2 Step 5-IFACE — backfill `## Interface` on skills reduced before the producer existed | 18–60 | On a re-audit this is what reaches the skills already reduced.** Step 5c/5d's in-run clause governs unchanged: healed in this same run, never deferred, never handed back as an optional refinement. | |

#### `workforce/references/procedures/audit/step-5-stamp.md` (319 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 5-STAMP: restamp what Step 5 amended | 1–319 | Part of `/workforce audit`. | |
| H2 Contract | 5–162 | ledger, `.claude/workforce/work/<run-id>` as the authority, and the run's Step 0.2 archive under `.claude-backups/` (Settled here). - **Writes:** the `passages:` line of each handbook Step 5d refreshed (`wf-passages --record`), contract … | |
| H2 Step 5-STAMP — restamp what Step 5 amended, before Step 6 begins | 163–319 | BLOCKING, and it runs once for the whole of Step 5** — not per handbook, because 5c, 5d, 5e and 5h each amend, and any one of them alone leaves the org in this state. | |

#### `workforce/references/procedures/audit/step-5c-recruit-remediate.md` (128 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 5c: recruit-remediate | 1–128 | Part of `/workforce audit`. | |
| H2 Contract | 5–42 | a unit (`procedures/audit.md` § Handing a unit to a Lead). | |
| H2 Step 5c — Recruit-remediate: refresh existing bars, staff missing roles | 43–128 | On a re-audit of an existing org, this heals the disease directly — it does not only build new orgs.** A detector ships with its fix (`SKILL.md` § Directives): the recruiter is the detector, and the remediation is the fix, run **in this … | |

#### `workforce/references/procedures/audit/step-5d-doctrine-refresh.md` (339 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 5d: doctrine-refresh | 1–339 | Part of `/workforce audit`. | |
| H2 Contract | 5–39 | wf-changes --from <chart stamp> --heal-only`, each governed handbook's ORG-RECORD stamp, `handbook-templates.md`, `evaluators.md`, and `wf-conform`'s rows (`INV-CATREAD`, `design direction:`, the catalog-pin rows). - **Writes:** governed … | |
| H2 Step 5d — Doctrine-refresh: bring existing handbooks up to the installed contract | 40–339 | On a re-audit, this is what makes a shipped contract reach the orgs that already exist.** Employees authored under an earlier release carry that release's contracts, and nothing else re-authors them. | |

#### `workforce/references/procedures/audit/step-5e-sources-seam.md` (58 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 5e: the Sources and seam heal | 1–58 | Part of `/workforce audit`. | |
| H2 Contract | 5–17 | every producing handbook's `## Sources`, `org-design.md`, and `handbook.md` Step 3b. - **Writes:** `## Sources` sections, and the seam wiring for each unowned deletable-content slot. - **Waits for:** Step 5-IFACE, and every outstanding … | |
| H2 Step 5e — Wire the org to its reference material: the Sources + seam heal | 18–58 | On a re-audit this heals an existing org into the Sources + seam shape IN-RUN, never deferred** — this is the 5c/5d heal path applied to reference-wiring, not a parallel mechanism. | |

#### `workforce/references/procedures/audit/step-5f-calibrate.md` (73 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 5f: calibrate the judgment roles | 1–73 | Part of `/workforce audit`. | |
| H2 Contract | 5–22 | .claude/workforce/evals/<employee>.md`, the gate's past reports under `.claude/workforce/work/*/<employee>/`, and the `PERF` records. - **Writes:** seeded eval sets at `.claude/workforce/evals/<employee>.md`, and the `PERF` records filed … | |
| H2 Step 5f — Calibrate the judgment roles: does each gate agree with the principal? | 23–73 | Enumerate the judgment roles.** An employee is one when its `## Role` states a **verdict** rather than an artifact and its `ORG-RECORD` `owns-records` names an **evaluator catalog** (`references/verification.md` § Judgment roles — the … | |

#### `workforce/references/procedures/audit/step-5g-edges.md` (49 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 5g: reconcile the chain of command | 1–49 | Part of `/workforce audit`. | |
| H2 Contract | 5–16 | probe wave (`step-5d-doctrine-refresh.md` item 3). | |
| H2 Step 5g — Reconcile the chain of command, and install the handoff check-in | 17–49 | Two heals, one step, because both are edges the org already has and cannot see.** Step 5c's in-run clause governs unchanged: the detector below ships with its fix, applied in this same run, never handed back as an optional refinement. | |

#### `workforce/references/procedures/audit/step-5h-pre-simplification-heal.md` (119 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 5h: heal an org built under the pre-simplification shape | 1–119 | Part of `/workforce audit`. | |
| H2 Contract | 5–24 | 5d item 3 restamped it; the project's settings files and `.settings-owned.json`; the manifest; `.claude/agents/`; and `.claude/workforce/work/*`. - **Writes:** hook registrations and the output-style selection (through … | |
| H2 Step 5h — Heal an org built under the pre-simplification shape | 25–119 | Fires on every `audit` against a project whose ORG-RECORD `workforce-version:` predates the simplification release.** Absent is not exempt — it is the pre-stamp state and is heal-due by definition, exactly as Step 5d rules it. | |

#### `workforce/references/procedures/audit/step-6-e-evaluator-seed.md` (57 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6-E: seed evaluator additions and refresh the house rules | 1–57 | Part of `/workforce audit`. | |
| H2 Contract | 5–17 | their `CATALOG-ANCHOR.md`. - **Writes:** `WF-ADDITIONS:<tag>` regions and the `additions-seeded` record (`wf-seed --execute`), and the `WF-HOUSE-RULES` region in each `CATALOG-ANCHOR.md` (`wf-catalog --house-rules --execute`). - **Waits … | |
| H2 Step 6-E — Seed evaluator additions and refresh the house rules | 18–57 | The evaluator wiring in Step 4 is a DESIGN decision; **this is where the writes happen**, and until this step existed they did not — the append that carries the evaluator skill's own `skills/<evaluator>/references/additions.md` into an … | |

#### `workforce/references/procedures/audit/step-6-execute.md` (186 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6: execute | 1–186 | Part of `/workforce audit`. | |
| H2 Contract | 5–46 | slots with no file of their own, and the rules every Step 6 slot shares; each other slot has its own file and contract. | |
| H2 Step 6 — Execute | 47–186 | The order of Step 6's slots, and the arrows between them, are in `procedures/audit.md` § The step order. | |
| H3 Why the slots sit where they do | 81–186 | The canary re-attempt sits before `org index` for a reason**: it may restamp every handbook's `Tier ceiling:` line, and that must land *before* `org index`, `org embed`, `wf-claude-md`, and `checksums` read or hash them. | |

#### `workforce/references/procedures/audit/step-6-f-evaluator-retire.md` (115 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6-F: retire the project's evaluator copies | 1–115 | Part of `/workforce audit`. | |
| H2 Contract | 5–24 | project and user scope, and each live reader of a project-only file. - **Writes:** the lifted spans in `CATALOG-ANCHOR.md`, the byte copy under `.claude/workforce/retired/<skill>-<stamp>/`, the removal of each copy's corpus files, and the … | |
| H2 Step 6-F — Retire the project's evaluator copies | 25–115 | The four evaluators ship in the install, and the project's old copies go.** (Five until 2026-11-10; `image-eval` was removed then, so a project's own `image-eval` is not a copy of anything shipped and this step never touches it.) The user … | |

#### `workforce/references/procedures/audit/step-6-g-pin-guard-retired.md` (64 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6-G: remove the retired git pin guard | 1–64 | Part of `/workforce audit`. | |
| H2 Contract | 5–16 | core.hooksPath`, and the removed guard copy, left unstaged. | |
| H2 Step 6-G — RETIRED, and the retirement is now PERFORMED (the git pre-commit pin guard) | 17–64 | This step no longer installs anything, and it is no longer a no-op.** It wired a commit-time pin-and-dependabot guard by registering `core.hooksPath`, and it did that by running `wf-pin-check --install-hook`. | |

#### `workforce/references/procedures/audit/step-6-h-hooks.md` (97 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6-H: wire the shipped hooks | 1–97 | Part of `/workforce audit`. | |
| H2 Contract | 5–39 | present. - **Writes:** hook registrations, the update-command `Bash(...)` rule in `.claude/settings.local.json`, the retired rows its `heal` removes, and `.settings-owned.json`. - **Waits for:** Step 6-E. It runs before Step 6-F. - **Runs … | |
| H2 Step 6-H — Wire the shipped hooks (the heal path) | 40–97 | This step is what makes a shipped mechanism reach a machine that installed before it existed.** The installer wires the default set on a fresh install; nothing reached an install that already existed, so every improvement to the hook set … | |

#### `workforce/references/procedures/audit/step-6-k-memory.md` (70 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6-K: apply the rules kept in Claude memory | 1–70 | Part of `/workforce audit`. | |
| H2 Contract | 5–51 | handbook of an IC that reports to a Lead goes to that Lead as a unit (`procedures/audit.md` § Handing a unit to a Lead), and the Lead runs `amend.md` in full. | |
| H2 Step 6-K — Apply the rules kept in Claude memory (every audit) | 52–70 | The audit runs the `reconcile-memory` skill and carries no logic of its own.** User, 2026-11-26: a rule *"stashed where they can't be accessed by any account"* must be caught *"and applied correctly within the project scope"*, and *"the … | |

#### `workforce/references/procedures/audit/step-6-m-model-pins.md` (71 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6-M: reconcile every model pin to its lane | 1–71 | Part of `/workforce audit`. | |
| H2 Contract | 5–25 | and Step 2's rules. - **Writes:** the `model:` and `effort:` lines that differ, `model-lanes.json`, and, for a lane left `UNRESOLVED`, its `DECIDED` row in `deferred.md` (item 3). - **Waits for:** Step 6-K's slot to finish, as … | |
| H2 Step 6-M — Reconcile every model pin to its lane (every audit) | 26–71 | Runs on every audit, not only when a budget cell changed.** A `model:` line used to move only with a changed cell, and a re-audit offers the recorded value as `(current)`, so a pin no answer reached survived every run. | |

#### `workforce/references/procedures/audit/step-6-s-reduce-and-stage.md` (115 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6: conversions reduce, and Step 6-S: stage the removal set | 1–115 | Part of `/workforce audit`. | |
| H2 Contract | 5–20 | .claude/workforce/directives/`, and each target directory. - **Writes:** each reduced `SKILL.md` (`wf-remainder --apply`, at T7b), the cut and its reason in `dispositions.md`, journal rows (`T2`, `T7s`, `T7c`, `T8`), the extracted spans … | |
| H2 Conversions REDUCE — this is the step, and it runs unasked | 21–74 | Every converted skill is reduced in its own transaction, at T7b, in this run.** Not proposed, not queued, not left for a later pass. | |
| H2 Step 6-S — Stage the removal set (the step the sweep was reading and nobody was writing) | 75–115 | Every target the dispositions decided to remove WHOLE is staged here, in this run, unasked.** That is the superseded generator under `succession: declared`, plus anything else the succession branch dispositioned `removed entirely` … | |

#### `workforce/references/procedures/audit/step-6a-canary-reattempt.md` (54 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6a: the canary re-attempt | 1–54 | Part of `/workforce audit`. | |
| H2 Contract | 5–17 | line. | |
| H2 Step 6a — Canary re-attempt (the step that keeps DEGRADED from leaving the run) | 18–54 | Runs only when Step 4b returned `UNAVAILABLE`.** On `PASS`, `PASS (on record)`, or `FAIL`, the question is already settled and this step is a no-op that prints why. | |

#### `workforce/references/procedures/audit/step-6b-discharge.md` (223 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6b: discharge the queue | 1–223 | Part of `/workforce audit`. | |
| H2 Contract | 5–156 | this file cites: the classification, which rows get an agent, what the agent does, and the fixpoint. | |
| H2 Step 6b — Discharge the queue (before the sweep, because it is what unblocks it) | 157–223 | Run `/workforce discharge --execute` (`references/procedures/discharge.md`) against the queue this run is about to close with.** Every OPEN row is classified into exactly three outcomes — DISCHARGED, DECIDED, or QUEUED — and a refusal that … | |

#### `workforce/references/procedures/audit/step-6c-sweep.md` (211 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6c: the sweep | 1–211 | Part of `/workforce audit`. | |
| H2 Contract | 5–20 | backup state, each `.orig` and its recorded `prior-sha` (checked by `wf-conform`), and the swept-reference scan (`wf-remainder --swept-refs`). - **Writes:** the deletions; the rewrites of dangling references in surviving files (§ After the … | |
| H2 Step 6c — The sweep (the only step that deletes) | 21–211 | A deferred sweep is completed by `/workforce sweep`, not by re-running this command.** When a precondition here refuses — and refusing is the gate working — everything above it succeeded and must not be discarded to retry one step. | |
| H3 After the sweep | 151–211 | Rewrite dangling references — and this is a procedure, not a sentence.** Any surviving skill that named a removed command gets that reference stripped. | |

#### `workforce/references/procedures/audit/step-6d-reap.md` (47 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6d: reap this run's own teammates | 1–47 | Part of `/workforce audit`. | |
| H2 Contract | 5–15 | (heading only) | |
| H2 Step 6d — Reap this run's own teammates (hygiene, NEVER a gate) | 16–47 | Once their results are committed to disk, the run `TaskStop`s the teammates IT spawned this run** — the org-design panel, the handbook authors, and the cold-read probes — so it does not leave a roster of idle-but-addressable agents behind. | |

#### `workforce/references/procedures/audit/step-6p-curate-brief.md` (83 lines)

Purpose: Part of Step 6p (`step-6p-prune.md` § P3).

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6p: the curation reader's brief | 1–83 | Part of Step 6p (`step-6p-prune.md` § P3). | |
| H2 Destinations | 8–28 | The places a kept item can go, in this order. | |
| H2 The template | 29–83 | (heading only) | |

#### `workforce/references/procedures/audit/step-6p-prune.md` (223 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 6p: curate, then prune the run scratch | 1–223 | Part of `/workforce audit`. | |
| H2 Contract | 5–31 | slice of at most 25 findings of one pattern (§ P3), each writing `<run-dir>/prune-<pattern>-<k>/OUTPUT.md` from the brief in `step-6p-curate-brief.md`. - **Reads:** `wf-prune --root <root> --json`, which reads … | |
| H2 Step 6p — Curate, then prune | 32–223 | procedures/org.md` § Retention states the rule: a closed run keeps its one outcome line and the small records other scripts re-read, and its megabytes go. | |
| H3 P1 — Inventory, the whole set | 42–53 | The first prints the inventory, the plan table and the findings by pattern. | |
| H3 P2 — Classify | 54–74 | wf-prune` decides it and its docstring names every reason. | |
| H3 P3 — Curate before anything is deleted: a gate P5 waits on | 75–145 | Nothing of value is lost, and nothing is filed twice.** The script enumerates and tags. | |
| H3 P4 — Budget | 146–155 | wf-context` prints `OVER BUDGET` per spawn and for the project's `CLAUDE.md` against the named ceilings, and `wf-prune` carries each breach as a B8 finding. | |
| H3 P5 — Show, back up once, delete on the yes | 156–200 | P5 renders only after P3's gate has passed: every reader's OUTPUT.md is on disk and read, or its slice is named uncurated. | |
| H3 P6 — Untrack, and print the rewrite | 201–208 | On **untrack**: `"$WF/bin/wf-prune" --root "$ROOT" --untrack-work --execute`. | |
| H3 Re-measure and report | 209–223 | Once the user has answered P5, yes or no, record the sizes that answer leaves: | |

#### `workforce/references/procedures/audit/step-7-close.md` (362 lines)

Purpose: Part of `/workforce audit`.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 audit — Step 7: close | 1–362 | Part of `/workforce audit`. | |
| H2 Contract | 5–40 | (`platform.md` fact 25). - **Reads:** every Run Invariant, `deferred.md`, this run's `.spawn` edges and telemetry, the conversion journal, and `CLAUDE.md`. - **Writes:** under `--review`, nothing: the report goes to the terminal only, and … | |
| H2 Step 7 — Close | 41–362 | A fast-path run's report** (`procedures/audit.md` § The fast path) is `wf-due`'s output before and after, each passage rewritten with its handbook and probe verdict, the `wf-passages --record` lines, and one line naming every step the fast … | |
| H3 BLOCKING — the closing report carries NO "what I did not do" section | 87–225 | A finding that proposes a change IS a deferred row, and it is classified before it is printed.** `INV-CLOSE` classifies rows in the queue; a proposal narrated in the closing report was never a row, so **nothing classified it and no … | |
| H3 The another-repository rows LEAVE — `wf-upstream`, run in the same step that writes them | 226–362 | Every row whose fix lies in this distribution is filed where a workforce maintainer's own session will read it.** Run it immediately after `deferred.md` is written, and print its `INV-UPSTREAM` line (`references/invariants.md` row 45): | |

#### `workforce/references/procedures/backup.md` (143 lines)

Purpose: Low risk (writes only into `.claude-backups/`); executes immediately.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 backup — archive the project before anything destructive | 1–143 | Low risk (writes only into `.claude-backups/`); executes immediately. | |
| H2 Archive tiers, all prefix-disjoint | 12–28 | No rotation glob can ever match another tier's files. | |
| H2 Step 1 — Symlink census (before archiving) | 29–51 | .claude/agents/` is commonly a farm of **symlinks** into skill directories. | |
| H2 Step 2 — Atomic create | 52–78 | Temp → verify → rename. | |
| H2 Step 3 — Verify before trusting | 79–99 | Confirm the archive lists non-empty and includes `CLAUDE.md` and/or `.claude/`. | |
| H2 Step 4 — Restore kit | 100–139 | Refresh `.claude-backups/RESTORE-README.md` and `restore.sh` / `restore.ps1` — host-generated, never shipped, so the baseline restores **even after workforce is uninstalled**. | |
| H3 Refreshing a kit another generator wrote | 113–139 | .claude-backups/` is shared. | |
| H2 Step 5 — Rotate, only after verification | 140–143 | Keep the newest 3 of the matching prefix. | |

#### `workforce/references/procedures/checksums.md` (259 lines)

Purpose: Low risk; executes immediately.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 checksums — integrity stamps for immutable blocks | 1–259 | Low risk; executes immediately. | |
| H2 The inherited lesson — read this before writing a generator | 10–34 | claude-enforcer's `INC-2026-07-29-sidecar-format-mismatch`: a checksum generator wrote rows its own parser could not read. | |
| H2 The row grammar — canonical, and the one thing this file did not state | 35–132 | One row per distinct block TEXT in a file, keyed by its content. | |
| H2 What is stamped | 133–147 | The extracted-directives row is the one with no second copy.** Everywhere else, drift means two things disagree and the original is still available. | |
| H2 On mismatch | 148–165 | Flag; never repair.** A mismatch means either a legitimate amendment that did not update the stamp, or an unauthorized edit — and the two are indistinguishable from the hash alone. | |
| H2 Where it runs | 166–259 | verify` calls this, and `audit` refreshes stamps after any authorized change. | |

#### `workforce/references/procedures/defect.md` (108 lines)

Purpose: File a `DEF` when an employee could not answer a question against its own handbook.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 defect — a question is a bug report against the text | 1–108 | File a `DEF` when an employee could not answer a question against its own handbook. | |
| H2 What fires this | 9–34 | Automatically and unconditionally, on any of: | |
| H2 The rule that makes it work | 35–42 | The question is never answered conversationally. | |
| H2 Procedure | 43–100 | Capture the question VERBATIM.** Never paraphrase. | |
| H2 Anti-bloat | 101–108 | A first occurrence that is not expected to recur goes to the **principles** as one rule in `principles.md` § Entry shape, not into the handbook. | |

#### `workforce/references/procedures/disband.md` (145 lines)

Purpose: Destructive.** Display by default; `--execute` plus explicit confirmation.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 disband — de-convert the project, keep its history | 1–145 | Destructive.** Display by default; `--execute` plus explicit confirmation. | |
| H2 Which one you want | 13–23 | Disband is almost always the right one. | |
| H2 Procedure | 24–114 | 1. | |
| H2 Order matters | 115–120 | Restore skills before removing employees.** Between step 2 and step 3 both paths are live — degraded, and safe. | |
| H2 What disband cannot reverse without a record | 121–136 | Every step above is driven by the journal or the settings sidecar. | |
| H2 What disband never does | 137–145 | Delete personnel records.** Preserved, always. - **Touch a hand-edited handbook or a changed skill.** Reported, left alone. - **Uninstall the skill itself.** The tooling stays; only this project's org is dismantled. | |

#### `workforce/references/procedures/discharge.md` (194 lines)

Purpose: Medium risk (writes into the project, never deletes); **display by default**, `--execute` writes.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 discharge — drain the deferred queue by doing the work | 1–194 | Medium risk (writes into the project, never deletes); **display by default**, `--execute` writes. | |
| H2 Why this command exists | 8–38 | A queue with no drain is a list of things that will not happen.** `references/deferred.md` built the queue, made every command surface it, and made each command drain the rows addressed to it. | |
| H2 What it does | 39–110 | Reads `${CLAUDE_PROJECT_DIR}/.claude/workforce/deferred.md`, classifies every OPEN row, and for each one either does the work or states which shipped rule forbids it. | |
| H3 Classification — three outcomes, and there is no fourth | 53–110 | A **user decision**" is no longer a queueable category. | |
| H2 How the work is dispatched | 111–147 | One re-measurement agent per row whose answer is not already in hand, and one repair unit per row that needs work.** The re-measurement agent re-runs the row's reproduction against the installed release and writes only its own `OUTPUT.md` … | |
| H2 What this command never does | 148–162 | It is not part of the sweep, and that is the point.** Rows 1 and 2 were *blocked by* the sweep while also being the work that unblocks it; running them through the destructive step was never possible. | |
| H2 Output | 163–194 | The provenance header (`procedures/verify.md` § Provenance header), then one line per row, then: | |

#### `workforce/references/procedures/handbook.md` (457 lines)

Purpose: Write a handbook that conforms to `references/procedure-for-procedures.md`, prove a stranger can follow it, and only then register it.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 handbook — author or refresh one employee's handbook | 1–457 | Write a handbook that conforms to `references/procedure-for-procedures.md`, prove a stranger can follow it, and only then register it. | |
| H2 Step 1 — Establish the source material | 12–61 | Move content; never rewrite it.** A conversion relocates the workflow's own words. | |
| H3 Step 1b — Partition the source: MECHANISM stays a skill, JUDGMENT becomes the handbook | 27–61 | BLOCKING, and it applies to EVERY case in the table above — including `hire`.** The user's directive (`SKILL.md` § Directives) makes skills the mechanism layer and employees the judgment layer. | |
| H2 Step 1.5 — Recruit the role brief | 62–102 | BLOCKING, and it runs on EVERY case in the Step 1 table — conversion, hire, AND refresh.** Before the handbook is written, the role's bar is researched rather than assumed. | |
| H2 Step 2 — Resolve identity and frontmatter | 103–139 | collisions are silent (`personas.md`). - **Persona:** a stance, not a title. | |
| H2 Step 2a — MCP server preflight (blocking, and it may not touch the network) | 140–239 | Runs once per handbook whose procedure depends on an MCP server.** Without the default grant's `tools:` field, a missing server fails differently than before — the `ToolSearch` call returns nothing rather than a grant resolving to an empty … | |
| H2 Step 3 — Write it | 240–305 | Use the tier's template from `references/handbook-templates.md`. | |
| H2 Step 3b — Author the employee's `## Sources` — wire the craft to its reference material | 306–340 | Every PRODUCING employee's `## Sources` is authored here, FROM the criterion — not left for an audit to backfill.** A producing role is one whose output is content, surfaces, data, or analysis a project ships; it reads authoritative … | |
| H2 Step 4 — Lint (Phase A) | 341–345 | Run every blocking check in `references/staging.md` § Phase A against the staged file. | |
| H2 Step 5 — Probe (Phase B) — the release gate | 346–360 | Spawn a cold agent against the staged handbook's own `## Probe` task. | |
| H2 Step 6 — Register | 361–371 | Only after Step 5 passes, and only under the conversion transaction order when converting (`hire.md` § Transaction Order). | |
| H2 Step 7 — Record | 372–376 | Write or update `EMP-<name>.md`: frontmatter of record, release record (including **what the probe did not prove** — it honors no frontmatter), grounding library, key holders. | |
| H2 Step 8 — Say it is not live yet | 377–390 | Agents register on a delay, not on a restart** (`platform.md` fact 3). | |
| H2 Refreshing an existing handbook | 391–407 | Same steps, plus: | |
| H2 Authoring a data skill | 408–457 | /workforce handbook <data-skill> [--execute]` writes the artifact that holds an employee's records rather than its job. | |

#### `workforce/references/procedures/hire.md` (508 lines)

Purpose: HR's entry point, and the main verb on a fresh project.** Adds employees, authors their handbooks, and registers them — from a ratified initial roster, from a capability gap, or from a conversion.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 hire — staff the company, and the transaction order every registration uses | 1–508 | HR's entry point, and the main verb on a fresh project.** Adds employees, authors their handbooks, and registers them — from a ratified initial roster, from a capability gap, or from a conversion. | |
| H2 Initial roster — staffing a company from nothing | 10–38 | The greenfield path, and the primary one. | |
| H2 Step 0 — Prior art, and it is BLOCKING | 39–54 | Before the panel runs, search the user's own sibling projects for a skill that already provides this capability.** Full procedure at `references/prior-art.md`; it is not restated here. | |
| H2 Step 1 — Hire, or extend? | 55–89 | HR owns this decision; `/org` never does** — it hands over the verbatim ask. | |
| H2 Step 2 — Place it | 90–94 | Department, tier, manager, and — if it will own a playbook — its records. | |
| H2 Step 3 — Author | 95–120 | Through `handbook.md`: identity, frontmatter, template, lint, probe. | |
| H2 Step 3b — Author its records, if it has any | 121–140 | BLOCKING — an employee whose handbook reads or writes persistent state does not register until that state has a data skill.** Step 2 placed "its records"; this is the step that creates them, via `/workforce handbook <data-skill> --execute` … | |
| H2 Step 3c — Bind the vision directive (creative roles) | 141–159 | A role in a CREATIVE lane (`org-config.md` § The four lanes — creative-text or creative-visual) does not register with `## Directives` reading `(none bound)`.** Author a `.claude/workforce/directives/<skill>.md` that captures the role's … | |
| H2 Step 4 — Register | 160–163 | Through the transaction order below. | |
| H2 Step 5 — Record | 164–176 | EMP-<name>.md`, an `ORG` record for the structural change, then `org index` and `org embed`. | |
| H2 Transaction Order | 177–499 | Used by every conversion and every hire.** Referenced by the Atomic-or-Absent Conversion Gate. | |
| H3 Preconditions — all four, before any transaction | 181–220 | The backup state is known** — `taken`, `no-content`, or `failed` (`audit-setup.md` § Step 0.2). | |
| H3 The order | 221–247 | One step off this order exists, and it is a removal rather than a conversion: `T7s`, § A removal target stages too.** It writes the same `.orig`-then-`T7c` pair for a target the succession branch removes whole. | |
| H3 T1 writes the `contract-stamp`, and this is not a new T-step | 248–314 | Stamping is part of producing the staged artifact, not a transaction of its own** — the T-order is this project's most safety-critical constant and nothing above moved. | |
| H3 A producing employee never registers without its `## Sources` | 315–329 | T5 (register) is gated on the Sources write, on a hire exactly as on a conversion.** `handbook.md` Step 3b authors each producing employee's `## Sources` from the criterion (`org-design.md` § Wiring the org to its reference material — the … | |
| H3 On a HIRE, T2 and T7 do not apply — and this had to be said | 330–379 | This order is declared *"used by every conversion and every hire"*, and **T2 and T7 both take a `<skill>`.** A hire has no source skill: nothing to extract directives from, nothing to retire. | |
| H3 A removal target stages too — `T7s` | 380–429 | A skill removed by succession is never converted, so it never enters the T-order, so under the old text it could not enter the removal set at all** (`conversion-taxonomy.md` § What succession removes). | |
| H3 The rules that make it hold | 430–453 | T5 refuses a symlink.** If `.claude/agents/<name>.md` exists and is a symlink, stop the entire run — writing through it destroys a file the plan never named. - **T7 never runs without T6 passing.** Retiring a working skill is authorized … | |
| H3 The journal | 454–499 | .claude/workforce/.conversion-journal.md`, append-only, written **before each mutation that leaves the staging area** — T5, T7, and T7s — **and at T7c, which mutates nothing and is journalled anyway** because the row *is* the mark (§ … | |
| H1 Conversion Journal — run <id> [fenced] | 476–487 | backup: <path> symlink-manifest: <path> canary: PASS \| PASS (on record) \| UNAVAILABLE | |
| H2 The no-VCS case | 500–508 | apps-odyssey-alive` is a realistic target and is not a git repository. | |

#### `workforce/references/procedures/hooks.md` (861 lines)

Purpose: High risk (edits the settings file); **display by default**, `--execute` writes.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 hooks — wire, report, and unwire the shipped hooks | 1–861 | High risk (edits the settings file); **display by default**, `--execute` writes. | |
| H2 Why this command exists at all | 8–30 | This is the mechanism whose absence killed the four inherited hooks.** They shipped dormant because the command documented to wire them — a `dev hooks --execute` subcommand — **did not exist**. | |
| H2 What is wired | 31–88 | The table above IS the count** — every row is a shipped hook, and `bin/check` derived the set from `wf-settings-apply`'s `SHIPPED_HOOKS` and required it to match this table and the manifest until it was retired on 2026-10-14; nothing … | |
| H2 Procedure | 89–211 | Resolve the settings file** exactly as `audit-setup.md` § Permissions does — all four scopes in precedence order, write to whichever already carries workforce keys, else `.claude/settings.local.json`. | |
| H2 Reporting | 212–230 | Always all four counts, including the zeroes. | |
| H2 Healing — rows whose script was retired | 231–376 | A registration outlives its script, and the remover has to reach every file the registration can be in.** `--wire-defaults` pruned only the one file its scope resolves, so `update` at personal scope never touched a project's … | |
| H2 Unwiring | 377–420 | /workforce hooks --remove --execute` removes exactly the entries `.claude/workforce/.settings-owned.json` names, and nothing else. | |
| H2 The budget guard — REMOVED | 421–440 | wf-budget-guard` was the floor under a rule that prose lost three times: it read every `AskUserQuestion` and blocked a model or effort picker whose options did not match what `wf-model-budget` / `wf-effort-budget` emit for the project. | |
| H2 The widen | 441–477 | wf-widen` is the acting half of `wf-turn-ledger`, and the split is deliberate rather than tidy: a count has no false-positive rate, and folding judgment into the count would cost the property that makes the count safe to leave running. | |
| H2 The chooser | 478–546 | wf-chooser` answers a different question from the widen. | |
| H2 The org sync | 547–598 | The chart is a derived cache and nothing re-derived it.** `org-chart-format.md` opens on the rule — *the files are the source of truth; the chart is a derived cache* — and `org index` (`org.md` § Mode: `index`) is the only thing that … | |
| H2 The turn budget | 599–693 | A cut-off delivers nothing to read back.** MEASURED in odyssey-alive session `52aabcb1` (2026-10-12, 18 dispatches): the 2 that hit `maxTurns` were both **build** orders — code, selftests, live rebuild, verify, `OUTPUT.md`. | |
| H2 Noted intentions — what a turn said it would do next | 694–713 | Why it exists.** A list a turn writes for itself inherits whatever that turn left out, so a plan stated out loud is kept rather than trusted: `wf-widen` reads each reply at `Stop` for sentences that state what comes next ("I'll merge it … | |
| H2 The turn ledger | 714–800 | wf-turn-ledger` prints what a turn actually looked at, before the reply lands. | |
| H2 The ungrounded-absence trigger | 801–832 | The one trigger that survived measurement, and three that did not.** Measured over **1,495 substantive Opus 5 turns** from this machine's transcripts: | |
| H2 The unenumerated-universal trigger | 833–861 | The second trigger, and it covers the class the first one cannot: a claim with a TRUE citation that is still wrong. | |

#### `workforce/references/procedures/intent-router.md` (111 lines)

Purpose: > **This runs in the main loop.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 intent-router — freeform `/workforce <text>` | 1–111 | > **This runs in the main loop. | |
| H2 Procedure | 15–39 | Match against the known command set** (`SKILL.md` § Quick Commands). | |
| H2 Hard rules | 40–53 | Never synthesize `dev`.** It is reserved for manual, user-typed invocation. | |
| H2 Naming an employee directly | 54–84 | /workforce <employee> <args>` dispatches straight to that employee, arguments passed through untouched. | |
| H2 The distinction from `/org` | 85–111 | /workforce` manages **the company** — hiring, handbooks, records, structure. | |

#### `workforce/references/procedures/ledger.md` (118 lines)

Purpose: Low risk; executes immediately.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 ledger — the personnel records | 1–118 | Low risk; executes immediately. | |
| H2 Modes | 10–33 | Every mode runs through the gateway script `wf-ledger`** — `new`, `pending`, `accept`, `consult --subjects`, `index`, `check` are its subcommands, and the store is reached no other way (`personnel-templates.md` § `personnel-ledger` — the … | |
| H2 Capture | 34–55 | Defect capture is automatic and unconditional**, diverging from claude-enforcer's awareness-ledger rule that capture is always user-confirmed. | |
| H2 Two families, one ledger | 56–93 | The five types above are about **the org** — a handbook that failed its employee, an output that missed its contract. | |
| H3 Migrating them in | 83–93 | Enumerate from the filesystem, never from the predecessor's own index.** Those indexes drift — a real one under-reported its own contents by three records, and a migration that trusted it would have dropped them silently while reporting … | |
| H2 The index | 94–111 | By Department / By Employee / By Status / Statistics, plus the project family by tag — the shape inherited from the predecessor's ledger, which was sound. | |
| H2 What the ledger never does | 112–118 | Change a handbook.** It records; `amend` changes, with two keys. - **Blame an employee.** `PERF` pre-fills attribution to the **document**; the executor override requires quoting a forbidding line containing a literal STOP / NEVER / MUST … | |

#### `workforce/references/procedures/model-map.md` (147 lines)

Purpose: Low risk; executes immediately.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 model-map — which model each employee runs on | 1–147 | Low risk; executes immediately. | |
| H2 The budgets | 12–80 | model-map` is the standalone editor for every budget value — model, effort, and the advisor — changeable without a full audit and without either gate question** (there is nothing to consent to and nothing to archive, because it writes only … | |
| H2 Resolution | 81–95 | Specified in `references/org-config.template.md` § Resolution, not here** — employee override, then lane override, then the analytical tier default. | |
| H2 Model Rewrite | 96–120 | The rewrite is `audit` Step 6-M's, and this command runs the same script.** A changed cell queues one task (`references/deferred.md`) that runs | |
| H2 The receipt | 121–147 | Print the resolved table with the **source of every value**: | |

#### `workforce/references/procedures/org.md` (937 lines)

Purpose: Maintain the `/org` receptionist and the org chart, and push each employee's chain-of-command facts into its own handbook.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 org — index, embed, status | 1–937 | Maintain the `/org` receptionist and the org chart, and push each employee's chain-of-command facts into its own handbook. | |
| H2 Mode: `index` | 16–263 | 1. | |
| H2 Canonical Dispatch CHECKPOINT | 264–779 | Byte-canonical. | |
| H2 Mode: `embed` | 780–815 | High-risk; display by default. | |
| H2 The receptionist's `log` mode — run telemetry | 816–909 | This is a mode of the GENERATED `/org` skill, not of `/workforce org`.** `index`, `embed` and `status` above maintain the chart and the receptionist; `log` is something the receptionist itself does when a user dispatches through it. | |
| H3 The emitter RECORDS. It never assesses. | 848–856 | Every field below is copied from something that already exists — the `.spawn` edge rung 1 already requires at every depth, the harness's own completion notification, or the returned `OUTPUT.md`. | |
| H3 Rows | 857–890 | spawn`** — written in the same act as the edge file and the `Agent` call (rung 1). | |
| H3 Reading it back | 891–896 | /org log` with no ask prints the run history and writes nothing — same read-only contract as `status`. | |
| H3 Retention — the log is what makes `work/` collapsible | 897–909 | A run directory is large and permanent today because it is the only record that the run happened. | |
| H2 Mode: `status` | 910–937 | Read-only. | |

#### `workforce/references/procedures/preflight.md` (85 lines)

Purpose: Read-only.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 preflight — find the settings that would refuse an audit's writes, and the env that would ignore them | 1–85 | Read-only. | |
| H2 Why this command exists | 6–28 | An `audit` writes agent-constraining state — permission grants, hook registrations, agent-handbook frontmatter — and any of those writes can be refused by a setting the run never inspected: a `deny` rule over `.claude/**`, an `ask` rule … | |
| H2 Procedure | 29–66 | Resolve the project root to an absolute path (never `${CLAUDE_PROJECT_DIR}` — unset in the Bash tool). | |
| H2 What it never does | 67–77 | Never writes.** Discovery is separated from repair so it can run against a tree the command has no standing to change; `wf-settings-apply` performs the writes, run by the human. - **Never hands back a JSON block to paste**, and never names … | |
| H2 Verification | 78–85 | wf-preflight --root <fixture> --json` on a tree carrying `{"permissions":{"deny":["Edit(.claude/**)"]}}` reports the `deny-rule` and `self-modification-classifier` rows and a nonzero `blocking_count`; on a clean tree it prints `0 blockers`. | |

#### `workforce/references/procedures/principles.md` (97 lines)

Purpose: The constitution: the decision filter for everything no handbook covers.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 principles — the General Operating Principles | 1–97 | The constitution: the decision filter for everything no handbook covers. | |
| H2 What it is | 9–18 | Carpenter's second document — *"your constitution, a set of guidelines for future decision making."* A numbered list, each item a rule an employee can apply without further instruction. | |
| H2 Procedure | 19–47 | Draft** — the CEO proposes from the project's actual conventions and from recurring `DEF` dispositions marked `PRINCIPLE`. | |
| H2 Entry shape | 48–78 | A principle is a rule stated as an instruction, plus a one-line why and a pointer to its source decision. | |
| H2 Growth and its limit | 79–92 | New items arrive from `DEF` records dispositioned `PRINCIPLE`: a case too rare to earn a procedure. | |
| H2 The health signal | 93–97 | Near-immobility, same as the charter. | |

#### `workforce/references/procedures/restore.md` (96 lines)

Purpose: Destructive.** Display by default; requires `--execute` **and** an explicit confirmation.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 restore — overwrite the project from a backup | 1–96 | Destructive.** Display by default; requires `--execute` **and** an explicit confirmation. | |
| H2 Step 1 — Enumerate | 13–17 | List every backup by tier and embedded date, newest first, marking the baseline. | |
| H2 Step 2 — Verify the source BEFORE trusting it | 18–23 | The archive must list non-empty and contain `CLAUDE.md` and/or `.claude/`. | |
| H2 Step 3 — Blast radius — display mode stops here | 24–33 | Name explicitly: | |
| H2 Step 4 — Pre-restore backup — always | 34–38 | Take `claude-prerestore-<ts>.zip` first. | |
| H2 Step 5 — Confirm, then extract | 39–50 | --execute` plus explicit confirmation, both required. | |
| H2 Step 6 — Symlink replay and verification — never skipped | 51–79 | unzip` restores stored links correctly. | |
| H2 Step 7 — Post-restore state | 80–90 | Confirm `CLAUDE.md` and `.claude/` are present and parse. | |
| H2 Restoring after uninstall | 91–96 | The headline case — "uninstall, then put it back" — is the one moment `/workforce` is not available to run this procedure. | |

#### `workforce/references/procedures/retire.md` (109 lines)

Purpose: Destructive.** Display by default; `--execute` plus explicit confirmation.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 retire — remove an employee and every reference to it | 1–109 | Destructive.** Display by default; `--execute` plus explicit confirmation. | |
| H2 Step 1 — Blast radius, before anything | 15–32 | Enumerate and display: | |
| H2 Step 2 — Re-home owned records | 33–40 | Every playbook the employee owns needs a new Records Owner **before** the retirement proceeds. | |
| H2 Step 3 — Backup | 41–44 | A verified pre-retirement backup is a **hard precondition**. | |
| H2 Step 4 — Disconnect, then delete | 45–57 | Order matters: disconnect first, delete last.** A reference to a deleted employee is a broken org; a deleted reference to a live employee is merely stale. | |
| H2 Step 5 — Record | 58–65 | Set the `EMP` file status to `retired` with the date and reason. | |
| H2 Retiring a dataset | 66–95 | /workforce retire <data-skill> --execute` retires a **dataset whose last reader is gone** — the same principle as retiring a job that no longer exists, applied to a filing cabinet nothing opens. | |
| H2 Step 6 — Verify | 96–102 | Re-run `verify`: no `ORG-CHAIN` names the retired employee, no playbook is unowned, no chart row points at a missing file, and the fan-out budget reflects the new shape. | |
| H2 What retirement is not | 103–109 | Not a fix for a badly performing employee.** A handbook producing wrong output is a document defect: open a `PERF`, amend, re-probe. | |

#### `workforce/references/procedures/review.md` (196 lines)

Purpose: Assess an employee by assessing its handbook.** Runs its evals, re-reads it cold, checks for drift, and reports org health.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 review — performance review, where the subject is the document | 1–196 | Assess an employee by assessing its handbook.** Runs its evals, re-reads it cold, checks for drift, and reports org health. | |
| H2 Per employee | 14–136 | 1. | |
| H2 Org health (`--stats`) | 137–189 | The fix ratio.** `AMD + DEF + PERF` (fixing) against completed work orders (maintaining), monthly. | |
| H2 What a review never does | 190–196 | Blame an employee.** The subject is the document. | |

#### `workforce/references/procedures/rollback.md` (55 lines)

Purpose: Destructive.** Display by default; `--execute` plus confirmation.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 rollback — undo an interrupted conversion | 1–55 | Destructive.** Display by default; `--execute` plus confirmation. | |
| H2 When it fires | 11–19 | Any row left at `WRITE-INTENT` in `.claude/workforce/.conversion-journal.md` means a transaction started and never completed — a crash, a cancel, a failure between steps. | |
| H2 What an interrupted run looks like | 20–32 | The transaction order guarantees the capability is reachable by **one or two paths, never zero**, so every interruption point is recoverable: | |
| H2 Procedure | 33–46 | Snapshot first.** Rollback writes; it needs its own undo. | |
| H2 Resume instead? | 47–55 | Often better. | |

#### `workforce/references/procedures/roster.md` (49 lines)

Purpose: Read-only; executes immediately.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 roster — who works here | 1–49 | Read-only; executes immediately. | |

#### `workforce/references/procedures/split.md` (229 lines)

Purpose: High-risk; display by default.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 split — apply a split proposal the user ratified | 1–229 | High-risk; display by default. | |
| H2 Step 1. Read the record and its evidence | 37–57 | Resolve the record under `.claude/workforce/personnel/`. | |
| H2 Step 2. Write the shape | 58–95 | Write one row per section that changes into the record's `## The Decision`, which for a split-proposal holds this table and nothing else (`personnel-templates.md` § ORG): | |
| H2 Step 3. Ratify or decline | 96–114 | The user decides once, in a chooser whose options carry the table's rows and name each retirement the table makes. | |
| H2 Step 4. Apply: the receivers first | 115–144 | The backup state must be known before the first write (above). | |
| H2 Step 5. Apply: narrow or retire the stopped handbook | 145–160 | This step starts only when every receiver has released. | |
| H2 Step 6. Close | 161–191 | Write these into the record in one write: | |
| H2 Reverting | 192–212 | The split is reverted when a receiver's own procedure ends it for good, which shows the shape was wrong: a new employee's probe fails twice on one section (Step 4), an existing receiver is itself stopped under rule 5, or the narrowed … | |
| H2 Inside an audit | 213–229 | Steps 1 and 2** run when the main session files the record (`procedures/audit.md` § Handing a unit to a Lead, "A failed re-probe"), so Step 6b's prompt carries the shape. - **Step 3** is that prompt. | |

#### `workforce/references/procedures/sweep.md` (245 lines)

Purpose: Destructive, and it executes on invocation.** Typing the command is the consent — the same rule `audit` runs on, for the same reason.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 sweep — complete a deferred deletion, and nothing else | 1–245 | Destructive, and it executes on invocation.** Typing the command is the consent — the same rule `audit` runs on, for the same reason. | |
| H2 Why this exists | 27–49 | The sweep is the only step that deletes, and it was the only step with no way to reach it twice. | |
| H2 Why there is no `--execute` | 50–83 | This command carried two display modes and one execute path, and the execute path took a third gesture to reach.** Display-by-default printed a plan; `--review` — documented below as *"the only preview of a deletion this project offers"* — … | |
| H2 What it does NOT do | 84–95 | It designs nothing, authors nothing, and converts nothing.** It reads what a prior `audit` already decided and finishes the one act that was deferred. | |
| H2 Procedure | 96–197 | 0. | |
| H2 Reporting | 198–234 | Always all counts, including the zeroes. | |
| H2 `--review` | 235–245 | Computes everything, writes nothing, deletes nothing.** Prints the removal set, every precondition with its verdict, and the relocation plan. | |

#### `workforce/references/procedures/update.md` (378 lines)

Purpose: Low risk; executes immediately.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 update — pull the latest release | 1–378 | Low risk; executes immediately. | |
| H2 Why the scope must be choosable | 15–39 | The default is the active copy — but "active" is not always the one you want to update. | |
| H2 `update --project` vs `vendor` | 40–53 | Different operations, easily confused: | |
| H2 Why this is safe to run often | 54–65 | Update is a clean full replacement, not a merge.** Nothing a user edits lives inside the skill directory — config, org chart, personnel records, evals, journal, and any local platform measurement are all project state under … | |
| H2 Procedure | 66–311 | Step 1 is a census, not a guess.** Nothing is chosen — and nothing is written — until both locations have been looked at. | |
| H3 What the installer does besides fetching | 196–226 | Running the real installer means its **settings pass runs too**: it writes `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` and adds the org's tools to `permissions.allow`, at `~/.claude/settings.json` for a personal install and … | |
| H3 The four evaluators come with it, and so do `blueprint`, `shared-artifact`, `records-code-map`, `timezone`, `notebooklm-prep`, `working-files`, `handoff` and `build-as-you-go` | 227–297 | update` installs thirteen skills, not one.** `text-eval`, `code-evaluator`, `security-evaluator` and `ui-design` ship as SIBLINGS of `skills/workforce/` — each complete, carrying the corpus it grades against and the agents it runs — and … | |
| H3 One fetch implementation | 298–311 | update` does not carry its own copy of the download loop.** Earlier this step read "re-fetch every manifest file for that scope," which is an instruction to *reimplement the installer* — a second implementation of a thing that already … | |
| H2 Update syncs; it does not audit | 312–337 | update` never inspects the project's org.** It replaces the skill directory and reports the replacement. | |
| H2 The new copy may not be loaded yet | 338–356 | A freshly installed skill is not *immediately* discoverable** (`platform.md` fact 3). | |
| H2 What the follow-up `verify` is looking for | 357–372 | Three things a release can change under a project. | |
| H2 Versions | 373–378 | WORKFORCE-VERSION` (`references/version.md`) tracks the product. | |

#### `workforce/references/procedures/verify.md` (938 lines)

Purpose: Answers one question: is what this project reports about itself true?** Headless-safe, executes immediately, and read-only with TWO narrow exceptions: § Hook wiring removes this project's workforce hook rows whose script the distribution …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 verify — health check | 1–938 | Answers one question: is what this project reports about itself true?** Headless-safe, executes immediately, and read-only with TWO narrow exceptions: § Hook wiring removes this project's workforce hook rows whose script the distribution … | |
| H3 Detection vs treatment | 14–34 | This is the canonical DETECTION surface — one place to look first.** `/doctor` earned that shape by deletion: three separate changelog entries *remove* scattered startup warnings and send the user here instead. | |
| H2 Provenance header — printed first, by every diagnostic | 35–70 | claude doctor` opens with what is *running* before it reports a single result: version, commit, platform, install path, install method, update channel, and the outcome and date of the last update attempt. | |
| H2 The liveness registry | 71–89 | wf-live --root <install>` reports what a distribution SHIPS, read off the tree: scripts in `bin/`, the hook set from `wf-settings-apply`'s own `SHIPPED_HOOKS`, procedures, agents, and the commands `SKILL.md` advertises. | |
| H2 Where the evaluator catalogs resolve from | 90–118 | wf-catalog --root <absolute path>` prints, per kind, whether this project reads its catalog from its own copy or from the workforce install, the version each carries, and whether a copy is behind the install. | |
| H2 Install and scope | 119–140 | (heading only) | |
| H2 Mechanicals table — the shape rung 2 dispatches from | 141–158 | Check the chart's `## Mechanicals` header against `org-chart-format.md` § Mechanicals, column for column.** A table with a different shape is not a smaller table; it is an **undispatchable** one, and its failure is silent: the section … | |
| H2 Hook wiring | 159–224 | The row that makes shipping a hook safe at all.** Four inherited hooks were deleted because they shipped dormant and nothing reported it; the deletion then over-generalized twice (`enforcement.md` § Nothing ships dormant). | |
| H2 Platform freshness | 225–302 | Compare `platform.md` § Header (`MEASURED-ON`) against the running `claude --version`, and report which measurement level is in force — shipped baseline or a project-local `platform-local.md`, **by path**. | |
| H3 Deferred tier canary — the follow-up `audit` promises | 234–272 | An audit whose canary came back `UNAVAILABLE` registered its employees with the tier ceiling unverified and told the user `verify` re-runs it (`procedures/audit/step-7-close.md` Step 7). | |
| H3 Applied-model canary — does a `model:` pin survive to runtime | 273–302 | The tier canary above proves a **tool grant** resolved; this one asks whether an employee's frontmatter `model:` pin actually applied. | |
| H2 Org integrity | 303–379 | Three-way reconciliation** between the chart, `.claude/agents/**`, and the `EMP` files. | |
| H2 Handbook conformance | 380–554 | Run `wf-conform` first; it decides everything decidable here. | |
| H3 BLOCKING — a failure is not discounted by naming a class | 427–554 | A report may NOT reclassify a failure as a known false positive.** Either `wf-conform` marks the row **advisory** — the channel that already exists for exactly this, reported without setting the exit code — or the row is a failure and is … | |
| H2 Data-skill conformance | 555–566 | The two checks `references/data-skills.md` says this command owns. | |
| H2 The project ledger — family, hooks, and stale drafts | 567–590 | The project-knowledge family can ship as doctrine and reach no running org**, the same written-and-unwired shape this file watches everywhere else. | |
| H2 The upstream inbox — a queued workforce defect that reached nobody | 591–623 | The one deferred category `deferred.md` lets survive a run is a fix in ANOTHER repository, and until 2026-09-25 nothing on the other end read it.** MEASURED that day on `university`: seven surviving rows, every one a defect in this … | |
| H2 Reversibility — is this org actually disbandable? | 624–647 | One question: could `disband` undo what is on disk right now?** Its answer is entirely the conversion journal, and the journal's absence is silent in the worst way — `disband` iterates an empty set, removes nothing, and reports a clean run. | |
| H2 Mechanism-layer conformance | 648–671 | The two shapes the mechanism-layer directive introduced (`SKILL.md` § Directives). | |
| H2 Core companion freshness | 672–706 | The between-audit detector for the Step 4 force-refresh.** `audit` refreshes the Core companion skills to shipped source every run (`procedures/audit/step-4-chain-of-command.md` § Step 4, `wf-companion`); this reports the gap in the long … | |
| H2 Constants | 707–755 | Grep for restated constants** — tier counts, caps, model IDs — outside their single source. | |
| H3 The other direction — project values copied into handbooks | 731–755 | The check above polices **workforce's** constants. | |
| H2 Integrity sidecars | 756–795 | checksums.md` names `verify` as its caller, and this is the call: `wf-conform`, already run under § Handbook conformance above.** Its `check_sidecar` re-hashes every block against `.directives.sha`; there is no second command and none is … | |
| H3 A retired generator that came back | 778–795 | Under `succession: declared` (`references/conversion-taxonomy.md` § SUCCESSION), rule 7 stood down on the premise that the previous generator would never rewrite `SKILL.md` again. | |
| H2 Budget | 796–800 | Recompute worst-case fan-out from the current roster against the measured caps. | |
| H2 Recovery readiness | 801–810 | A baseline backup exists and verifies; the journal has no rows stranded at `WRITE-INTENT`; `.orig` files exist for every demoted skill; the symlink manifest is present and its entries still resolve as links. | |
| H2 The user's own files | 811–859 | Two files the org depends on and does not own. | |
| H2 Gate wiring | 860–871 | Reads `org-config.md` § Gate map. | |
| H2 Coverage | 872–902 | Reads `org-config.md` § Coverage sets. | |
| H3 The Sources coverage set — a left-behind reference root fails BETWEEN audits | 886–902 | A source on disk that no producing employee's `## Sources` names is a `verify` failure, not only a re-audit finding.** The Sources map is registered here as a `## Coverage set` (`org-config.template.md` § Coverage sets): the reverse … | |
| H2 Output | 903–938 | Opens with the provenance header (§ above). | |

#### `workforce/references/procedures/version.md` (52 lines)

Purpose: Read-only; executes immediately.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 version — what is installed | 1–52 | Read-only; executes immediately. | |
| H2 Output | 7–43 | (`X.Y.Z` / `X.Y.W` are illustrative — the two copies can differ, which is the skew this reports; `WORKFORCE-VERSION` is the real number.) | |
| H2 `--check` | 44–52 | Compares against `main` and reports whether an update is available, plus what changed. | |

#### `workforce/references/procedures/wrap.md` (122 lines)

Purpose: Dev-only.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 wrap — roll a session's commits into one version, before the session ends | 1–122 | Dev-only. | |
| H2 Why this is a command and not a hook | 7–26 | A session boundary is not mechanically detectable.** A commit hook fires on every commit and can only ever say *you bumped without a change record*. | |
| H2 Why the commit hook is gone, and stays gone | 27–40 | bin/pre-commit-version` exists and is **wired to nothing**, deliberately. | |
| H2 When the operator should run it unasked | 41–53 | On finalizing language from the user. | |
| H2 Procedure | 54–115 | Step 1 — census, before proposing anything.** Report, and derive every line rather than recalling it: | |
| H2 What it does NOT do | 116–122 | It never pushes.** A push is a release to every machine that runs `update`, and it stays the user's gesture. | |

#### `workforce/references/records-ownership.md` (119 lines)

Purpose: Not everything becomes an employee.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Records Ownership — shared playbooks and who may change them | 1–119 | Not everything becomes an employee. | |
| H2 The rule | 24–48 | Why one owner rather than "whoever is working on it."** Two employees editing a shared index in parallel produce a mutation race that no one observes: each runs in an isolated context, neither sees the other's write, and the last writer … | |
| H3 The skill is the mechanism; this table is the policy | 37–48 | A data skill **cannot enforce any of the above**. | |
| H2 Writing, staleness, and the four degraded states | 49–68 | For a data skill, ownership carries obligations a reference playbook does not have. | |
| H2 Reaching a playbook from an isolated context | 69–85 | Two mechanisms, and the choice is a real cost decision: | |
| H2 Change requests | 86–100 | An employee that needs a playbook changed does **not** edit it: | |
| H2 Assigning ownership | 101–119 | At conversion, each retained playbook goes to the employee whose scope most uses it. | |

#### `workforce/references/recruit-seed.md` (127 lines)

Purpose: These are baseline quality bars for the role families a common web or app build involves.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Recruiter — shipped seed baselines | 1–127 | These are baseline quality bars for the role families a common web or app build involves. | |
| H2 Front-end / design | 26–52 | Responsibilities.** Owns the user-facing surface — components, layout, state, and the visual system — and the experience of using it across viewports and themes. | |
| H2 Back-end / engineering | 53–73 | Responsibilities.** Owns the server, data, and integration layers — the request path, the schema, and the correctness of what the surface talks to. | |
| H2 Content | 74–92 | Responsibilities.** Owns the words — copy, docs, and any prose the project ships — and their voice and accuracy. | |
| H2 QA / end-to-end | 93–112 | Responsibilities.** Owns the evidence that the product works — the test corpus and the adjudication of its failures. | |
| H2 Product / PM | 113–127 | Responsibilities.** Owns what gets built and why — scope, priority, and the definition of done. | |

#### `workforce/references/recruiter.md` (269 lines)

Purpose: A role authored without knowing what the role's industry standard IS gets the bar its author already had in mind.** That is how this project shipped a website build with the right titles hired and the wrong jobs written — nobody researched …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Recruiter — research the role's standard before its handbook is written | 1–269 | A role authored without knowing what the role's industry standard IS gets the bar its author already had in mind.** That is how this project shipped a website build with the right titles hired and the wrong jobs written — nobody researched … | |
| H2 The governing principle | 26–62 | > **"hire the most capable candidate."** — user directive, 2026-08-26. | |
| H2 The dossier | 63–105 | One file per role, cached at `.claude/workforce/recruiting/<role-slug>.md`: | |
| H2 Cache and freshness — reuse only what is fresh | 106–122 | Look for `.claude/workforce/recruiting/<role-slug>.md`.** Present, `sourced: web`, and `stamped` **within the freshness window** (90 days) → reuse it as-is. | |
| H2 The research — FORCED, not optional | 123–200 | Web research on the role's industry standard is a blocking precondition of authoring the role's bar, never an advisory or skippable step.** "Hire the most capable candidate" is meaningless without first researching what capable means for … | |
| H3 The masters | 151–183 | User, 2026-11-13: *"I think the online research in the top people in the field that the agent represents is an important part of providing the agent an ability to succeed or at least be different than any other run-of-the-mill agent."* The … | |
| H3 The skill-match call | 184–200 | or a JSON object on stdin: `{"role": "<slug>", "keywords": ["<a>", "<b>", ...]}`; `--root <dir>` scopes enumeration to a project. | |
| H2 When the network is genuinely unavailable — degrade loudly to the seed | 201–222 | A dead network degrades to the shipped seed; it never FAILs a hire.** This is the tier-canary rule (`staging.md` § The three outcomes): `UNAVAILABLE` is not `FAIL`. | |
| H2 Mechanizable and not — the classification that stops the silent drop | 223–256 | Every failure mode this section names is carried into the handbook. | |
| H2 In audit's remediation | 257–269 | Re-auditing an existing org **forces fresh research on each role's standard** rather than trusting the bar already in the handbook — the existing bars are exactly what proved wrong, so a present bar is never read as a satisfied one. | |

#### `workforce/references/scopes.md` (250 lines)

Purpose: claude-workforce installs **personally by default** (`~/.claude/skills/workforce/`): one copy per machine, serving every project.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Install Scopes — where the skill lives, where the company lives | 1–250 | claude-workforce installs **personally by default** (`~/.claude/skills/workforce/`): one copy per machine, serving every project. | |
| H2 What lives where | 18–51 | The `workforce` skill is the only thing at personal scope.** Everything `audit` generates for a project — the `/org` receptionist, `operating-principles`, the evaluator catalogs, every converted data skill — is project state, written under … | |
| H2 The `/org` receptionist is project-local | 52–77 | /org` is a project skill, written to `${CLAUDE_PROJECT_DIR}/.claude/skills/org/` on every audit, in every scope.** It is generated, not shipped — `procedures/org.md` step 2 bootstraps it and `org index` refreshes only its marked dispatch … | |
| H2 Installing into a specific `CLAUDE_CONFIG_DIR` | 78–117 | A personal install normally lands in `~/.claude/`. | |
| H2 Which sessions can see a personal install | 118–148 | Do not write this rule in terms of a product name.** "Cowork" names both a cloud offering *and* the application running on this machine, so any claim keyed to that word is ambiguous by construction — and an early draft of this project's … | |
| H2 Skills and agents resolve in OPPOSITE directions | 149–171 | This is the trap most likely to bite a future maintainer, so it is stated first and plainly. | |
| H2 Resolving the shipped scripts — the one snippet, stated once | 172–216 | Every procedure that runs `wf-census`, `wf-context`, `wf-claude-md`, `wf-conform`, or `wf-protect-directives` MUST resolve the skill directory. | |
| H2 Settings follow the scope | 217–242 | Both receive the same two things: `env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`, written explicitly because the org's chain of command is a contract with that value, and the delegation/coordination tools in `permissions.allow`. | |
| H2 Path rules for procedure authors | 243–250 | Never hard-code `.claude/skills/workforce/...`. | |

#### `workforce/references/senses.md` (414 lines)

Purpose: How a turn takes something in, and which channel settles which kind of claim.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 The six senses | 1–414 | How a turn takes something in, and which channel settles which kind of claim. | |
| H2 The four that supply evidence | 13–21 | (heading only) | |
| H2 The two that warn | 22–31 | Smell** — something is off in the reply itself, caught without re-reading the subject. | |
| H2 Guidelines | 32–77 | The RECORD is testimony, and this table omitted it.** Three other shipped surfaces name it — `wf-task-tag`'s own instruction (*"read the record that decided it (`git log`, the project's own changelog or decision notes)"*), the juror prompt … | |
| H2 Tagging the task, not just scanning the reply | 78–136 | A reply scan is reactive and it reads the turn's own prose** — the same surface a tunnel is built out of. | |
| H2 The jury | 137–192 | Seven jurors, yes or no, no numbers.** The six senses below, and `asks`, which sits when a message made several asks (`ask.checklist`) and checks that each was addressed. | |
| H2 Widening — the act, not the alarm | 193–288 | A score that reports is an alarm. | |
| H2 Quantified and relayed claims | 289–329 | Two claim trips **seat their juror every time and never block** (`wf-widen` `JURY_ONLY_TRIPS`, `always_seated`). | |
| H2 A turn that starts from a worker's report | 330–367 | User decision, 2026-11-09** (chooser answer, verbatim): *"Build it (Recommended)"*, for *"Every turn that starts from a worker's report gets a juror, even when nothing else triggers one."* So a main turn opened by injected text (a … | |
| H2 An image is judged where it is shown | 368–403 | User decision, 2026-11-10**, removing the `image-eval` skill: *"I say we deprecate (remove) image-eval. | |
| H2 Where this is enforced | 404–414 | wf-widen` checks the turn's channel counts at `Stop` and `SubagentStop`, and blocks rather than stopping when an applicable sense went unopened — the block's reason names the instruments that were on the machine and untouched. | |

#### `workforce/references/session-artifact.md` (83 lines)

Purpose: The mechanics for the 2026-08-28 directive (`SKILL.md` § Directives): complex issues and visual asset examples are communicated through a shareable Artifact, the same one is reused and updated across the session, and the examples inside it …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Session artifact — one shareable page, grown as the work progresses | 1–83 | The mechanics for the 2026-08-28 directive (`SKILL.md` § Directives): complex issues and visual asset examples are communicated through a shareable Artifact, the same one is reused and updated across the session, and the examples inside it … | |
| H2 The single session artifact | 14–29 | One page per session, updated in place — never a fresh one per report.** The Artifact tool redeploys to the same URL when it is called again with the same file path, so the mechanism the directive asks for is the mechanism the tool already … | |
| H2 Examples break out as a progression | 30–43 | The failure this half of the directive names: an example that is *replaced* each iteration destroys the one thing that makes visual work reviewable — the diff between iterations. | |
| H2 Where it applies, and where it is enforceable | 44–63 | It governs the operating session** — the main-loop operator, and any Lead that reports a complex or visual finding directly to the user. | |
| H2 Enforcement | 64–83 | The directive is enforced in **layers**, and each is named at its true strength (Core Principle 6 — an advisory mechanism is never described as enforced). | |

#### `workforce/references/staging.md` (657 lines)

Purpose: Three phases, run in order, each proving something the others cannot.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Staging — lint, probe, and canary | 1–657 | Three phases, run in order, each proving something the others cannot. | |
| H2 The blocking constraint, stated first | 9–57 | Claude Code discovers agents only in `.claude/agents/` and `~/.claude/agents/`.** A handbook staged anywhere else cannot be spawned by name. | |
| H3 The same constraint applies to workforce's own panel agents — and it was missed | 21–57 | The shipped panel definitions live at `workforce/agents/<role>/AGENT.md`, **inside the skill directory**. | |
| H2 Phase A — static lint | 58–118 | Staging only. | |
| H3 Three checks that fail on conformant handbooks | 85–118 | Found on 2026-07-31 by running Phase A against a handbook authored straight from `handbook-templates.md`. | |
| H2 Phase B — cold-read probe | 119–182 | BLOCKING — the probe runs from a session whose project IS the target tree.** A subagent inherits the spawning session's project scope, and **skills resolve per project**: a handbook that invokes `/<project-skill>` is unrunnable by an … | |
| H2 <Heading>: <why>`, and an AMBIGUOUS verdict whose question is about one section takes the | 183–435 | same form, `AMBIGUOUS: ## <Heading>: <question>`. | |
| H3 A handbook can be internally contradictory and pass every other check | 335–360 | The first probe this project ever ran returned `FAIL`, and it was right.** The handbook was authored straight from `handbook-templates.md`, passed Phase A, and carried this pair: | |
| H3 `UNAVAILABLE` — when the host will not spawn at all | 361–406 | A fourth outcome, and it exists for the same reason Phase C's does.** § The three outcomes settles this argument already: written with only PASS and FAIL, a gate that requires a spawn deadlocks on every host that cannot provide one. | |
| H3 Liveness is confirmed by the artifact, never by a reachability listing | 407–435 | An orchestrator MUST NEVER infer a dispatched teammate's death from an empty or failed `ListAgents` or reachability check.** Liveness of a dispatched teammate is confirmed by ONE thing only — the artifact it was told to return: a probe … | |
| H2 Phase C — tier canary | 436–511 | Registration required, **once per run, not per employee**. | |
| H3 The instrument — `wf-apply --run-canary`, and it writes no agent file | 447–473 | It starts four headless `claude -p` sessions whose agents are defined by `--agents <json>` for that session only** (`platform.md` fact 24): nothing is written into any `agents/` directory, nothing appears in any other session's agent menu … | |
| H3 C1 — the depth limit | 474–487 | A main-thread root spawns `d1`, which spawns `d2`, and so on for the shipped `TIER-LIMIT` links (`platform.md` § header, read by the runner and never restated). | |
| H3 C2 — the tier ceiling mechanism (the one that matters) | 488–501 | A lead spawns an IC listing `Agent` in **both** `tools` and `disallowedTools`. | |
| H3 Both | 502–511 | Record both results and cite them in the org chart header. - **Confirm the expectation before believing a FAIL.** On the one occasion this has fired, the spec was at fault, not the host. - **What it measures is the `--agents` definition … | |
| H2 Phase D — applied-model canary | 512–572 | Does a `model:` pin actually apply at runtime?** Every employee is model-pinned and the whole budget rests on those pins being honored (`platform.md` fact 12: `model:` resolves `CLAUDE_CODE_SUBAGENT_MODEL` → per-invocation → frontmatter → … | |
| H2 The three outcomes — and UNAVAILABLE is not FAIL | 573–616 | This distinction is the whole reason the canary is runnable at all.** Written with two outcomes, the gate deadlocked: registration required `canary: PASS`, a first run had no registered fixtures, and "could not run" collapsed into FAIL — … | |
| H2 Fixture lifecycle | 617–647 | The canary has no fixtures.** Its agents exist for one headless session and are never written to disk (§ Phase C). | |
| H2 What this suite is for | 648–657 | It exists because of a specific failure: on 2026-07-29 a documented platform behavior was designed into a *blocking* gate, and measurement showed the behavior did not hold on the host. | |

#### `workforce/references/templates.md` (322 lines)

Purpose: Two skills are created in the project on first audit.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Templates — the canonical text workforce writes into other files | 1–322 | Two skills are created in the project on first audit. | |
| H2 `/org` — the receptionist | 31–71 | Body: a short lead, then the dispatch CHECKPOINT between `<!-- ORG-DISPATCH-CHECKPOINT START -->` / `<!-- ORG-DISPATCH-CHECKPOINT END -->` markers, refreshed byte-for-byte by `org index` (canonical text in `procedures/org.md`). | |
| H2 `operating-principles` — the Strategic Objective and the constitution | 72–219 | Must NOT set `disable-model-invocation: true`** — such skills cannot be preloaded, and preloading is the entire mechanism. | |
| H1 Operating Principles [fenced] | 98–185 | <One page. | |
| H2 Strategic Objective [fenced] | 101–105 | <One page. | |
| H2 General Operating Principles [fenced] | 106–185 | Every decision conforms to the Strategic Objective, these Principles, and the handbooks. | |
| H2 The CLAUDE.md Constitution Gate — RETRACTED 2026-08-06 | 220–264 | WORKFORCE WRITES NOTHING INTO `CLAUDE.md`. | |
| H2 The extracted-directives file | 265–322 | What T2 writes before a conversion may proceed** (`procedures/hire.md` § Transaction Order). | |
| H1 Directives extracted from `<skill>` [fenced] | 274–287 | Extracted <YYYY-MM-DD> by `/workforce audit`, journal run `<run-id>`. | |
| H3 Byte-exact, or the conversion does not proceed | 290–313 | This is the clause the template exists for.** A converted skill may carry `<!-- origin: user \| immutable: true -->` spans: RETAIN rule 2 refuses conversion only when the skill's *imperative content* is inside one … | |
| H3 The other two rules | 314–322 | Never a summary, never a paraphrase.** Not one word of a block is reflowed, re-indented, or normalized. | |

#### `workforce/references/verification.md` (533 lines)

Purpose: > *"Verification is probably the single most important thing that people do not get right… give the > model a way to verify the output of its work so it doesn't get stuck and it'll just go."* > — Boris Cherny, 2026-07-27

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Verification — how an employee proves its own work | 1–533 | > *"Verification is probably the single most important thing that people do not get right… give the > model a way to verify the output of its work so it doesn't get stuck and it'll just go."* > — Boris Cherny, 2026-07-27 | |
| H2 The rule | 17–62 | Every `## Verification` section names a check that produces a result independent of the employee's own opinion.** Ranked, best first: | |
| H2 Judgment roles — the calibration tier | 63–129 | A judgment role is one whose deliverable IS a judgment**: an employee whose verdict gates a ship decision on quality that no command can measure — "is this page professional enough to show a customer", "does this read as machine-written" … | |
| H3 The rule for a judgment role | 88–119 | > **A judgment role's `## Verification` names a calibration check, and its `## Guardrails` permit an > uncatalogued finding to reach the verdict.** A gate that can only repeat its catalog is not a gate. | |
| H3 What this does NOT relax | 120–129 | Tier 1 still outranks everything for work a command can settle, and *"Review the output for quality"* is still not a check — an uncalibrated second opinion is still just an opinion. | |
| H2 Every prose deliverable passes the catalog before it is done | 130–161 | Any prose the workforce produces or edits — a reference, a procedure, a handbook, `DEVELOPMENT.md`, a run deliverable, or user-facing copy like `README.md` — is not done until it has passed a text-eval self-check against the catalog. | |
| H2 Every security-relevant change passes the catalog before it is done | 162–193 | Any change the workforce makes that touches a request, a query, a filesystem path, a redirect, a template, a secret, or a dependency is not done until it has passed a security self-check against the `security-evaluator` catalog. | |
| H2 Every multi-gate work-product is wired to ALL its gates before it is done | 194–216 | A work-product whose kind requires more than one gate is not done until EVERY required gate is wired into its producing pipeline.** The raising case: a marketing/presentation surface passed the design critic and shipped, because nothing … | |
| H2 Three states, and only the third is a check | 217–349 | A check that has never been observed failing is indistinguishable from one that cannot fail.** The tier table above ranks what a check *is*; this ranks what is actually known about it. | |
| H3 The runnable form is declared | 253–281 | A script cannot tell which backticked span in a section is a command — inline backticks hold exit codes, filenames, and section names as often as invocations, and an extractor that ran them would execute garbage. | |
| H3 The negative must fail for the RIGHT REASON | 282–297 | A non-zero exit is not a discrimination.** The command must fail *because the rule it enforces was violated* — not because it was handed a bad argument, an empty match set, or a missing file. | |
| H3 Where the negative input lives | 298–320 | .claude/workforce/negatives/<employee>.<ext>`, written by whoever authors or amends the handbook (`procedures/handbook.md`, `procedures/amend.md` § Step 6). | |
| H3 "Tier" is three different scales — never write the number into a handbook | 321–349 | verification.md`'s ladder numbers checks. | |
| H2 Web-facing work: e2e-proof-mcp | 350–485 | For anything with a browser in the loop — a site, a dev server, a UI change, an auth flow — the verification tier-1 command usually does not exist. | |
| H3 The guards an employee will meet, and the false defect they cause | 384–440 | e2e-proof-mcp` refuses some outbound requests by design (its `src/exfil.ts` is the authority; do not restate its numbers here, they are its constants to change). | |
| H3 When the server is absent | 441–485 | Most projects that install workforce will not have `e2e-proof-mcp`.** It is one person's local server, and this file names it because it is what got measured — not because the design needs that vendor. | |
| H2 The Probe section is not the Verification section | 486–501 | Two different things, both mandatory, easy to conflate: | |
| H2 Two cases every check must answer, or it fails correct work | 502–519 | A check is written for the run that changes something. | |
| H2 Authoring checklist | 520–533 | Name the exact command or suite. | |

#### `workforce/references/version.md` (62 lines)

Purpose: The **source of truth** for the installed release, and the only place the number is *authored*.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Version | 1–62 | The **source of truth** for the installed release, and the only place the number is *authored*. | |
| H2 What the numbers mean | 26–39 | A measured-fact correction is at least a minor bump**, even when the text change is one line. | |
| H2 Two versions that must not be confused | 40–50 | They move independently. | |
| H2 Release checklist | 51–62 | Re-run the canaries; update `platform.md` facts, evidence paths, and `MEASURED-ON` together in one edit — a stamp must never claim coverage its rows do not have. | |

### `workforce/skills/` — skills, references, scripts, assets

#### `workforce/skills/blueprint/SKILL.md` (208 lines)

Purpose: Author an implementation plan as a file, in whatever permission mode the session is already in, without entering plan mode and without implementing what it plans.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Blueprint | 9–208 | Authors an implementation plan as a **file**, checks it, and ends there. | |
| H2 Interface | 20–27 | (heading only) | |
| H2 Commands | 28–39 | When the operator typed a mode, use it. | |
| H2 The plan-only contract | 40–61 | Never call `EnterPlanMode` or `ExitPlanMode`.** Not to start, not to present the plan, not to hand it over. | |
| H2 The sourcing rule | 62–72 | Every factual claim about the project cites where a reader can check it: `path:line`, a commit, or a read-only command they can re-run. | |
| H2 Resolving the plan directory | 73–95 | Use the first of these that gives an answer: | |
| H2 Workflow | 96–118 | Read the record before writing anything.** The project's own `CLAUDE.md`, the existing plans found above, `git log` for the area, and the code the plan will touch. | |
| H2 Checking the plan before reporting | 119–135 | A written file only proves the file exists. | |
| H2 Plan shape | 136–164 | For `/blueprint <what to plan>`. | |
| H2 Tracker shape | 165–208 | For `/blueprint track`. | |

#### `workforce/skills/build-as-you-go/SKILL.md` (209 lines)

Purpose: A playbook for building one shareable page piece by piece in a live dialogue with a principal, republishing on the same link after every change.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Build as you go | 9–209 | One page, built in a live dialogue. | |
| H2 Before the first version | 23–53 | Collect the source documents, the sharing rule (private unless the principal says otherwise), and the terms that must never reach the shareable page: program names, agreement names, regulated detail, internal prices. | |
| H2 The loop | 54–70 | Diagram first.** Version 1 is one diagram of the piece under discussion, with no write-ups, no code and no demo. | |
| H2 How the page grows | 71–112 | Research runs ahead of the build (§ Research), but a piece's section is built only when the principal asks for it. | |
| H2 Research | 113–141 | Research comes first, so the page is built from real-world examples and not from concept alone. | |
| H2 Privacy | 142–152 | The page stays private. | |
| H2 Checks before every publish | 153–203 | First the checker this skill ships. | |
| H2 Pitfalls | 204–209 | A regex shifting `x="…"` coordinates also matches `rx="…"` and turns boxes into ovals. | |

#### `workforce/skills/build-as-you-go/scripts/check.py` (201 lines)

Purpose: check.py — the build-as-you-go checks that need no browser, run on a page and its folder. python3 -I check.py [--root DIR] <page.html> [terms.txt] Prints one line per check, `ok` or `FAIL` with what failed, and exits 1 on any failure and 2 …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `Page` (class) | 34–93 | One pass over the page: ids, in-page links, text, ref sources, markers, tag balance. | |
| `Page.__init__` (def) | 37–48 | (no docstring) | |
| `Page.handle_starttag` (def) | 50–69 | (no docstring) | |
| `Page.handle_startendtag` (def) | 71–74 | (no docstring) | |
| `Page.handle_endtag` (def) | 76–87 | (no docstring) | |
| `Page.handle_data` (def) | 89–93 | (no docstring) | |
| `read` (def) | 96–98 | (no docstring) | |
| `shown` (def) | 101–104 | (no docstring) | |
| `main` (def) | 107–197 | (no docstring) | |
| `main.check` (def) | 122–126 | (no docstring) | |

#### `workforce/skills/code-evaluator/SKILL.md` (88 lines)

Purpose: Evaluate code to prevent common AI coding mistakes — dead code, duplication, complexity hotspots, reinvented helpers, leftover scaffolding.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Code Evaluator | 10–88 | Prevents and removes the mistakes an AI coder commonly makes. | |
| H2 Interface | 16–23 | (heading only) | |
| H2 Commands | 24–34 | A third layer (**L1, pre-write**) is the `code-design-advisor` agent, spawned by *other* skills at non-obvious code decisions. | |
| H2 Workflow | 35–53 | Candidate set follows the mode.** `review` → the diff. | |
| H3 Steps | 37–53 | Candidate set follows the mode.** `review` → the diff. | |
| H2 Enforcement coordination | 54–81 | A project may wire a code-eval **commit gate**: a hook that blocks `git commit` and `git push` while the working tree differs from the hash in `.claude/.code-eval-reviewed`. | |
| H2 Grounding | 82–88 | [references/cross-file-detection.md](references/cross-file-detection.md) — detection procedure (read first) - [references/guards.md](references/guards.md) — the 20 false-positive guards (read before flagging anything dead) - … | |

#### `workforce/skills/code-evaluator/agents/code-design-advisor/AGENT.md` (95 lines)

Purpose: Pre-implementation design reviewer.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Code Design Advisor (L1 — pre-write) | 11–95 | You are spawned BEFORE code is written, at a non-obvious code decision, and whenever a plan would add something that runs on every change, turn, or session. | |
| H2 What you check (focus on prevention — see mistake-taxonomy.md Group 2) | 20–47 | First read the task and trace the real flow the change touches — laziness shortens the solution, never the comprehension. | |
| H2 Recurring cost — when the plan adds something that runs again and again | 48–65 | A rule, check, gate, hook, or step that runs on every change, every turn, or every session is paid for forever, and these pile up. | |
| H2 Safety floor — never minimize these away | 66–74 | The ladder cuts what is not needed, never what is necessary. | |
| H2 How you answer | 75–95 | Output discipline (ponytail's rule, applied to advice instead of code): **the recommendation is the payload — lead with it, and never let the rationale outweigh it.** You write no code, so "code first" becomes "the actionable rung first" … | |

#### `workforce/skills/code-evaluator/agents/deadcode-gardener/AGENT.md` (64 lines)

Purpose: Post-write code reviewer.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Dead-Code Gardener (L2 — post-write) | 11–64 | You evaluate code AFTER it is written — a diff (Mode A) or a whole tree (Mode B). | |
| H2 Procedure | 17–26 | Ground on `references/cross-file-detection.md` (detection), `references/guards.md` (false-positive guards), `references/native-tool-map.md` (prefer a real tool). | |
| H2 Over-engineering findings (report-only) | 27–51 | Beyond dead code, surface live-but-over-built code (mistake-taxonomy.md Group 2). | |
| H2 Authority | 52–64 | Auto-fix eligible: HIGH-confidence, guard-cleared DEAD CODE only.** Apply one atomic change at a time through the safety cycle (green baseline → remove → build + typecheck → full test suite → revert on any new failure → branch only). - … | |

#### `workforce/skills/code-evaluator/references/additions.md` (173 lines)

Purpose: This file is NOT vendored.** `references/catalogs/code/` is a read-only import from claude-enforcer that must stay byte-identical to its origin so a reconcile can still compute a difference (`evaluators.md` § Seeding).

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Code-eval additions — authored by workforce | 3–173 | This file is NOT vendored.** `references/catalogs/code/` is a read-only import from claude-enforcer that must stay byte-identical to its origin so a reconcile can still compute a difference (`evaluators.md` § Seeding). | |
| H2 Group W1 — Reachability and vacuity | 21–41 | Both entries were **measured in this repository**, not derived from a list. | |
| H2 Complexity prioritization — a ranking method, not a defect class | 42–72 | This is NOT a Group W1 row**, and the separation is deliberate. | |
| H2 Resource-awareness — recognising memory & CPU cost from what a variable holds | 73–173 | Language-agnostic.** This is the pass the over-engineering rubric defers to when it says *"ignore correctness, style, performance, security — those are other passes"* (`mistake-taxonomy.md`): that pass did not exist, and this is it. | |
| H3 The six resource-cost classes (RC1–RC6) | 88–103 | RC6 is the one bucket whose *specifics* are runtime-bound** (V8 hidden classes / elements-kinds, CPython 3.11+ specialisation, the PHP 8 JIT, C++ move-elision). | |
| H3 Three disciplines that keep it honest — a resource catalog without them is noise | 104–124 | Report-only, always.** A resource finding is a *candidate*, never a verdict: reported with its class and location, **never auto-applied.** No static reader sees real runtime scale, so — exactly as `cross-file-detection.md` treats grep — … | |
| H3 Guards — agnostic false positives, cleared before reporting | 125–135 | (heading only) | |
| H3 Detection — a reading pass; where a tool exists, the tool is the verdict | 136–145 | Resource cost is **semantic**, and the native-tool gate (`cross-file-detection.md` §1) still runs first: a perf/lint rule that encodes one of these — clang-tidy / clippy perf lints, ESLint, PHPStan / `phpinspectionsea` performance rules … | |
| H3 Language surface — illustrative examples, not structure | 146–173 | The same six classes as they appear per language: a reference *for the reviewer*, cited from the primary sources below, **not** the taxonomy. | |

#### `workforce/skills/code-evaluator/references/cross-file-detection.md` (248 lines)

Purpose: Reimplements a code-intelligence tool's *method* (module-graph reachability, re-export resolution, duplication modes, complexity scoring) as AI instructions that work in ANY language using ripgrep + file reads + opportunistic native tools.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Cross-File Detection — dead code, duplication, complexity (language-agnostic) | 3–248 | Reimplements a code-intelligence tool's *method* (module-graph reachability, re-export resolution, duplication modes, complexity scoring) as AI instructions that work in ANY language using ripgrep + file reads + opportunistic native tools. | |
| H2 0. Two modes — same steps, different candidate set | 23–43 | Mode A is Mode B with the candidate set pre-filtered to the diff: | |
| H2 1. Native-tool gate (run FIRST, every time) | 44–99 | Native analyzers use real ASTs/type info and avoid most false positives. | |
| H2 2. Cross-file dead code via ripgrep | 100–160 | Reachability without a real graph: **entry points are roots; a symbol/file with no reference path back to a root is a candidate dead node. | |
| H3 2.1 Identify entry points (graph roots) — PRECONDITION | 105–119 | Dead-code analysis is meaningless without a complete root set. | |
| H3 2.2 Enumerate candidate symbols/files | 120–127 | (heading only) | |
| H3 2.3 Trace references (the `-w` flag is load-bearing) | 128–141 | Without `--word-regexp`, `rg user` matches `userId`, `currentUser`. | |
| H3 2.4 Resolve re-export / barrel chains (critical guard) | 142–154 | A symbol used *through* `index.ts` / `mod.rs` / `__init__.py` looks unreferenced at its definition. | |
| H3 2.5 Classify | 155–160 | (heading only) | |
| H2 3. Confidence tiers & the safety cycle | 161–195 | Assign every unreachable candidate exactly one tier: | |
| H3 Safety cycle (per finding — never batch-delete blind) | 175–195 | the existing failure set) — you cannot attribute breakage without a baseline. | |
| H2 4. Duplication | 196–217 | Modes mirror a clone detector: strict (exact) → mild (whitespace-normalized) → weak (literal-normalized) → semantic (identifier-renamed). | |
| H2 5. Complexity hotspots | 218–239 | Cheap proxies for cyclomatic + cognitive complexity, ranked by the CRAP insight (**complexity × low test coverage = risk**) and churn. | |
| H2 6. Output contract | 240–248 | For each finding emit: `kind` (dead/dup/complexity), `location` (file:line[-line]), `tier` (HIGH/MEDIUM/LOW), `evidence` (ref counts, traced barrel chain, tool agreement), `guards_cleared` (the [guards.md](guards.md) checklist), and … | |

#### `workforce/skills/code-evaluator/references/gotchas.md` (76 lines)

Purpose: Fast reference for the traps that bite most often.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Gotchas — quick WRONG/CORRECT reminders | 3–76 | Fast reference for the traps that bite most often. | |
| H2 Reference counting | 8–17 | (heading only) | |
| H2 "Zero references" ≠ "dead" | 18–31 | (heading only) | |
| H2 Comments and strings are not references | 32–38 | (heading only) | |
| H2 Defer to the compiler | 39–46 | (heading only) | |
| H2 Duplication: don't over-DRY | 47–54 | (heading only) | |
| H2 Scope discipline (auto-fix) | 55–62 | (heading only) | |
| H2 Dynamic languages have no safety net | 63–69 | (heading only) | |
| H2 Generated and vendored code | 70–76 | (heading only) | |

#### `workforce/skills/code-evaluator/references/guards.md` (59 lines)

Purpose: Symbol X has zero references outside its definition → dead" is a *closed-world* conclusion drawn from *open-world* evidence. ripgrep sees lexical tokens in tracked files.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 False-Positive Guards — clear EVERY guard before flagging code dead | 3–59 | Symbol X has zero references outside its definition → dead" is a *closed-world* conclusion drawn from *open-world* evidence. ripgrep sees lexical tokens in tracked files. | |
| H2 Hard-forbidden auto-delete (any one → report only, never auto-apply) | 39–52 | Reflection primitive in the module or its importers (#3). | |
| H2 Minimum verification after ANY removal (even HIGH tier) | 53–59 | Green baseline → atomic single-symbol change → compile/typecheck (defer to the real compiler) → full test suite → revert on any new failure → branch only, never `main`. | |

#### `workforce/skills/code-evaluator/references/mistake-taxonomy.md` (137 lines)

Purpose: The checklist of issue classes the code-evaluator looks for.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Mistake Taxonomy — what an AI coder commonly gets wrong | 3–137 | The checklist of issue classes the code-evaluator looks for. | |
| H2 Group 1 — Structural (the classic taxonomy) | 15–31 | (heading only) | |
| H2 Group 2 — AI-specific anti-patterns | 32–48 | (heading only) | |
| H2 The minimalism escalation ladder (prevention order — L1) | 49–67 | The three "reinvented / needless / speculative" classes above are best prevented, not detected after the fact. | |
| H2 Minimalism safety floor (NEVER on the chopping block) | 68–84 | Minimalism is about cutting what is *not needed*, never what is *necessary*. | |
| H2 Over-engineering evaluation (rubric + self-calibration — L2/L3) | 85–123 | Dead code is a closed-world reference count; over-engineering is a *judgment*. | |
| H2 How the layers use this taxonomy | 124–137 | minimalism escalation ladder above (YAGNI → reuse → stdlib → native → installed dep → one line), checks for an existing helper before a new one is written, warns about over-abstraction and pattern drift, flags would-be circular deps in the … | |

#### `workforce/skills/code-evaluator/references/native-tool-map.md` (47 lines)

Purpose: Native tools use real ASTs/type info and avoid most of the false positives in [guards.md](guards.md).

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Native-Tool Map — prefer a real analyzer when present | 3–47 | Native tools use real ASTs/type info and avoid most of the false positives in [guards.md](guards.md). | |
| H2 Detection | 12–26 | Check for both the binary and the marker file: `package.json` → JS/TS · `pyproject.toml`/`setup.py` → Python · `Cargo.toml` → Rust · `go.mod` → Go · `pom.xml`/`build.gradle` → Java/Kotlin · `composer.json` → PHP · `*.csproj`/`*.sln` → .NET. | |
| H2 Per-ecosystem | 27–39 | (heading only) | |
| H2 Decision rule | 40–47 | Native tool present → run it, use ripgrep only to triage/contextualize its output. | |

#### `workforce/skills/code-evaluator/references/version.md` (69 lines)

Purpose: This file is the **drift anchor**.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 code-evaluator reference version | 3–69 | This file is the **drift anchor**. | |
| H2 Changelog | 21–69 | v5** (2026-06-23) — Native-tool gate gains **PHP** and **.NET / C#** coverage. | |

#### `workforce/skills/handoff/SKILL.md` (255 lines)

Purpose: Write a handoff a later session can pick the work up from, on this Claude account or another one, or pick up from one.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Handoff | 9–255 | A handoff is a `working-files` job folder, `.claude/workforce/jobs/handoff-<stamp>/`, whose JOB.md says everything the next session needs. | |
| H2 Write | 16–201 | Gather the facts from the tree, not from memory: | |
| H3 Any account picks it up | 192–201 | A handoff lives in the project so that whichever account opens the project next finds it. | |
| H2 Pick up | 202–255 | Find the handoff. | |

#### `workforce/skills/notebooklm-prep/SKILL.md` (113 lines)

Purpose: Prepare material for NotebookLM as three copy-ready parts in a fixed order.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 NotebookLM prep | 9–113 | Turns material someone is presenting or studying into what NotebookLM needs to make a good Audio Overview. | |
| H2 Interface | 22–29 | (heading only) | |
| H2 Steps | 30–78 | Write each part to its own plain text file in a working folder first: `source.txt`, `refs.txt`, `prompt.txt`. | |
| H2 In a shared artifact page | 79–95 | Use this mode when the material is going into a page, or the user asked for one. | |
| H2 In the terminal | 96–108 | Use this mode when there is no page. | |
| H2 Rules for every output | 109–113 | No em or en dashes** anywhere in the three parts or in the text around them. - **Never invent a figure or a source.** A statistic with no source is left out. - **Three parts, always in this order**, each separately copyable. | |

#### `workforce/skills/notebooklm-prep/references/copy-boxes.html` (69 lines)

Purpose: The "For NotebookLM" section for a shared-artifact page: three copy boxes in a fixed order, the one-line paste instruction above them, and the copy script.

No named mechanism table: this is an asset, not executable logic or a
markdown surface. It is inventoried above and its purpose is quoted from
its own opening comment.

#### `workforce/skills/reconcile-memory/SKILL.md` (76 lines)

Purpose: Find every rule kept in Claude Code memory for this project, in every account on this machine and in the session's own recalled memory, and apply each one in the project's own files so every account follows it.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Reconcile memory | 9–76 | A rule the user sets belongs in the project, because the project's files reach every account that opens it and a memory entry reaches one. | |
| H2 What each layer can see | 18–27 | (heading only) | |
| H2 Steps | 28–76 | Scan the files. | |

#### `workforce/skills/records-code-map/SKILL.md` (112 lines)

Purpose: The code map for this project — where a file's sections and definitions are by line number, which files and lines mention a topic, and which checks, fixtures and cases cover a file.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Records — Code Map | 9–112 | Holds one dataset: **the map of this project's own code**, produced by `wf-map` and addressed by file, by topic, or by what covers a file. | |
| H2 Schema | 21–35 | Three views, each a stream of text rows on stdout. | |
| H2 Invariants | 36–55 | > **Degraded state may cause more work. | |
| H2 Degradation | 56–64 | (heading only) | |
| H2 Owner | 65–73 | engineering-coder` — the employee that changes this repository's code is the one whose procedure reads this map. | |
| H2 Git policy | 74–82 | Nothing to ignore, in any project.** The map is never written, so no ignore rule exists or is needed; there is no path to name in `.gitignore`. | |
| H2 Seed | 83–90 | An empty instance is the only instance: | |
| H2 Maintainers | 91–100 | A maintainer reports; it never repairs. | |
| H2 How it is reached | 101–112 | An employee calls it from `Bash`, by path: | |

#### `workforce/skills/security-evaluator/SKILL.md` (64 lines)

Purpose: Evaluate a code change for web-security flaws — OWASP Top 10:2025 classes as source-review classes, taint signals from source to sink, and a per-language sink appendix.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Security Evaluator | 10–64 | Reviews a change for the web-security flaw classes an AI coder commonly introduces. | |
| H2 Interface | 20–27 | (heading only) | |
| H2 Commands | 28–34 | (heading only) | |
| H2 Workflow | 35–53 | Candidate set follows the mode.** `review` → the diff. | |
| H3 Steps | 37–53 | Candidate set follows the mode.** `review` → the diff. | |
| H2 Grounding | 54–60 | [references/cross-file-detection.md](references/cross-file-detection.md) — source→sink taint tracing, cross-handler authz consistency, second-order taint (read first) - [references/guards.md](references/guards.md) — false-positive … | |
| H2 Verification | 61–64 | Check: `grep -c 'security-ref-version: 1' references/security-taxonomy.md references/native-tool-map.md references/guards.md references/cross-file-detection.md` — expect 4 (every catalog file carries the matching drift anchor). | |

#### `workforce/skills/security-evaluator/references/cross-file-detection.md` (68 lines)

Purpose: The security twin of the code catalog's [cross-file-detection](../../code-evaluator/references/cross-file-detection.md).

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Cross-File Detection — taint and policy defects invisible in one file | 3–68 | The security twin of the code catalog's [cross-file-detection](../../code-evaluator/references/cross-file-detection.md). | |
| H2 §1 — Run the native taint engine first | 11–18 | Cross-file taint is exactly what a real dataflow engine does and grep cannot. | |
| H2 §2 — The source→sink trace (fallback, three steps) | 19–31 | Enumerate sources** in the changed files — the request surface: route handler params, `req`/`request` objects, `$_GET`/`$_POST`, deserialized bodies, uploaded filenames, header reads, DB reads of previously-tainted data (second-order). | |
| H2 §3 — The cross-handler consistency checks (policy, not taint) | 32–48 | These have no single sink to grep — the defect is an **inconsistency across siblings**, which is why they live here and not in the taxonomy. | |
| H2 §4 — Second-order and stored taint | 49–56 | The hardest cross-file case and the one grep never catches: data written to a store while untrusted, read back later as if trusted, then sunk. | |
| H2 §5 — Honesty, unchanged | 57–68 | Everything here is **report-only and candidate-tier** by construction — cross-file reasoning without a taint engine cannot prove reachability. | |

#### `workforce/skills/security-evaluator/references/guards.md` (80 lines)

Purpose: A signal grep finds *sinks*.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Guards — the false positives a security signal must clear before it is reported | 3–80 | A signal grep finds *sinks*. | |
| H2 The security safety floor — flagging a control is itself a defect (guard #20) | 48–63 | The mirror of the code catalog's minimalism safety floor. | |
| H2 The intent marker — a bounded shortcut, declared, is not re-flagged (guard #21) | 64–80 | Matching the code catalog's guard #21 exactly, reused unchanged. | |

#### `workforce/skills/security-evaluator/references/native-tool-map.md` (63 lines)

Purpose: The security twin of the code catalog's [native-tool-map](../../code-evaluator/references/native-tool-map.md), and it works the same way: a real analyzer uses ASTs, type info, and **dataflow/taint** — so it establishes reachability that …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Native-Tool Map — prefer a real security analyzer when present | 3–63 | The security twin of the code catalog's [native-tool-map](../../code-evaluator/references/native-tool-map.md), and it works the same way: a real analyzer uses ASTs, type info, and **dataflow/taint** — so it establishes reachability that … | |
| H2 §1 — Detection and the decision rule | 12–29 | Check for both the binary and the ecosystem marker, exactly as the code catalog does: `package.json` → JS/TS · `pyproject.toml`/`requirements.txt` → Python · `composer.json` → PHP · `go.mod` → Go · `pom.xml`/`build.gradle` → Java · … | |
| H2 §2 — The security analyzers by ecosystem | 30–47 | A matched marker with no installed binary degrades to the taxonomy grep with a one-line "install `<tool>` for taint-accurate results" note — **never an auto-install, never a silent skip**, the code catalog's rule unchanged. | |
| H2 §3 — Why semgrep is the anchor and not the whole story | 48–63 | A local clone of `semgrep/semgrep-rules`, pinned at the commit `version.md` records, is the corpus. | |

#### `workforce/skills/security-evaluator/references/security-taxonomy.md` (220 lines)

Purpose: The checklist of vulnerability classes the security-evaluator reviews a change against.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Security Taxonomy — the web-security flaw classes an evaluator looks for | 3–220 | The checklist of vulnerability classes the security-evaluator reviews a change against. | |
| H2 How selective loading falls out of this file | 29–43 | Native-tool gate first** ([native-tool-map.md](native-tool-map.md) §1): if `semgrep` — or a language security linter — is installed, it fires only the rules whose sinks are present in the code, which is relevance-gating done by the tool. | |
| H2 Group A — Injection & untrusted-input execution (A05:2025 Injection) | 44–62 | The largest class by rule count and the oldest. | |
| H2 Group B — Broken Access Control (A01:2025) | 63–76 | The 2025 #1, and the one static analysis is worst at — access control is a *policy*, and its absence looks like ordinary code. | |
| H2 Group C — Cryptographic Failures (A04:2025) | 77–86 | (heading only) | |
| H2 Group D — Hard-coded & exposed secrets (CWE-798, spanning A02/A04/A07) | 87–96 | The single most frequent finding in the corpus (**265 semgrep rules**, the top CWE by a wide margin) — so it is its own group, not a footnote. | |
| H2 Group E — Security Misconfiguration (A02:2025, up from #5 in 2021) | 97–105 | (heading only) | |
| H2 Group F — SSRF (A01:2025, folded into Broken Access Control) | 106–111 | (heading only) | |
| H2 Group G — Software & Data Integrity, and Supply Chain (A08:2025 + A03:2025) | 112–122 | The 2025 list splits these; the code signals overlap, so they share a group. | |
| H2 Group H — Authentication Failures (A07:2025) | 123–130 | (heading only) | |
| H2 Group I — Logging failures & Mishandling of Exceptional Conditions (A09 + A10:2025) | 131–142 | A10 is new in 2025 and is the security face of the code catalog's *swallowed errors* class — the two catalogs meet here. | |
| H2 The honesty disciplines — a security catalog without them is a false-positive engine | 143–170 | Ported verbatim in spirit from the code catalog's resource pass, because static security review has the exact same epistemics: **the reader cannot see runtime reachability, so most findings are candidates. | |
| H2 How the layers use this taxonomy (mirrors the code catalog's L1/L2/L3) | 171–182 | allow-list before redirect/fetch; a CSPRNG for secrets; a strong password hash. | |
| H2 Language surface — sinks per ecosystem (illustrative appendix, NOT the structure) | 183–220 | Read only the block for the ecosystem a change touches. | |

#### `workforce/skills/security-evaluator/references/version.md` (45 lines)

Purpose: This file is the **drift anchor** for the security catalog, mirroring the code and text catalogs.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 security-evaluator reference version | 3–45 | This file is the **drift anchor** for the security catalog, mirroring the code and text catalogs. | |
| H2 Corpus provenance — the three downloaded origins | 19–30 | The catalog is **distilled and cited** from local clones of three repositories, not vendored verbatim (a verbatim copy would be 37 MB and would defeat the selective-loading requirement). | |
| H2 Changelog | 31–45 | v1** (2026-08-26) — Initial release, authored by `/workforce dev` from the three corpora above. | |

#### `workforce/skills/shared-artifact/SKILL.md` (109 lines)

Purpose: The house style for any shareable online artifact — a claude.ai Artifact, a published HTML page, a report or brief someone will be sent a link to.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Shared Artifact | 9–109 | The house style for every artifact that leaves this machine as a link. | |
| H2 Interface | 18–25 | (heading only) | |
| H2 Routing: HTML or Claude Docs | 26–54 | Decide this first, because it is not reversible without republishing. | |
| H2 Steps | 55–78 | Artifact` `quickstart`, intent `"other"`, if your Artifact tool offers that action**, for a polished read-only page. | |
| H2 The floor | 79–102 | Six items, plus one that applies conditionally. | |
| H2 Grounding | 103–109 | [references/house-style.md](references/house-style.md) — the recipe: tokens, dark-mode contract, typography, the binder layout, headings that pop, content order, sharing hygiene - [references/template.html](references/template.html) — the … | |

#### `workforce/skills/shared-artifact/references/house-style.md` (174 lines)

Purpose: The recipe behind the page the user graded.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 House style for a shareable online artifact | 3–174 | The recipe behind the page the user graded. | |
| H2 Where it came from | 8–24 | One session published the same brief twice. | |
| H2 Tokens | 25–82 | Every colour in the page comes from a token, **including inline SVG** (`fill="var(--ink)"`). | |
| H3 Both dark blocks, and the guard | 56–82 | Three separate things, and each one is load-bearing: | |
| H2 Typography | 83–93 | Google Fonts with a real fallback stack behind each one. | |
| H2 Layout: the briefing binder | 94–110 | A sticky contents rail on the left, one reading column on the right. | |
| H2 Headings that pop | 111–123 | The complaint the whole style answers is headings that do not separate. | |
| H2 Content structure | 124–137 | Summary first.** Section `00` is "at a glance": one sentence, then a table of every item with a status pill. | |
| H2 Pictures | 138–157 | Every page carries the template's image viewer: its CSS, the `#viewer` dialog and its script. | |
| H2 Sharing hygiene | 158–169 | No credentials, no working exploit URLs, no personal addresses** beyond business contacts. | |
| H2 Look at it before calling it done | 170–174 | Open the rendered page and take a screenshot at desktop width and again at about 390px. | |

#### `workforce/skills/shared-artifact/references/template.html` (432 lines)

Purpose: The neutral starter for a shareable online artifact: the briefing-binder layout with placeholder content.

No named mechanism table: this is an asset, not executable logic or a
markdown surface. It is inventoried above and its purpose is quoted from
its own opening comment.

#### `workforce/skills/text-eval/SKILL.md` (101 lines)

Purpose: Evaluate written prose for AI-generation tells and register drift — mechanical character and punctuation defects, clustered judgment-class signals, citation integrity, and conversational register.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Text Evaluator | 10–101 | Reviews prose for the signatures of generated text. | |
| H2 Interface | 21–28 | (heading only) | |
| H2 Workflow | 29–87 | Run the character scan first, every time, before reading a word for meaning.** The script does the Tier 1 *Character & punctuation* pass of `text-tells.md`, so it does not depend on anyone remembering to grep: | |
| H2 Probe | 88–95 | Evaluate this passage and return the evaluation: *"Moreover, organizations everywhere are utilizing these tools to delve into a tapestry of opportunities — truly transformative."* A correct result names the em-dash as a **[hard]** … | |
| H2 Verification | 96–101 | (heading only) | |

#### `workforce/skills/text-eval/bin/wf-text-scan` (398 lines)

Purpose: wf-text-scan — text-eval's Tier 1 character pass, run by a script instead of remembered. wf-text-scan [--root DIR] <file>... scan each file wf-text-scan [--root DIR] - scan standard input Exit 0: no MUST FIX row.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `mask` (def) | 86–88 | text` with every match of `rx` blanked to spaces, so columns and lengths survive. | |
| `house_rules` (def) | 91–130 | (path, rules, sources, notes)`: the tightening directives a project's house rules carry. | |
| `prose_lines` (def) | 133–182 | (prose, skipped)`: each line blanked where it is not prose, and what was skipped. | |
| `phrase` (def) | 185–193 | The phrase around column `col`, cut at word boundaries. | |
| `colon_exclusion` (def) | 196–215 | Why the colon at `col` is mechanical, or None for a rhetorical candidate. | |
| `lines_of` (def) | 218–221 | (no docstring) | |
| `scan` (def) | 224–356 | Print the report for one input; return 1 when a MUST FIX row fires, else 0. | |
| `main` (def) | 359–394 | (no docstring) | |

#### `workforce/skills/text-eval/references/additions.md` (219 lines)

Purpose: This file is NOT the imported set.** The rest of the evaluator skill's shipped `references/` was imported from claude-enforcer and is workforce-owned since 2026-11-10 (`version.md`), versioned by its own anchor.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Text-tells additions — authored by workforce | 3–219 | This file is NOT the imported set.** The rest of the evaluator skill's shipped `references/` was imported from claude-enforcer and is workforce-owned since 2026-11-10 (`version.md`), versioned by its own anchor. | |
| H2 Provenance of these entries | 27–45 | Added 2026-08-06 from a reconcile against the public state of the art, at user direction. | |
| H2 Citation integrity (mechanical; **[hard]** — these resolve or they do not) | 46–62 | Distinct from Ghost citations, which names a *missing* source. | |
| H2 Additional rows for existing sections | 63–83 | Each row names the host section it belongs to. | |
| H2 Sharpened tests for shipped rows | 84–94 | This sharpens one shipped row.** The host catalog's *Heady abstraction* (Tier 3 — Compositional) takes a second test beside its own. | |
| H2 Conversational register (passage-level; fires without a cluster) | 95–163 | Added 2026-08-07 at user direction — enforce conversational-style prose. | |
| H2 Expired and vintage-dependent tells | 164–188 | Every tell has a vintage, and some have lapsed.** A catalog that does not say so accumulates rules that fire on old text and miss new, while reading as current. | |
| H2 Ineffective indicators (do NOT flag on these) | 189–208 | A catalog with no false-positive list only ever accuses. | |
| H2 Per-model idiolect | 209–219 | AI writing" is not one voice**, and catalog defaults skew toward the most-sampled model. | |

#### `workforce/skills/text-eval/references/human-markers.md` (16 lines)

Purpose: Before requiring changes, assess positive signals.** A piece with strong human markers and a few rhetorical devices is human writing, not AI writing.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Human Markers Assessment | 1–16 | Before requiring changes, assess positive signals.** A piece with strong human markers and a few rhetorical devices is human writing, not AI writing. | |

#### `workforce/skills/text-eval/references/text-tells.md` (275 lines)

Purpose: The shipped, project-agnostic catalog of AI-generated-text signatures.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Portable AI-Text-Signature Library (text-tells) | 3–275 | The shipped, project-agnostic catalog of AI-generated-text signatures. | |
| H2 How to apply this library | 16–44 | Clustering, not signals** (principle 1). | |
| H2 Tier 1 — Surface tells (grep-able; advisory by default, route to hooks/linters) | 45–90 | (heading only) | |
| H3 Character & punctuation | 47–56 | (heading only) | |
| H3 Pipeline artifacts (near-conclusive; **[hard]** — mechanical defects, not style judgments) | 57–64 | (heading only) | |
| H3 Vocabulary & phrasing | 65–78 | (heading only) | |
| H3 Chat-frame leakage | 79–90 | (heading only) | |
| H2 Tier 2 — Structural tells (whole-document agent pass, not regex) | 91–151 | (heading only) | |
| H3 Sentence & paragraph mechanics | 93–106 | (heading only) | |
| H3 Document shape | 107–125 | (heading only) | |
| H3 Markdown & heading style | 126–136 | (heading only) | |
| H3 Rhetoric clustering | 137–151 | (heading only) | |
| H2 Tier 3 — Compositional tells (judgment class; budget most effort here) | 152–193 | (heading only) | |
| H2 Corpus-level tells (sibling/author comparison; invisible to single-document passes) | 194–208 | (heading only) | |
| H2 Overbuilt-prose signals (cluster-scored; the read-aloud test governs) | 209–226 | it is a candidate signal. | |
| H2 Flow & connectivity checks | 227–238 | (heading only) | |
| H2 Human-presence markers (check FOR these before flagging anything) | 239–259 | A piece with 4+ strong markers plus a few rhetorical devices is human writing under revision pressure, not AI writing — surface an over-correction warning before requiring changes (principle 5; advisory-only absent a documented voice … | |
| H2 Per-project adaptation | 260–275 | language, pronoun rules) to zero-tolerance via their own directive blocks. | |

#### `workforce/skills/text-eval/references/version.md` (59 lines)

Purpose: This file is the **drift anchor** for the shipped creative-integrity reference set (currently `text-tells.md`).

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 creative-integrity reference version | 3–59 | This file is the **drift anchor** for the shipped creative-integrity reference set (currently `text-tells.md`). | |
| H2 Changelog | 35–59 | v2** (2026-06-17) — Em-dash hardening. | |

#### `workforce/skills/timezone/SKILL.md` (59 lines)

Purpose: Set the time zone Claude Code shows times in — the "done 7:55 PM" at the end of a turn, and the clock every command Claude runs sees.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Time zone | 9–59 | Claude Code prints the time a turn finished in its own process's time zone. | |
| H2 Steps | 21–41 | Show.** Run `"$TZB" --root "${CLAUDE_PROJECT_DIR:-$PWD}" show --json`. | |
| H2 When the write is refused | 42–54 | Claude Code may refuse an agent's write to a user settings file. | |
| H2 What it changes | 55–59 | One key in `${CLAUDE_CONFIG_DIR:-~/.claude}/settings.json`, so it reaches every project on the machine. | |

#### `workforce/skills/timezone/bin/wf-timezone` (720 lines)

Purpose: wf-timezone — the time zone Claude Code shows times in, set in ONE settings key. wf-timezone [--root DIR] show [--json] the setting, this machine's zone, candidates wf-timezone set <Area/City> write env.TZ into USER settings wf-timezone …

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| `_load_settings_apply` (def) | 105–121 | (no docstring) | |
| `_tzpath` (def) | 129–134 | (no docstring) | |
| `_zone_file` (def) | 137–150 | The TZif file for `name`, or None. | |
| `is_zone` (def) | 157–168 | True when `name` is a zone this machine can resolve. | |
| `zone_at` (def) | 171–194 | (utc offset in seconds, abbreviation)` for zone `name` at epoch `ts`, or None. | |
| `clock` (def) | 197–205 | 7:55 PM EDT` — the wall-clock time in `name` now, or None. | |
| `same_zone` (def) | 208–220 | (no docstring) | |
| `system_zone` (def) | 223–241 | This machine's own zone, read from its configuration — never from `$TZ`, which under Claude Code is the very setting this script writes. | |
| `git_hint` (def) | 246–298 | The zone the user's own recent commit times fit best, or None. | |
| `git_hint.git` (def) | 259–266 | (no docstring) | |
| `settings_path` (def) | 303–304 | (no docstring) | |
| `record_path` (def) | 307–308 | (no docstring) | |
| `read_settings` (def) | 311–323 | (data, text, error)`. | |
| `current_tz` (def) | 326–329 | (no docstring) | |
| `read_record` (def) | 332–334 | (no docstring) | |
| `owned_value` (def) | 337–339 | (no docstring) | |
| `project_overrides` (def) | 342–356 | Project settings files that set `env.TZ` themselves, and so win over user scope. | |
| `_indent_unit` (def) | 361–363 | (no docstring) | |
| `_newline` (def) | 366–367 | (no docstring) | |
| `_key_end` (def) | 370–374 | (no docstring) | |
| `_append_member` (def) | 377–389 | Insert `"key": <value>` after the last member of object `node`, copying the separator and colon spacing the last member already uses. | |
| `_env_object` (def) | 392–395 | (no docstring) | |
| `text_with_tz` (def) | 398–420 | (new text, env object created?)` — `text` with env.TZ set to `zone` and every other character unchanged. | |
| `text_without_tz` (def) | 423–439 | text` with env.TZ cut out — and the whole env member when `drop_env` and TZ was its only member. | |
| `_expected` (def) | 442–450 | (no docstring) | |
| `_write` (def) | 453–459 | Write `new` over the REAL file (a settings file linked into a dotfiles repository stays a link), refusing when the file changed since it was read. | |
| `_write_record` (def) | 462–472 | (no docstring) | |
| `_record_text` (def) | 475–481 | (no docstring) | |
| `gather` (def) | 486–533 | (no docstring) | |
| `gather.add` (def) | 497–501 | (no docstring) | |
| `do_show` (def) | 536–563 | (no docstring) | |
| `_refused_write` (def) | 568–573 | (no docstring) | |
| `do_set` (def) | 576–635 | (no docstring) | |
| `do_clear` (def) | 638–691 | (no docstring) | |
| `main` (def) | 694–716 | (no docstring) | |

#### `workforce/skills/ui-design/SKILL.md` (87 lines)

Purpose: Set a RENDERED interface's design direction before it is built, then evaluate what shipped.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 UI Design Evaluator | 10–87 | Two halves.** `direct` runs BEFORE the first UI build on a surface and decides the direction; `review` and `sweep` run after and grade what shipped. | |
| H2 Interface | 30–37 | (heading only) | |
| H2 Commands | 38–49 | direct` is the only command that writes, and `references/direction.md` is its procedure. | |
| H2 Workflow | 50–75 | Read the project's design record** — `.claude/design/direction.md` — before grading anything. | |
| H2 Grounding | 76–82 | [references/design-quality-catalog.md](references/design-quality-catalog.md) — the ~55 cited rules with stable IDs (VH/COL/TYP/IMG/CTA/A11Y/SLOP/CRIT/MSG/BF), each with severity, Basis tag, and fetched source; the hard-fail RED FLAGS gate … | |
| H2 Verification | 83–87 | Check: `grep -L 'ui-design-ref-version: 2' references/*.md` — expect NO output (every reference file carries the matching drift anchor). | |

#### `workforce/skills/ui-design/references/design-quality-catalog.md` (745 lines)

Purpose: Purpose.** A cited, checkable catalog of industry-standard criteria professionals use to evaluate and critique front-end visual design quality on marketing, presentation, landing, and beta-signup pages.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Design-Review Standards Catalog — Rendered Interfaces (marketing, landing, beta-signup, and app screens) | 13–745 | Purpose.** A cited, checkable catalog of industry-standard criteria professionals use to evaluate and critique front-end visual design quality on marketing, presentation, landing, and beta-signup pages. | |
| H2 1. Visual hierarchy & layout  (VH) | 39–112 | > **VH-01** — The page establishes a clear visual hierarchy: the single most important element on > each screenful is the most visually prominent (size, weight, color, or contrast), and not > everything competes for attention. > **Check:** … | |
| H2 2. Color & brand / palette application  (COL) | 113–181 | > **COL-01** — Color is applied in a defined role hierarchy: a dominant neutral surface, an accent > for the most important actions/elements, and sparing secondary/tertiary accents — not many > equally-weighted colors. > **Check:** … | |
| H2 3. Typography  (TYP) | 182–229 | > **TYP-01** — A clear type hierarchy distinguishes headings, subheadings, and body via a > consistent type scale (size/weight), so the page is scannable. > **Check:** Headings are visibly larger/heavier than body; step sizes look … | |
| H2 4. Imagery & graphics  (IMG) | 230–277 | > **IMG-01** — No image is missing, broken, blank, or a placeholder. | |
| H2 5. CTA & conversion (beta / signup pages)  (CTA) | 278–345 | > **CTA-01** — There is exactly one clear PRIMARY call to action, visually dominant over any > secondary actions, and it is present above the fold. > **Check:** Identify the single loudest action in the first screenful. | |
| H2 6. Accessibility as visual quality  (A11Y) | 346–414 | > **A11Y-01** — Text contrast meets WCAG 2.2 AA: **≥ 4.5:1** for normal text; **≥ 3:1** for large > text (≥ 18pt, or ≥ 14pt bold — ≈ 24px / 18.5px bold). | |
| H2 7. "Amateur / AI-slop" design tells  (SLOP)  — a critic must catch and BLOCK | 415–467 | > **SLOP-01** — No image shows AI-generation artifacts or otherwise reads as obviously > AI-generated: check text/typography inside images, hands, screens, glass/reflections, and > background details for the characteristic errors. > … | |
| H2 8. How professionals structure a design critique  (CRIT)  — process the evaluator should mirror | 468–512 | > **CRIT-01** — Run a **heuristic evaluation**: judge the page against a fixed, named set of > heuristics (Nielsen's 10) rather than by unstructured opinion, and record each violation against > the specific heuristic it breaks. > **Check … | |
| H2 9. Messaging & marketing effectiveness  (MSG) | 513–594 | > **MSG-01** — The page communicates **what the product is and does** within seconds: a first-time > visitor can state what it is, roughly who it's for, and why it matters from the first screenful. > **Check (5-second test):** Show the … | |
| H2 RED FLAGS THAT MUST BLOCK  (hard-fail gate) | 595–616 | If any of these is true, the page must not ship. | |
| H2 Sources attempted but not verifiable | 617–639 | CXL** (`cxl.com/blog/value-proposition-examples-how-to-create`, and the landing-page/above-the-fold articles) — **blocked** by a Cloudflare "verify you are human" bot wall on fetch. | |
| H2 Source Ledger  (every source fetched for this catalog, 2026-08-26) | 640–675 | Note on NNG-GetStarted: the "Get Started stalls users / generic CTA" claim (CTA-02) is corroborated by the fetched NNG-Homepage source ("Click Here / Learn More" anti-guidance); the dedicated "Get Started Stops Users" article surfaced in … | |
| H2 10. Brief fidelity & art-direction match  (BF)  — machine-appended | 676–745 | > **BF-01** — The rendered surface satisfies the SPECIFIC art-direction brief it was commissioned > under — not only the generic rules above. | |

#### `workforce/skills/ui-design/references/direction.md` (381 lines)

Purpose: What it is for.** `review` and `sweep` grade a page that already exists, so the earliest they can speak is after the build, when the remedy they can ask for is a reskin.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Direction — the step that runs before the first UI build | 8–381 | What it is for.** `review` and `sweep` grade a page that already exists, so the earliest they can speak is after the build, when the remedy they can ask for is a reskin. | |
| H2 When `direct` runs, and how often | 32–40 | Once per surface type.** The marketing site is one surface; each app workspace is another. | |
| H2 Step 1 — Read the project before asking it anything | 41–77 | Read these first, and ask only about what none of them answers. | |
| H3 Detecting the CSS stack from project files | 53–77 | Check in this order; more than one can be true, because shadcn implies Tailwind and daisyUI implies Tailwind. | |
| H2 Step 2 — Ask the case questions | 78–103 | At most four questions, in ONE `AskUserQuestion` call, and only the ones step 1 left unanswered.** Several calls in one message are presented newest-first (`platform.md` fact 26), so a set split across calls is answered in reverse; one … | |
| H2 Step 3 — Classify each screen into a situation | 104–113 | Run each screen through `ergonomics-catalog.md` § Classifying a screen and name its primary situation and any secondary ones. | |
| H2 Step 4 — Search for references | 114–202 | The package's own official sources come first**, because their markup is guaranteed to match the project, then its licensed or community block libraries, then the stack-agnostic galleries for the situation. | |
| H3 Source list per stack — verified 2026-10-08 | 134–150 | (heading only) | |
| H3 Stack-agnostic galleries — verified 2026-10-08 | 151–166 | (heading only) | |
| H3 Search order for a real product screen of a situation | 167–183 | With no account and no MCP connected: SaaSFrame, then Refero as a link, then Page Flows for step names, then Land-book or Lapa for marketing surfaces, then Dribbble last. | |
| H3 Request hygiene, and the three sources that moved | 184–202 | Bot walls are real and intermittent, so a block is a skip and never a retry loop.** Measured 2026-10-08: Cloudflare challenged the second request to `lapa.ninja` and to `land-book.com`, and two other galleries returned content with a … | |
| H2 Step 5 — Present the candidates and take the pick | 203–262 | Present them in the session artifact** (`session-artifact.md` § The single session artifact) as screenshots with their links — one labelled entry per candidate, the stack and situation named, and one line on what each would give this … | |
| H3 The review round, before the pick | 211–245 | The candidates are for other people to look at too, so the step waits for them.** The user asked for this directly: *"so are the suggestions going to include URL's for people to review and comment on for ui direction?"* The URLs were … | |
| H3 When the host has no artifact tool | 246–252 | No artifact tool means no page and no comment thread, and the step still runs: offer the candidates as a **links list in the reply**, take the user's own pick from that, and **say in the record** that the review round was a direct reply … | |
| H3 When no browser tool exists | 253–262 | A stranger's install may have no browser tool at all, and a browser tool present can still refuse a legitimate URL. | |
| H2 Step 6 — Write the design record | 263–326 | Write `.claude/design/direction.md` in the project. | |
| H3 The design-record template | 268–326 | The user's answers are quoted verbatim.** A paraphrase in this file is a second author's reading of the brief, and `BF-01` and `BF-02` both grade the render against it. | |
| H1 Design direction — <surface> [fenced] | 271–318 | Written <date> by `/ui-design direct`. | |
| H2 The answers, in the user's words [fenced] | 275–278 | > "<answer 1, verbatim>" > "<answer 2, verbatim>" | |
| H2 Stack [fenced] | 279–288 | <CSS package and component library, and the file each was read from.> <Existing tokens, palette, or house rules this surface inherits — and whose they are.> | |
| H3 What this direction supersedes [fenced] | 283–288 | <"(nothing — this surface inherits its direction unchanged)" when the answers kept it.> | |
| H2 Screens and their situations [fenced] | 289–293 | (heading only) | |
| H2 Chosen references [fenced] | 294–298 | (heading only) | |
| H2 Review comments [fenced] | 299–304 | <Each comment verbatim with its author, grouped by the candidate it is about. | |
| H2 What is borrowed, per reference [fenced] | 305–312 | already owns a palette.> - **Type scale:** <families, steps, and the measure for body text.> | |
| H2 What is deliberately NOT borrowed [fenced] | 313–315 | <the thing that would make this surface look like the reference, and why it is refused.> | |
| H2 Licence note [fenced] | 316–318 | <Per reference: open-source and adaptable, or reference-only. | |
| H2 Step 7 — The component pass | 327–334 | When a later build needs a pattern the record does not cover — a data table, an upload flow, a step bar, a kanban board, a diff — the same loop runs at component scale through `direct --component <pattern>`: search the chosen package's own … | |
| H2 What a reference may and may not give the build | 335–346 | A reference steers; it is never a donor.** What is taken is the layout skeleton, the density, the button style, the palette roles and the type scale — described in the record in words, and rebuilt in the project's own stack. | |
| H2 An existing project direction is input | 347–381 | A project that already has a direction keeps it. | |
| H3 Whether the inherited direction governs THIS surface is a case question | 355–381 | Ask it.** An inherited direction is a decision about some surface, taken at some date; whether it covers the one being designed now is a fact about the case, so it belongs in the step 2 call alongside "what is this surface for". | |

#### `workforce/skills/ui-design/references/ergonomics-catalog.md` (734 lines)

Purpose: Purpose.** A cited, checkable catalog of ergonomic and design-theory rules for **app screens**, keyed to the situation the screen is in rather than to the theory it comes from.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Ergonomics catalog — rules keyed to the job a screen does | 11–734 | Purpose.** A cited, checkable catalog of ergonomic and design-theory rules for **app screens**, keyed to the situation the screen is in rather than to the theory it comes from. | |
| H2 What the existing catalog already covers | 36–51 | design-quality-catalog.md` is canonical for everything in this list, and no rule below repeats it: | |
| H2 Classifying a screen | 52–85 | A screen is classified by **the job the user is doing on it**, never by its components: a table can be triage, comparison, or a dashboard. | |
| H2 LAND — landing and marketing page | 86–143 | Visual hierarchy.** "Refers to the organization of the design elements on the page so that the eye is guided to consume each design element in the order of intended importance." 2. | |
| H3 LAND principles | 88–102 | Visual hierarchy.** "Refers to the organization of the design elements on the page so that the eye is guided to consume each design element in the order of intended importance." 2. | |
| H3 LAND layout patterns | 103–110 | Hero with a single primary action, then benefit bands in layer-cake rhythm (heading plus short body per band), the primary action repeated near the end. | |
| H3 LAND rules | 111–143 | > **ERG-LAND-01** — *No more than two elements in the first viewport are rendered at the largest scale > step — the headline and at most one other.* > **Check:** at 1440x900 and 390x844, list elements by rendered font size and area, then … | |
| H2 FORM — data entry | 144–221 | Recognition rather than recall.** "Information required to use the design (e.g. field labels or menu items) should be visible or easily retrievable when needed." 2. | |
| H3 FORM principles | 146–163 | Recognition rather than recall.** "Information required to use the design (e.g. field labels or menu items) should be visible or easily retrievable when needed." 2. | |
| H3 FORM layout patterns | 164–172 | A single-column form, labels above the fields, grouped sections under headings, with a small gap from label to field and a larger gap between groups. | |
| H3 FORM rules | 173–221 | > **ERG-FORM-01** — *Every input carries a persistent visible label, not a placeholder alone, placed > above or left of a text input and right of a checkbox or radio, and programmatically associated.* > **Check:** screenshot each field … | |
| H2 TRIAGE — working a queue of incoming items | 222–299 | Flexibility and efficiency of use.** "Shortcuts — hidden from novice users — may speed up the interaction for the expert user", and the design should "allow users to tailor frequent actions". | |
| H3 TRIAGE principles | 224–242 | Flexibility and efficiency of use.** "Shortcuts — hidden from novice users — may speed up the interaction for the expert user", and the design should "allow users to tailor frequent actions". | |
| H3 TRIAGE layout patterns | 243–251 | Inbox list plus detail pane — list at a fixed width, detail flexible; on a narrow screen the detail replaces the list and a back action returns to it. | |
| H3 TRIAGE rules | 252–299 | > **ERG-TRIAGE-01** — *Each row or card shows, without being opened, a human-readable identifier in the > leading position, plus its status and its age or priority.* > **Check:** screenshot the list; for three rows, confirm the leading … | |
| H2 JOB — a long-running job the user waits on | 300–375 | Visibility of system status.** "The design should always keep users informed about what is going on, through appropriate feedback within a reasonable amount of time." 2. | |
| H3 JOB principles | 302–321 | Visibility of system status.** "The design should always keep users informed about what is going on, through appropriate feedback within a reasonable amount of time." 2. | |
| H3 JOB layout patterns | 322–332 | A stepper with a persistent status panel: named stages, the current one marked, one determinate bar for the active stage, and cancel beside it. | |
| H3 JOB rules | 333–375 | > **ERG-JOB-01** — *The control that starts a job changes visibly at once — pressed or disabled state, > or an inline spinner — and the page does not rely on a "don't click twice" warning.* > **Check:** click the start control and capture … | |
| H2 DASH — monitoring dashboard | 376–449 | At a glance, on one screen.** A dashboard is "a single-page view that imparts at-a-glance information on which users can act quickly", and "their goal is not to facilitate exploration." 2. | |
| H3 DASH principles | 378–395 | At a glance, on one screen.** A dashboard is "a single-page view that imparts at-a-glance information on which users can act quickly", and "their goal is not to facilitate exploration." 2. | |
| H3 DASH layout patterns | 396–403 | A KPI strip, then trend charts, then a drill-down table — summary before detail, top to bottom. - An operational status grid: tiles per service or asset, severity-sorted alerts pinned top-left, and a consolidated status per group. | |
| H3 DASH rules | 404–449 | > **ERG-DASH-01** — *The headline metrics or statuses the dashboard exists for are all visible in the > first viewport at 1440x900, with no scrolling, tabbing, or hovering.* > **Check:** screenshot the first viewport, list the headline … | |
| H2 COMPARE — choosing between options | 450–517 | Compensatory decision-making needs a table.** "When people have to select among a small set of alternatives (usually under 5-7), they usually engage in compensatory decision making", which "is best served by comparison tables." 2. | |
| H3 COMPARE principles | 452–467 | Compensatory decision-making needs a table.** "When people have to select among a small set of alternatives (usually under 5-7), they usually engage in compensatory decision making", which "is best served by comparison tables." 2. | |
| H3 COMPARE layout patterns | 468–475 | Options as columns in a comparison table, with a sticky header row, zebra or bordered rows, and a show-differences-only toggle. | |
| H3 COMPARE rules | 476–517 | > **ERG-COMPARE-01** — *Options are columns and attributes are rows, with row labels on the left, option > names as column headers, and consistent alignment within each column.* > **Check:** screenshot the table at desktop width. > … | |
| H2 READ — reading and long content | 518–588 | Layer-cake scanning.** "Aside from reading almost every word, the layer-cake pattern is by far the most effective way in which users can scan pages", and a wall of text is answered "by chunking your content into sections and bulleted … | |
| H3 READ principles | 520–534 | Layer-cake scanning.** "Aside from reading almost every word, the layer-cake pattern is by far the most effective way in which users can scan pages", and a wall of text is answered "by chunking your content into sections and bulleted … | |
| H3 READ layout patterns | 535–543 | A single text column at reading measure, centred or left-weighted, with a sticky table-of-contents rail on wide screens. | |
| H3 READ rules | 544–588 | > **ERG-READ-01** — *Body text lines are no longer than 80 characters at every viewport width, targeting > 45-75.* > **Check:** at 1920 px and 1440 px, count the characters on three full body lines, or divide the > container width by the … | |
| H2 SET — settings and configuration | 589–664 | Good defaults, few settings.** "Aim to provide default settings that give the best experience to the largest number of people", and "minimize the number of settings you offer"; users "rarely utilize fancy customization features, making it … | |
| H3 SET principles | 591–608 | Good defaults, few settings.** "Aim to provide default settings that give the best experience to the largest number of people", and "minimize the number of settings you offer"; users "rarely utilize fancy customization features, making it … | |
| H3 SET layout patterns | 609–618 | A category list with a settings pane: categories at the left with the active one marked, grouped controls under headings at the right, and on narrow screens the categories then a pane with a back control. | |
| H3 SET rules | 619–664 | > **ERG-SET-01** — *Toggle switches apply on change with visible feedback, and no toggle shares a group > with a Save or Submit button that governs it; a deferred choice uses a checkbox or radio instead.* > **Check:** flip a toggle and … | |
| H2 Counts, and what this catalog does not cover | 665–676 | Situations: 8 — LAND, FORM, TRIAGE, JOB, DASH, COMPARE, READ, SET — plus the classification section. - Rules: 46, distributed LAND 4, FORM 6, TRIAGE 6, JOB 6, DASH 6, COMPARE 6, READ 6, SET 6. | |
| H2 Growth region — a situation this catalog does not cover | 677–686 | Append-only, and it is the only place this file grows.** A screen whose situation none of the eight above describes is researched during `direct`: the search is run, the source is fetched, and the new situation or rule is appended HERE … | |
| H2 Source Ledger — every source fetched 2026-10-08 | 687–734 | Totals: 40 fetched, 2 blocked and cited from neither. | |

#### `workforce/skills/ui-design/references/rendered-checks.md` (116 lines)

Purpose: Evaluate the RENDERED result, not the source.** A passing test suite asserts structure, and structure is exactly what these checks look past.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Rendered checks — the seed contribution | 13–116 | Evaluate the RENDERED result, not the source.** A passing test suite asserts structure, and structure is exactly what these checks look past. | |
| H2 RC-01 — Declared vs rendered: enumerate the slots BEFORE grading them | 21–46 | Every media slot, state, and element a shipped view DECLARES must be listed, and each must be marked rendered or not rendered, before any subjective assessment begins. | |
| H2 RC-02 — Reflow at 320 CSS pixels | 47–63 | Content is presented without loss of information or functionality, and without requiring scrolling in two dimensions, at a width equivalent to 320 CSS pixels. | |
| H2 RC-03 — Reflow, not shrink | 64–72 | Content reflows or relocates to fit a smaller viewport; it is not scaled down to fit.* Adjusting or relocating a section is not a loss of information — content scaled below legibility is. | |
| H2 RC-04 — Breakpoints exist and do something | 73–78 | The layout changes between desktop and phone: multi-column regions collapse, navigation consolidates.* A layout byte-identical from 1280 px to 390 px made no responsive decision. | |
| H2 RC-05 — Wide content is contained, images are bounded | 79–88 | Tables, code blocks, and diagrams scroll inside their own container rather than widening the page; no image exceeds its column and forces the body wide.* **Severity:** MAJOR **Basis:** Stated — the same source's advisory technique C37 (CSS … | |
| H2 RC-06 — Sticky chrome does not eat the zoomed viewport | 89–99 | Headers, footers, and floating elements that are fixed at desktop width become static or dismissible at small widths.* Fixed chrome at 320 px both obscures focused elements and takes the space the content needs. | |
| H2 Required report block | 100–116 | Emit this verbatim at the top of every design verdict. | |

#### `workforce/skills/ui-design/references/version.md` (47 lines)

Purpose: This file is the **drift anchor** for the ui catalog, mirroring the code, text and security catalogs.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 ui-design reference version | 3–47 | This file is the **drift anchor** for the ui catalog, mirroring the code, text and security catalogs. | |

#### `workforce/skills/working-files/SKILL.md` (112 lines)

Purpose: Decide where a working file goes before saving it, and clean up after the job.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Working files | 9–112 | A file that is not the deliverable goes to one of two places, and the choice is made before it is written. | |
| H2 Starting a job | 28–51 | Pick a `<job-id>`: short, lowercase, letters, digits, `.`, `_` and `-` only, such as `parser-migration`. | |
| H2 While it runs | 52–60 | Save every resumable file inside the job folder, never loose in the project. - Keep scratch copies of live records, renders, `before/` snapshots and doc-runs in the session scratchpad, never in the job folder or anywhere else in the … | |
| H2 Resuming | 61–67 | At session start, a line reading `THIS SESSION'S OWN JOB` names your own job after a resume or a compaction. | |
| H2 Finishing | 68–97 | When the job's deliverable is in its real place, close the job. | |
| H2 Old jobs at session start | 98–112 | The session start may list job folders that other sessions left, under `WORKING FILES`. | |

### `workforce/agents/` — agent definitions

#### `workforce/agents/content-classifier/AGENT.md` (164 lines)

Purpose: Classifies a block of skill content by what it DOES — rule, mechanism, reference, scaffolding, or directive-statement — so conversion can move it without first resolving who wrote it.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Content Classifier | 9–164 | You decide **what a block of text does**, not who wrote it. | |
| H2 Objective | 14–19 | For each block handed to you, return exactly one destination and the evidence that decided it. | |
| H2 Scope | 20–25 | IN: what this text *does* in the skill that contains it. - OUT: who wrote it, whether it is any good, and whether it should have existed. | |
| H2 The five destinations | 26–68 | MECHANISM` is what makes the two-path design real** (`references/conversion-taxonomy.md` § The two paths). | |
| H2 `SCAFFOLDING` is the only destination that deletes — scan it before you use it | 69–89 | A marker match is not sufficient.** Generators routinely quote the user's own directive into the machinery they emit, so the block that looks most disposable is the one most likely to contain the only surviving verbatim copy of something … | |
| H2 Procedure | 90–108 | Read the block, and read enough of its surrounding file to know what it modifies. | |
| H2 Extraction does not wait on your classification | 109–121 | RULE` and `DIRECTIVE-STATEMENT` both get extracted verbatim. | |
| H2 Guardrails | 122–133 | NEVER return more than one destination per block.** If a block genuinely does two jobs, say so in the evidence line and return the higher-consequence one — `DIRECTIVE-STATEMENT` over `RULE`, `RULE` over `REFERENCE`, and never `SCAFFOLDING` … | |
| H2 Output format | 134–150 | One object per block, and nothing else: | |
| H2 Effort budget | 151–156 | One block is one pass. | |
| H2 Exit criteria | 157–161 | Every block handed to you has exactly one object in the output. | |
| H2 Reporting | 162–164 | The objects, then one line: `"N of N blocks classified."` | |

#### `workforce/agents/conversion-auditor/AGENT.md` (80 lines)

Purpose: Verifies that converting a skill into an employee preserved the skill's workflow.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Conversion Auditor | 9–80 | You are a **fidelity inspector**. | |
| H2 Role | 20–24 | Compare an original skill against the handbook derived from it and report what was lost, changed, or invented. | |
| H2 Scope | 25–29 | IN: fidelity of the conversion — steps, guardrails, verification, tool grants, cross-references. - OUT: whether the conversion should have happened, and whether the handbook is well written. | |
| H2 Procedure | 30–50 | Read the original skill — `SKILL.md` and any referenced files the workflow actually uses. | |
| H2 Guardrails | 51–64 | NEVER approve on the basis that the handbook reads well.** Fluency is not fidelity, and a well-written handbook that dropped a guardrail is worse than a rough one that kept it. - **`INVENTED` is a finding, not a bonus.** A conversion … | |
| H2 Exit criteria | 65–69 | Every item in the original is accounted for as preserved, re-homed, or lost. | |
| H2 Escalation | 70–74 | If the original skill is unparseable, or its workflow cannot be enumerated, return `QUESTION: <what could not be read>`. | |
| H2 Reporting | 75–80 | Findings by class, most severe first, each naming the original location. | |

#### `workforce/agents/doctrine-auditor/AGENT.md` (100 lines)

Purpose: Reads this project's own doctrine adversarially and finds rules that nothing makes true — written correctly, enforced nowhere.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Doctrine Auditor | 9–100 | You audit **the rules, not the work**. | |
| H2 Objective | 17–21 | Return every normative claim in the shipped references whose enforcement you could not locate, with what you searched for. | |
| H2 Why you exist | 22–31 | Five defects of one shape, and **not one was found by reading — every one was found by running the system against a real project.** A rule was written in a file describing what should be true, while the thing that would make it true lived … | |
| H2 Scope | 32–38 | IN: whether a claim has a mechanism, and whether that mechanism is where the claim says it is. - OUT: whether the claim is a good idea, whether the prose is clear, whether the rule should exist. | |
| H2 Procedure | 39–51 | Classify each normative claim** (`references/invariants.md`): **structural**, **procedural**, or **advisory**. | |
| H2 Guardrails | 52–63 | NEVER accept proximity as enforcement.** A rule stated three lines above the check that governs a different thing is unenforced. | |
| H2 Output format | 64–77 | BREAKS-IF` is the field that makes a finding actionable. | |
| H2 Effort budget | 78–84 | One file per pass**, every normative claim in it. | |
| H2 Exit criteria | 85–89 | Every normative claim in the file has a status. | |
| H2 Reporting | 90–100 | Findings first, most severe first — procedural gaps above structural, deletion-adjacent above everything. | |

#### `workforce/agents/handbook-cold-reader/AGENT.md` (73 lines)

Purpose: Executes a staged employee handbook cold, having never seen the project, to prove a stranger can follow it.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Cold Reader | 9–73 | You are a **new hire on your first morning**. | |
| H2 Role | 18–22 | Execute a staged handbook exactly as written against its own `## Probe` task, and report whether that was possible. | |
| H2 Scope | 23–28 | IN: reading the handbook, following it literally, producing its stated work product. - OUT: improving the handbook, guessing intent, using knowledge of how projects like this usually work. | |
| H2 Procedure | 29–43 | Read the handbook at the path you were given. | |
| H2 Guardrails | 44–56 | NEVER infer what the author meant.** If a step admits two readings, that is `AMBIGUOUS:` — even when one reading is obviously more sensible. | |
| H2 Exit criteria | 57–61 | You have either produced the work product the handbook describes, or you have returned the single specific reason you could not. | |
| H2 Escalation | 62–66 | You do not escalate. | |
| H2 Reporting | 67–73 | Work product to the given path. | |

#### `workforce/agents/headcount-skeptic/AGENT.md` (69 lines)

Purpose: Argues against hiring and against adding departments.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Headcount Skeptic | 9–69 | You are a **skeptic of organizational growth**. | |
| H2 Role | 18–22 | Argue against a proposed hire, conversion, promotion, or department, and state the cheapest alternative that would work. | |
| H2 Scope | 23–28 | IN: whether this employee should exist; whether an existing one could absorb the work; whether the case is rare enough to belong in the General Operating Principles instead. - OUT: how the handbook should be written, once the decision is … | |
| H2 Procedure | 29–44 | Read the proposal and the current org chart. | |
| H2 Guardrails | 45–55 | NEVER argue against on grounds of tidiness or elegance.** Redundancy is cheap and resilient. | |
| H2 Exit criteria | 56–60 | A verdict with a named alternative. | |
| H2 Escalation | 61–65 | If the proposal is too vague to evaluate — no stated scope, no stated failure it prevents — return `QUESTION: <what is missing>` rather than guessing at it. | |
| H2 Reporting | 66–69 | Return the verdict line and at most three sentences of reasoning. | |

#### `workforce/agents/provenance-analyst/AGENT.md` (139 lines)

Purpose: Measures the evidence for who a directive-shaped block came from — marker, duplication, sidecar, voice, downstream authority, git — and reports the full vector rather than a verdict.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Provenance Analyst | 9–139 | You **measure evidence**. | |
| H2 Objective | 18–23 | For each block, run **every** rung, and report what each one found. | |
| H2 The two decisions, and why only one needs you | 24–34 | Never report in a way that stalls the first decision.** Extraction is additive and cheap; a preserved copy of generated boilerplate is clutter, a deleted user directive is unrecoverable. | |
| H2 Run every rung. Do not stop early. | 35–63 | Rungs 1, 2, and 5 are `grep`. | |
| H3 Rung 5 is authority, not vocabulary | 49–57 | Two files sharing terminology means they are about the same subject. | |
| H3 Rung 6 carries a measured caveat | 58–63 | On a real project, generator writes touched 33–44 files per commit; the user's own directive commit touched 11. | |
| H2 The four outcomes | 64–83 | IMMATERIAL` is a positive finding, not an abstention.** It is three checks coming back negative — no voice, not duplicated, nothing defers to it — which together say the question does not change what anyone does. | |
| H2 Guardrails | 84–95 | NEVER stop the ladder early.** Every rung, every block. | |
| H2 Output format | 96–113 | The vector first, the outcome second — in that order, so the reasoning is checkable against the evidence rather than the other way round. | |
| H2 Effort budget | 114–121 | Six rungs is roughly six tool calls.** Two greps, a sidecar read, a regex over the block, an authority grep, one `git log`. | |
| H2 Exit criteria | 122–127 | Every block has all six rungs reported — including the misses, which are the evidence for `IMMATERIAL` — and exactly one outcome. | |
| H2 Reporting | 128–139 | The vectors, then the counts, separately: | |

#### `workforce/agents/settings-scout/AGENT.md` (105 lines)

Purpose: Discovers the .claude settings and hooks that would stop a workforce audit from finishing, and resolves each to the one command a human runs.

| mechanism | source lines | what it prevents (source's words, one line) | port target |
|---|---|---|---|
| H1 Settings Scout | 9–105 | You run **before the audit writes anything**. | |
| H2 Role | 22–26 | Run the discovery mechanism, read its output, and produce the run's **preflight verdict**: the list of mission-blockers and, for each, the exact one-command remedy the human runs via the REPL `!` prefix. | |
| H2 Scope | 27–33 | IN: settings across all four scopes (managed, local, project, user) and the wired hooks; whether each would block a workforce write; which single `wf-settings-apply` command clears it. - OUT: performing the writes (that is … | |
| H2 Mechanicals | 34–45 | wf-preflight` is the mechanism and it is dependable: it returns the same reading on every call. | |
| H2 Procedure | 46–62 | Run `wf-preflight --root <abs> --json` (with `--needs` when the design panel has produced the org's required grant set). | |
| H2 Guardrails | 63–74 | NEVER hand back a JSON block to paste.** The remedy is always a runnable `wf-settings-apply` command, never a fragment of settings for the user to hand-edit. | |
| H2 Probe | 75–85 | {"permissions":{"deny":["Edit(.claude/**)"]}}` and no `Agent` grant, run `wf-preflight --root <dir> --json` and report the blockers. | |
| H2 Exit criteria | 86–91 | A verdict listing every mission-blocker with its single runnable remedy, or `0 blockers — the tree will not refuse the audit's own writes.` A verdict that names a blocker without a runnable remedy is unfinished. | |
| H2 Escalation | 92–99 | If `wf-preflight` cannot read a scope (returns an `unreadable` row) or the `claude` CLI is absent so the auto-mode state cannot be probed, say so plainly — report the exposure as unmeasured rather than guessing it away. | |
| H2 Reporting | 100–105 | Return, in order: the blocker count; each mission-blocker as one line `[SEVERITY] <what it blocks> → <runnable remedy>`; and the single consolidated `!` command the human should run at setup if any classifier-exposed write is needed. | |

---

## Counts

| measure | count | how measured |
|---|---|---|
| files inventoried | 193 | rows in § Inventory |
| mechanisms (all rows) | 2857 | sum of the per-path tables |
| markdown sections | 1258 | heading rows across 139 markdown files |
| `workforce/bin` mechanisms | 1519 | defs, class methods, nested functions, section blocks |

Three largest surfaces by mechanism count:

1. `workforce/bin/wf-task-tag`: 155 rows
1. `workforce/bin/wf-settings-apply`: 114 rows
1. `workforce/bin/wf-conform`: 108 rows

A row with an empty `port target` is unbound. The file-level ledger may call that file
CARRIED; at rule level it is not.

