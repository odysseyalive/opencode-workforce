---
name: decompile
description: Reverse engineer a compiled program from its executable, in phases that each end on a check. Identify the packer, compiler and overlay manager by signature, map the container, build a full index before reading any code, skip the runtime library, split the game or program code into parallel work packages, read them into pseudocode with coverage tables, and port only after the reference is complete. Use when asked to decompile, disassemble or reverse engineer a binary, to reconstruct the source of an executable, or to port an old game or program from its executable. Ships an identify script that reads a stock fingerprint table plus a ledger this machine grows at the close of every project, so each decompile starts knowing what earlier ones learned.
---

# Decompile

Turns an executable into a reference: an index of every function, call and data reference,
pseudocode for every function that is not runtime library, and a record of what was proved. A port
comes after the reference, never during it.

Two decompiles on one machine are the reason for the order below. Wilderness (Titan, 1986;
Lattice C 2.1 with PLINK86 overlays) built its index before reading a line: 553 functions found
automatically, 99.66 % of 128,774 code bytes reached, 0 decode problems, and then 349 game
functions read in four parallel packages, 331 in full, 18 summarised, 0 not done. The Patrician
planned with no index step and around a packer nobody had checked, hand-decoded bytes in the
model's reasoning and wrote its own CPU emulator to run an unpacker; it was hours into its
unpacking step, three stages of twenty-two done after a day and a half. `references/traps.md`
lists what went wrong there as rules with tests.

## Interface

| Row | Contract |
|---|---|
| `Invoke` | `/decompile <executable or project folder>`, or by name when asked to decompile, disassemble, reverse engineer, reconstruct the source of, or port a program from its executable. |
| `Returns` | A project record in the target project (`references/project-layout.md`): a map module, `index/*.tsv`, `names.tsv` with evidence, an anchors checker, `LESSONS.md`, and one pseudocode file per work package, each with a coverage table. At close-out, the rows it added to the machine ledger, printed for the user to forward. |
| `Fails` | `bin/wf-decompile-id` exits 0 when it names something, 3 when the file parsed and nothing was named, 4 when the image looks packed and no packer row names it, 2 when the file is not a whole MZ executable. Every phase below ends on an exit check; a phase whose check fails is not finished, and the next one does not start. |

## Where the knowledge lives

Three layers, each with one owner, so an update never erases what a project learned.

| layer | where | owner | grows when |
|---|---|---|---|
| stock fingerprints | `references/fingerprints.md` in this skill | workforce; replaced on every update | at release, from rows users forward |
| machine ledger | `${XDG_DATA_HOME:-$HOME/.local/share}/opencode-workforce/decompile/ledger.md` | this machine, every account on it; no installer touches it | at the close of each project, by § Close-out |
| project record | inside the target project (`references/project-layout.md`) | the project | while the project runs |

Never add a row to `references/fingerprints.md`: the next update replaces it. A lesson goes into the
project's `LESSONS.md`, and § Close-out lifts it into the machine ledger. The ledger is optional:
the script and this skill read it when it exists and never require it. Only § Close-out writes it.

The stock rows cover DOS MZ files built with Lattice C, PLINK86 and Turbo Pascal, because those are
the projects they came from. NE, PE and ELF files and every other compiler start with an empty stock
set and fill it through the ledger. An empty result from the identify step is not an answer.

## Tools

```bash
D="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills/decompile"; [ -d "$D" ] || D="${OWF_PROJECT_DIR:-$PWD}/.opencode/skills/decompile"
python3 -I "$D/bin/wf-decompile-id" <executable>          # identify; writes nothing
cat "${XDG_DATA_HOME:-$HOME/.local/share}/opencode-workforce/decompile/ledger.md" 2>/dev/null   # the machine ledger, if any
```

- `bin/wf-decompile-id`: the identify script. Standard library only.
- `scripts/index_starter.py`: the recursive-descent indexer to copy into the project and adapt.
  It reads the program's layout only from the project's map module (`units()`,
  `resolve(caller, target)`, `thunks()`, `ds_range()` and the rest of the map-module interface),
  which is documented in `index_starter.py`'s docstring.
- `scripts/check_anchors_template.py`: the anchors checker to copy into the project.
- A disassembler library: capstone, installed in a project-local virtual environment
  (`python3 -m venv .venv && .venv/bin/pip install capstone`). Install nothing system-wide.
- A real emulator with a debugger for unpacking and for checking a fact at run time: DOSBox-X for
  DOS. Never a home-grown CPU emulator (`references/traps.md`).

## Phases

Work on copies. Never write into the folder that holds the original files. Set up the project
record first (`references/project-layout.md`), then go through the phases in order.

1. **Identify.** Run `wf-decompile-id` on every executable and overlay file, and read both tables.
   Write each identity into the project's notes with the evidence line the script printed.
   Facts carried in from an earlier plan or an earlier run are re-measured here, not trusted.
   - Exit 0: the named packer, compiler, runtime and overlay manager decide the plan.
   - Exit 4 (`packed, packer unknown`): unpack first, with a known unpacker or in a real emulator
     with a debugger, dumping the image once the stub has run. Then run the script again on the
     unpacked image. Add the packer to `LESSONS.md` once it is proved. A `hint:` line (a
     PKLite-shaped header, an LZEXE-shaped tag) names a layout, never the packer: record it as
     INFERRED and unpack all the same.
   - Exit 3: identify by hand (`strings`, the entry bytes, the runtime's error messages) and add
     what you find to `LESSONS.md`.
   *Exit check:* every executable has a recorded identity backed by bytes at an offset, or is
   unpacked and identified on its unpacked image. No plan names a packer or compiler without that.
2. **Map the container.** Write one map module that parses the layout (header, segments, overlay
   descriptors, thunks) and converts addresses: file offset, unit:offset, data-segment offset.
   Every other tool imports it. `references/method.md` § 1.
   *Exit check:* the module prints the unit and overlay table, and the entry point and every thunk
   target convert to a file offset and back unchanged.
3. **Build the index.** Copy `scripts/index_starter.py` into the project's tools, adapt it through
   the map module, and run it. Read no function for meaning before this phase passes.
   `references/method.md` § 2.
   *Exit check:* `problems.tsv` is empty, and every byte the descent did not reach is explained in
   the coverage notes (padding, a data table, dead code with the proof that nothing reaches it).
   Wilderness: 437 bytes unreached, all zero padding or runs under 8 bytes.
   After any change to the map module or the indexer, keep the last good `index/*.tsv`, diff the
   regenerated files against it, and treat any new `problems.tsv` row as a failure. The anchors
   checker alone is not enough: it passed on a planted `resolve()` bug that the diff and
   `problems.tsv` caught.
4. **Classify and skip the runtime library.** Mark every runtime-library function in the index,
   name it with its evidence, and never annotate it. `references/method.md` § 3.
   *Exit check:* every function is marked game or library. Wilderness: 204 of 553 were library.
5. **Split into work packages.** Group the game functions by subsystem or by overlay, a few
   thousand bytes to a few tens of thousands each, and hand each package to its own agent to run in
   parallel. `references/method.md` § 4.
   *Exit check:* every game function sits in exactly one package.
6. **Read.** Each package writes pseudocode with a coverage table (full, summarised, not done),
   adds names to `names.tsv` as PROVED or INFERRED, and adds an anchor for each fact it verifies by
   hand. Long drawing and scan loops are summarised, their constants left in the index.
   `references/method.md` § 5 to 7.
   *Exit check:* every package's coverage table is complete, every "not done" has a reason, the
   anchors checker passes against a freshly rebuilt index, and the package totals add up to the
   game-function count.
7. **Port.** Only after phase 6 passes for every package. The anchors and the pseudocode are the
   specification the port's test harness checks against. `references/method.md` § 8.
   *Exit check:* the port's harness passes against the reference's anchors.

Use a strong model for the identify step, unpacking, the map module, the index and the engine's
entry points. A small model is fine for mechanical extraction and for writing up file formats once
the index exists.

## Close-out

Run it when the reference is complete, or when the user stops the project.

1. **Choose the rows that generalise.** From the project's `LESSONS.md`, take each row whose level is
   `PROVED` and whose kind is `packer`, `compiler`, `runtime`, `overlay`, `prologue-generic`,
   `convention` or `trap`: a packer, compiler, overlay manager or library signature, or a trap any
   project could hit. Leave out what belongs to this program alone: its addresses, its function
   names, its anchors. Leave out every `INFERRED` row.
2. **Append them to the machine ledger** at
   `${XDG_DATA_HOME:-$HOME/.local/share}/opencode-workforce/decompile/ledger.md`. If the file does not
   exist, create its directory and start it with a title line and the table header
   `| kind | name | where | pattern | evidence | first seen |` and its `|---|...` separator. Each row
   keeps its kind, name, where, pattern and evidence, and its `first seen` becomes
   `<project name>, <YYYY-MM-DD>`. Skip a row whose kind and pattern are already in the ledger or in
   `references/fingerprints.md`. Append; never rewrite or reorder the rows already there.
3. **Prove the rows load.** Run `wf-decompile-id` on the project's executable again. No `skipped`
   line may name a row you added, and a matched row's line must appear. Fix a row that fails now.
4. **Print the rows as an offer.** Show the user the rows you added, as one Markdown table, with
   this line: "These rows are now in this machine's decompile ledger. To offer them for the stock
   list, forward this table to the workforce maintainers. Nothing has been sent." Send nothing
   anywhere yourself. Before printing, check that no evidence cell holds a path, a user name or
   anything else the user would not publish.

## Grounding

- [references/method.md](references/method.md): the eight method points, each with the Wilderness
  numbers as its worked example
- [references/traps.md](references/traps.md): the anti-patterns, each a rule with the test that
  shows it is happening
- [references/fingerprints.md](references/fingerprints.md): the stock fingerprint table and its row
  format
- [references/project-layout.md](references/project-layout.md): the project record, the index's TSV
  contracts and the `LESSONS.md` row shape
