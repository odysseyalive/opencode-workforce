<!-- decompile-ref-version: 1 -->
# The project record

What a decompile keeps inside the target project. The project owns all of it; nothing here is
shipped or overwritten by an update. Keep it beside, never inside, the folder that holds the
original files, and never write into that folder.

```
<project>/
  originals/           copies of the executables and data files, read-only; the tools read these
  tools/
    <name>map.py        the map module; every other tool imports it
    build_index.py      adapted from the skill's scripts/index_starter.py
    check_anchors.py    adapted from the skill's scripts/check_anchors_template.py
    names.tsv           hand-kept names with evidence; merged into functions.tsv on each build
  index/               written by build_index.py, never edited by hand
    functions.tsv  calls.tsv  xrefs.tsv  strings.tsv  globals.tsv
    switches.tsv   coverage.tsv  problems.tsv
  pseudocode/          one file per work package, each ending in a coverage table
  LESSONS.md           what this project learned that another project could use
  README.md            how to rebuild the index and run the anchors, and what each file is
```

## The map module

One module that parses the container and converts addresses: file offset, `unit:offset`, and data
segment offset (`method.md` § 1). The index starter reaches the layout only through the map-module
interface (`units()`, `resolve(caller, target)`, `thunks()`, `ds_range()` and the others listed with
them), and `scripts/index_starter.py`'s docstring is the contract for what each returns. Everything particular to one program (the overlay
tree, the thunk table's place, the end of the data segment) lives here and nowhere else.

## index/

Tab-separated, one header row, `#` lines are comments. These are the columns Wilderness's indexer
wrote, and `scripts/index_starter.py` keeps them; where the two differ, its docstring wins. Addresses
are `unit:offset`; every row also carries a file offset so a reader can check it against a hex dump.

| file | columns | notes |
|---|---|---|
| `functions.tsv` | func, unit, cs_off, file_off, file_end, size, chunks, ninsn, prologue, seeds, ncallers, ncallees, lib, name, name_evidence | `seeds` says how the function was found (entry, thunk, call, tail jump, prologue scan, gap). `lib` set means runtime library: name it, never annotate it |
| `calls.tsv` | caller, site, site_file, callee, kind, via | kind is call, tail jump or indirect call; via names the thunk a call went through |
| `xrefs.tsv` | ds_off, ds_file, kind, access, site, site_file, func, insn | data references. Direct `[disp16]` is proved; a table base or a pointer guessed from an immediate is inferred, and the kind says which |
| `strings.tsv` | ds_off, file_off, len, source, nrefs, ref_sites, text | text escaped |
| `globals.tsv` | ds_off, file_off, kind, reads, writes, rw, addr, nfuncs, funcs, init_bytes, string | one row per global |
| `switches.tsv` | site, site_file, func, kind, table_cs, table_file, n, then case value:target pairs | decoded jump tables |
| `coverage.tsv` | unit, file_start, file_end, cs_start, bytes, covered, table_bytes, nfuncs, uncovered runs | the phase 3 exit check reads this |
| `problems.tsv` | unit, off, file, problem | must be empty at the end of phase 3 |

*Wilderness.* 553 functions, 4,414 call edges, 7,153 data references, 932 strings, 930 globals, 60
switch tables, 67 coverage rows, 0 problems.

## names.tsv

Columns: `func`, `name`, `evidence`. One row per named function, kept by hand and merged into
`functions.tsv` on every build. Agents add names here, never in the TSVs.

- Evidence starting `lib` marks runtime library.
- A name ending `?` is INFERRED: from nearby strings or behaviour. Without `?` it is PROVED: read
  from the code. The evidence says what was read.
- A later PROVED reading replaces an INFERRED name. An INFERRED reading never replaces a PROVED one.

## The anchors checker

`tools/check_anchors.py`, adapted from `scripts/check_anchors_template.py`. Each anchor is one fact
verified by hand, asserted against the index: this site calls that function, this global is read at
that file offset, this function starts at that file offset. It prints `PASS` or `FAIL` per anchor
and exits 1 on any failure. Run it after every rebuild of the index.

## Pseudocode and coverage tables

One file per work package. Each function gets a heading with its address and name, its callers and
callees, the globals it touches, and pseudocode for every exit path. The file ends with a coverage
table:

| unit | functions | bytes | annotated in full | summarised | not done |
|---|---|---|---|---|---|
| … | … | … | … | … (what was condensed) | … (why) |
| **total** | | | | | |

The byte totals are the summed function extents, and must match the index's coverage figures.

## LESSONS.md

What this project learned that another project could use, in one fixed table so § Close-out in
`SKILL.md` can lift rows into the machine ledger without rewriting them:

```
| kind | name | where | pattern | evidence | level |
|---|---|---|---|---|---|
| compiler | Lattice C (stack probe) | file | `72 06 3B 26 17 00 77 03 E9 .. ..` | 170 functions, after push bp; sub sp,n | PROVED |
| trap | Packer named from a plan | - | - | the plan named PKLITE with no header evidence; no PKLITE string in the header | PROVED |
```

- `kind`, `name`, `where`, `pattern` and `evidence` follow `fingerprints.md` § Columns exactly, so
  a lifted row parses in the ledger. `convention` and `trap` rows write `-` for where and pattern.
- `level` is `PROVED` (measured on the bytes, with the command or offset in the evidence) or
  `INFERRED`. Close-out lifts only `PROVED` rows.
- A library function's signature is a `runtime` row; a linker's overlay thunk is an `overlay` row.
- Evidence describes the sample by what it is and the offsets measured, never by a path on this
  machine, so the row can be forwarded as it stands.
- Program-specific facts (addresses of game functions, global names, anchors) do not go here. They
  belong in `names.tsv` and the anchors checker.
