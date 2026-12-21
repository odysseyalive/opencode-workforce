<!-- decompile-ref-version: 1 -->
# Decompile traps

Each trap is a rule, the test that shows it is happening, and where it came from. Most of them come
from the Patrician decompile, a DOS game run with a small local model, which stalled in its
unpacking step while the Wilderness method had long since finished its index. Check yourself against the tests at
the start of every phase.

## 1. Never decode opcodes by hand

**Rule:** run the disassembler and read what comes back. Never work out an instruction from hex in
your own reasoning.
**Test:** your reasoning holds a hex byte you are about to interpret ("0xF9 then 0xE2, so that's…").
Stop and run the disassembler on that offset.
**Where from:** the Patrician run filled pages of reasoning ("Hmm… wait… 0xF9E2??") over a 15-byte
loop that one disassembler call answers.

## 2. Never write your own CPU emulator

**Rule:** to run an unpacker stub or check a fact at run time, use a known unpacker or a real emulator
with a debugger (for DOS, DOSBox-X), never a home-grown CPU emulator. Dump the unpacked image from
the emulator's memory once the stub has jumped to the real entry point. No step-by-step unpacking
recipe ships here yet: one goes in only after it has been run and recorded.
**Test:** you are writing code that implements instructions, flags or segment arithmetic.
**Where from:** Patrician's home-grown unpacker, an emulator for the stub, grew past 750 lines; it
produced the images, then stalled for hours on the relocation list. The PLAYER and SCHLACHT
images came out at 85,824 and 96,080 bytes, but the relocation files were empty because of a
one-line bug, and the model hand-traced the 15-byte relocation loop instead of logging the writes.

## 3. Identify the packer and compiler by signature before planning around them

**Rule:** run `wf-decompile-id` before a plan names a packer, compiler or overlay manager, and quote
its evidence line in the plan. On `packed, packer unknown`, the plan's first step is unpacking,
and a `hint:` line under it names a layout the header resembles, never the packer.
**Test:** a plan or a note names a packer or compiler with no byte offset and bytes behind it.
**Where from:** Patrician's plan named PKLITE with no header evidence. Both packed files hold two
bytes at 0x1C (`0F 0D`) and ASCII text from 0x1E. The 0x1E text sits where PKLite keeps its
copyright, which is known to be replaced; the 0x1C bytes are not a known PKLite version (PKLite
keeps a minor then a major version byte there, and 0x0D & 0x0F = 13 is not one); unproven until
unpacked. Neither file holds a PKLITE or LZEXE string, so the packer is still unknown.

## 4. Re-measure facts carried in from an earlier plan

**Rule:** a fact that came from an earlier run's plan, a brief or another session is re-measured on
the bytes before anything is built on it. Note the command you measured it with.
**Test:** a plan step rests on a fact whose only source is another document.
**Where from:** Patrician's plan named PKLITE with no header evidence, and every stage after it
was built on a fact nobody had measured.

## 5. Keep the reference phase light

**Rule:** while reading, each function gets pseudocode, its callers and callees, its globals and an
entry in the coverage table. No per-function source rewrite, test twin, second read in a fresh
session, or bit-exact arithmetic library; those belong to the port, after the reference.
**Test:** a plan step, or one function, calls for more than one artifact besides its pseudocode
section.
**Where from:** Patrician's plan required Pascal source, hand-traced case files and a TypeScript
twin per procedure, a re-read of each in a fresh session, and an exact 48-bit real type, all inside
the reference phase. The run finished three of the plan's 22 stages, so none of that was written.
What it did do was view all 1,240 decoded assets, in stage 2.

## 6. Build the index before reading

**Rule:** no function is read for meaning before the index exists and its exit check passes
(SKILL.md § Phases, phase 3).
**Test:** you are reading a function's code and there is no `index/functions.tsv`.
**Where from:** Patrician's plan required a per-segment inventory driven by `objdump` inside the
reference phase, with no index, so every later question would have started from the bytes again.
The run never reached that stage.

## 7. Run work packages in parallel

**Rule:** after the index, split the code into packages and run each in its own agent at the same
time.
**Test:** the reading phase has one thread and a queue of segments.
**Where from:** Patrician's plan ran its 22 stages one after another in one thread. Wilderness read
four packages in parallel.

## 8. Put a strong model on the hard steps

**Rule:** use a strong model for identifying, unpacking, the container map, the index and the
engine's entry points. A small model is fine for mechanical extraction and for writing up file
formats once the index exists.
**Test:** a small model is unpacking, writing the map module, or naming engine functions.
**Where from:** Patrician used a mixture-of-experts model with 3 billion active parameters for
unpacking and reverse engineering.

## 9. Ban nothing the method needs

**Rule:** the method needs a disassembler library (capstone, in a project-local virtual environment)
and, for packed files, a real emulator with a debugger. If a plan forbids installing or running
them, ask the user to allow them before starting. The reference itself is still built by reading
code, not by running the program.
**Test:** a plan forbids installs or running the program, and the identify step printed
`packed, packer unknown` or the index has no disassembler.
**Where from:** Patrician's plan forbade installs and running the game. Its owner later allowed
capstone in a project-local virtual environment and DOSBox-X for unpacking and checking facts.
