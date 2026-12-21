<!-- decompile-fingerprints-version: 1 -->
<!-- origin: workforce | modifiable: true -->
# Decompile fingerprints: the stock table

`bin/wf-decompile-id` reads this table and the machine ledger, then matches every row against the
executable. This file ships with the skill and is replaced on every update, so **never add a local
row here**. A row you learn goes into the project's `LESSONS.md`, then into the machine ledger at
close-out (SKILL.md § Close-out), and reaches this file only when a maintainer harvests it at
release time.

## Columns

| column | what it holds |
|---|---|
| kind | `packer`, `compiler`, `runtime` and `overlay` rows are matched, and a match names something. `prologue-generic` rows are counted to seed an indexer and never name a compiler. `convention` and `trap` rows are prose for the reader and are never matched |
| name | what a match names |
| where | `entry`, `header`, `image`, `overlay` or `file`, optionally `@<offset>` to anchor the pattern at that offset from the region's start, optionally ` min <n>` to need n hits. `entry` is the CS:IP byte, `header` the MZ header, `image` the load image, `overlay` the bytes past it, `file` all of it |
| pattern | hex bytes (`9A`), one-byte wildcards (`..`), and quoted strings (`"Runtime error "`), separated by spaces |
| evidence | where the pattern was measured, and how. A row whose evidence begins with `unverified` is skipped by the script until someone checks it against a real sample or a cited published source |
| first seen | the project and month the row came from |

A row that does not parse is reported with its file and line number, and the run goes on without it.
Write a literal `|` inside a cell as `\|`.

## Rows

| kind | name | where | pattern | evidence | first seen |
|---|---|---|---|---|---|
| compiler | Lattice C (stack probe) | file | `72 06 3B 26 17 00 77 03 E9 .. ..` | `jb +6; cmp sp,[0017]; ja +3; jmp _stkovf`, right after `push bp; sub sp,n`. In 170 of WILD.EXE's 553 functions; the jump goes to `_stkovf`, which prints `*** STACK OVERFLOW ***`. The DS offset 0017 is where this build keeps its stack limit; another Lattice build may use another offset, which is a new row | Wilderness, 2026-12 |
| compiler | Lattice C (version string) | file | `"Lattice C "` | `Lattice C 2.1` at the start of WILD.EXE's data segment (file 0x25032, DS:0002), measured by searching the file | Wilderness, 2026-12 |
| overlay | PLINK86 (thunk table) | file | `9A .. .. .. .. .. .. EA .. .. .. .. 9A .. .. .. .. .. .. EA .. .. .. ..` | two 12-byte overlay thunks in a row. Each thunk is a `call far` to the overlay manager (offset and segment), the overlay number as a word, then a `jmp far` to the routine (offset and segment). WILD.EXE has 125 in one table, so this pair pattern hits 62 times there. The segments are wildcards: 0x0400 is particular to that file. One thunk alone is not enough: the single 12-byte shape matched 32 times by chance in a 258 KB Turbo Pascal program with no overlays, and two in a row matched none | Wilderness, 2026-12 |
| overlay | PLINK86 (loader message) | file | `"PLINK86 Overlay Loader"` | `PLINK86 Overlay Loader - $` at WILD.EXE file 0x881F, measured by searching the file | Wilderness, 2026-12 |
| runtime | Turbo Pascal runtime | file | `"!#$456789:;<=>?uRuntime error "` | the runtime's error-message table. Present once in each of three Patrician executables (the main program, a 3,456-byte helper and the setup program), in both language editions, each of which also carries `Portions Copyright (c) 1983,90 Borland` | Patrician, 2026-12 |
| runtime | Borland runtime copyright | file | `"Portions Copyright (c) 1983,"` | `Portions Copyright (c) 1983,90 Borland` in the same three Patrician executables. The year after the comma dates the runtime; which product version it maps to is not recorded here | Patrician, 2026-12 |
| prologue-generic | push bp; sub sp,imm8 | file | `55 83 EC ..` | seeds an indexer's prologue scan. MSC, Turbo C and others emit it as well, so it names no compiler. WILD.EXE: part of the 299 `push bp; sub sp,n` prologues | Wilderness, 2026-12 |
| prologue-generic | push bp; sub sp,imm16 | file | `55 81 EC .. ..` | as above, for a frame over 127 bytes | Wilderness, 2026-12 |
| prologue-generic | push bp; mov bp,sp | file | `55 8B EC` | the classic frame. WILD.EXE: 63 functions | Wilderness, 2026-12 |
| convention | Lattice C floating point | - | - | the double accumulator is AX:BX:CX:DX (AX holds sign and exponent, DX the lowest word). A binary operation takes its second operand by pointer pushed on the stack and pops it itself with `ret 2`; results come back in AX:BX:CX:DX. Library functions such as sqrt take the double on the stack as plain cdecl. An FP entry point tests a flag for an 8087 and runs either real `9B`-prefixed 8087 code or a software path, and a disassembler decodes both | Wilderness, 2026-12 |
| packer | LZEXE 0.90 | header@0x1C | `"LZ09"` | file(1) magic + ModdingWiki; no 0.90 sample yet (a 0.91 sample matched its sibling row). file(1) `magic/Magdir/msdos`: `>0x1c string LZ09 LZEXE v0.90 compressed`. ModdingWiki notes the tag is sometimes changed; the identify script prints a hint, never a name, for four other printable characters there | published sources, 2026-12 |
| packer | LZEXE 0.91 | header@0x1C | `"LZ91"` | file(1) magic + ModdingWiki; matched on a real sample (an LZEXE-packed DOS installer: `LZ91` at 0x1C, 0 relocations, entry deep in the image). file(1) `magic/Magdir/msdos`: `>0x1c string LZ91 LZEXE v0.91 compressed` | published sources, 2026-12; real sample 2026-12-21 |
| packer | PKLITE | header@0x1E | `"PKLITE Copr."` | file(1) magic + ModdingWiki; matched on a real sample (a PKLITE-packed DOS game: bytes `14 11` at 0x1C, then "PKLITE Copr. 1990-92 PKWARE Inc." at 0x1E, 1 relocation, entry at image +0). file(1) `magic/Magdir/msdos`: `>0x1e string PKLITE\ Copr.`, with the comment 'Yes, this really is "Copr", not "Corp."'. It sits at 0x1E, after a minor and a major version byte at 0x1C (the major's low 4 bits are the version, 0x10 means extra, 0x20 large). ModdingWiki notes the message is known to be replaced; the identify script prints a hint, never a name, for other text at 0x1E | published sources, 2026-12; real sample 2026-12-21 |
| packer | unidentified stub (Patrician PLAYER and SCHLACHT) | entry | `B8 .. .. BA .. .. 05 00 00 3B 06 02 00 72 ..` | unverified as to which packer: the first bytes at the entry of both packed Patrician files (CS:IP FFF0:0100, so the entry is image offset 0), followed by a `Not enough memory$` message. Their headers hold `0F 0D` at 0x1C and ASCII text from 0x1E. The 0x1E text sits where PKLite keeps its copyright; the 0x1C bytes are not a known PKLite version (0x0D & 0x0F = 13); unproven until unpacked. Neither file holds LZEXE's tag or PKLite's copyright. Name the packer only after unpacking proves it | Patrician, 2026-12 |

## Published sources

The LZEXE and PKLITE rows are matched on these sources, not on a sample: no file packed by
either is on the machine they were written on. A sample that disagrees wins, and the row changes.

- file(1) magic database, `magic/Magdir/msdos`, https://github.com/file/file (master, fetched
  2026-12-20): the LZ09, LZ91 and `PKLITE Copr.` entries quoted in the rows.
- ModdingWiki, LZEXE: https://moddingwiki.shikadi.net/wiki/LZEXE
- ModdingWiki, PKLite: https://moddingwiki.shikadi.net/wiki/PKLite
