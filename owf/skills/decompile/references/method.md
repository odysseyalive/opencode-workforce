<!-- decompile-ref-version: 1 -->
# The decompile method

Eight points, in the order a decompile meets them. Each is general, and each carries the Wilderness
numbers as its worked example. Wilderness is `WILD.EXE` (Titan, 1986): 209 KB, Lattice C 2.1, PLINK86
overlays, a root, 125 thunks, 65 overlays in three overlay areas, and a preloaded runtime with one
data segment. That decompile is the fast one this skill is built from.

## 1. Map the container first

Parse the executable's layout into one module before anything else: the header, the segments, the
overlay descriptors and thunks, and the data segment. Every other tool imports it for address
conversion, so a fact about the layout lives in one place.

The module converts between three spellings of an address:

- a file offset, which is what a hex dump and the index's `file_off` columns use;
- `unit:offset`, the code address as the program sees it, where a unit is the root, the thunk area,
  one overlay, or a preloaded part;
- a data-segment offset, for globals and strings.

*Wilderness.* Units are `R` (root), `T` (thunks), `O01` to `O65` (overlays) and `R2` (the preloaded
second part of the root). Code addresses are written `unit:cs_off`, globals as data-segment offsets,
and every index row also carries the file offset. All of that comes from one module.

The index starter reaches the layout only through this module's interface: `units()`,
`resolve(caller, target)`, `thunks()`, `ds_range()` and the few other functions listed with them.
`scripts/index_starter.py`'s docstring documents the whole interface and what each function
returns. Write the module against it.

## 2. Build the index before reading any code

One recursive-descent disassembler and indexer, built on a disassembler library (capstone), run over
the whole program in one pass. Start from `scripts/index_starter.py`.

The seed order matters, because a strong seed is a fact and a weak one is a guess:

1. the entry point;
2. every thunk target;
3. near-call targets, followed and iterated until no new target appears;
4. tail-jump targets;
5. a prologue scan over the bytes still unreached (`prologue-generic` rows in
   `fingerprints.md`; they seed, they never identify a compiler);
6. a gap pass that seeds the first byte of each run still unreached.

In the same pass it writes the TSVs: functions, call edges, data references, strings, globals, switch
tables, coverage and problems (`project-layout.md` has the columns). The target is no decode
problems, and every unreached byte explained.

*Wilderness.* 553 functions; 99.66 % of 128,774 code bytes reached; the 485 functions reached from
strong seeds alone (entry, thunk, call, tail jump) cover 97.2 %, and the prologue scan and gap pass
found the other 68. 4,414 call edges, 60 switch tables decoded, 0 decode problems. The 437 bytes
left unreached are all zero padding or runs shorter than 8 bytes.

## 3. Classify, then skip the runtime library

Fingerprint the compiler's runtime (`wf-decompile-id`, then the prologue kinds in the index) and mark
every library function in the index's `lib` column. Name each one, with its evidence, and annotate
none of them. Annotating the C library is days spent on code whose behaviour is documented.

*Wilderness.* 204 of the 553 functions were runtime library: all of R2 (200 functions, about 19.8 KB)
plus the start-up code, `_stkovf`, `_exit` and `_main` in the root. 104 of them have a named,
evidenced identity. The stack probe after the prologue (`72 06 3B 26 17 00 77 03 E9 ..`) marked 170
compiled functions as Lattice C, and its jump target named `_stkovf`.

## 4. Split the game code into work packages, and run them in parallel

Group the remaining functions by subsystem or by overlay into packages of a few thousand to a few
tens of thousands of bytes. Give each package to its own agent, in parallel. Each package writes one
pseudocode file whose coverage table says, per unit, how many functions are annotated in full,
summarised, and not done.

*Wilderness.* Four packages: the root engine and front end (207 functions, 28,404 bytes), the parser,
turn loop and verb handlers (45, 24,922), the simulation (51, 31,073), and inventory, files and info
screens (46, 24,509). Total 349 functions: 331 in full, 18 summarised, 0 not done.

## 5. Summarise long drawing and scan loops

A long assembly loop that draws a picture or scans a map is summarised, not traced instruction by
instruction: what it reads, what it writes, its bounds. Its constants are already in the index, so
nothing is lost. Mark the summary in the coverage table.

*Wilderness.* The 9 summarised functions in the root engine package are all long drawing and scan
loops. The summarised parts elsewhere hide floating-point constants that sit in the index's data
references, not control flow.

## 6. Put an evidence level on every name

Two levels: **PROVED**, read from the code, and **INFERRED**, guessed from nearby strings or from
behaviour. A later PROVED reading replaces an earlier INFERRED one, never the other way round. Keep
the names in one `names.tsv` with an evidence column, and reconcile every package's names into one
global table, so two packages never give one function two names.

*Wilderness.* `names.tsv` marks a library row with evidence starting `lib`, and a `?` in a name means
inferred: `_main?`, `msg_print?`. The entry row's evidence reads like a proof: the far jump that
reaches it, the segment registers it sets, the DOS call it makes.

## 7. Anchors as regression

Write down each fact you verify by hand as an assertion against the index: this call site calls that
function, this global is read at that file offset. Run the anchors checker after every rebuild of
the index, so a tool change cannot silently break an earlier finding. Start from
`scripts/check_anchors_template.py`.

*Wilderness.* The checker asserts, among others, that the title routine sits at file 0xB565, that
the edition-lock global is referenced at six named sites, and that `main` opens `MESSAGES.TXT` at a
known call site.

## 8. Port after the reference, not during it

The port and its test harness come after every package's coverage table is complete. Porting one
procedure at a time while reading means every later correction to the reading lands twice, and the
reading slows to the pace of the port. The anchors and the pseudocode are the specification the
port's harness checks.

*Wilderness.* The rules a port follows live in a separate mechanics specification, written in plain
language. The decompile's overview maps each subsystem to its code, its pseudocode section and its
specification section, so a rule in the port can always be traced back to the reading it came from.
