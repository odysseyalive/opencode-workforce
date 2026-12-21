#!/usr/bin/env python3
"""index_starter.py — build a 16-bit x86 executable's index (index/*.tsv) in one pass, before anyone
reads its code.

    <venv>/bin/python -I index_starter.py --map PATH/TO/map.py [--names names.tsv] [outdir]

`--map` may be left out when DECOMPILE_MAP names the map module. `outdir` defaults to `index` in the
current directory. `--names` defaults to `names.tsv` beside the map module, read when it exists. The
script reads only what the map module hands it and writes only the TSV files in `outdir`. It prints
one summary line and exits 0. It exits 2 when it cannot start: no map module, a map module missing a
required name, or no capstone.

Generalised from the Wilderness (WILD.EXE, Lattice C 2.1, PLINK86 overlays) indexer, which reached
553 functions and 99.66 % of its code bytes with 0 decode problems. Everything specific to one
executable (its layout, its overlay or thunk scheme, its runtime library, its message file) comes
from the map module. The descent below is the same for every program.

Needs capstone. In the project, not system-wide:

    python3 -m venv .venv && .venv/bin/pip install capstone
    .venv/bin/python -I index_starter.py --map tools/map.py

A distribution package works too (Arch: python-capstone; Debian/Ubuntu: python3-capstone), because
`-I` still sees system site-packages. Capstone 5.0.7 produced the Wilderness numbers above.

Method (all from bytes):
 1. seeds = the map's seeds() (entry first) + every thunks() target + a prologue scan
    (55 83 EC nn / 55 81 EC nnnn / 55 8B EC by default) in each code unit;
 2. recursive descent per seed inside its unit; near call targets become new seeds, placed by the
    map's resolve(caller_unit, target);
 3. repeat the prologue scan over still-uncovered bytes until fixpoint, then seed the first byte of
    every uncovered non-zero run (a 'gap'), and fold gap fragments inside another function into it;
 4. operands -> DS xrefs (direct [disp16] = 'mem'; [reg+disp16] with reg != bp = 'idx' (disp = table
    base, inferred); immediates equal to a DS string start = 'imm' (inferred pointer); immediates fed
    to a pointer-operand FP helper = 'fpop'; DS words equal to a string start = 'dptr').

THE MAP MODULE INTERFACE
------------------------
A Python file the project writes and keeps (it is the project's knowledge of the executable's
layout, never this skill's). Loaded by path and run as Python, so only point --map at a file you
wrote or read. Its own directory goes on the end of sys.path, so it may import its siblings.
Every offset is an int. A "file" offset indexes the bytes `load()` returns. A "cs"
offset is the 16-bit near address code in a unit sees for its own bytes. A unit is named by a short
string (`R`, `O01`, `R2`, ...), and every index row writes addresses as `unit:cs_off`.

Required:

  load() -> bytes
      The whole executable file, read-only. Nothing else in the index is read from disk.

  units() -> [(name, file_start, file_end, cs_start), ...]
      Every CODE unit: a contiguous file range [file_start, file_end) whose first byte runs at CS
      offset cs_start. Near flow never leaves a unit (flow that does is a problem row). List code
      only: no thunk stubs, loader or data. coverage.tsv lists units in this order, and the prologue
      and gap scans run over them in this order.

  seeds() -> [(unit, cs_off, why), ...]
      Seeds the bytes cannot supply, in order, before the thunk seeds. The program entry comes first,
      with why 'entry'. Add a 'manual:<reason>' seed for code that nothing reaches but should be
      indexed (for example a body left behind a patched prologue).

  thunks() -> {cs_off: (unit, cs_off), ...}
      Far-call or overlay stubs: the stub at cs_off forwards to unit:cs_off. Every target is seeded
      with why 'thunk', in this dict's order. Return {} for a program with no stubs. Following a call
      THROUGH a stub is resolve()'s job, so resolve() normally consults this same table.

  resolve(caller_unit, target) -> (unit, cs_off, via)
      Which unit a near call or jump target means when code in caller_unit uses it. target is the
      16-bit operand. Return unit None when it cannot be placed, with via naming why ('unresolved',
      'mid-thunk'); each such target becomes a problems.tsv row. Otherwise via is '' for a plain
      target, or a short note written to calls.tsv's via column ('thunk@T:1234', 'ancestor').
      For an overlaid program this is where the overlay tree lives: a target in the root range is
      the root, a target in the stub range goes through thunks(), anything else is the caller's own
      overlay or one of its ancestors.

  ds_range() -> (file_start, file_end)
      The data segment's file range. DS offset = file offset - file_start. Strings are scanned there,
      and DS words are read there for pointer tables.

Optional (absent = the default shown):

  NO_GAP = set()            (unit, cs_off) pairs the gap pass must never seed.
  PROLOGUES = [b'\\x55\\x83\\xec', b'\\x55\\x81\\xec', b'\\x55\\x8b\\xec']
                            function-start byte patterns for the prologue scan. functions.tsv's
                            prologue column labels the three default patterns C / C / bp (C+probe
                            when `jb short; cmp sp,[mem]` follows the stack allocation) and every
                            other start 'none'.
  is_lib(unit, cs_off) -> bool    runtime-library code annotators skip (lib column 'lib'). A
                            names.tsv evidence starting 'lib' also marks it. Default: nothing.
  FP_HELPER_SIG = None      bytes every floating-point helper starts with (Lattice C: the 8087
                            flag test F6 06 7B 00 FF, `test byte [007B],0FFh`). Marks helpers
                            (lib column 'fp'), and a forward jmp inside one is recorded as a
                            tailjmp, not followed. None = no FP helper detection.
  FP_PTR_SIGS = ()          byte patterns in a helper's first 40 bytes that mark a binary helper
                            taking its second operand by DS pointer (Lattice C: 8B 5E 0C and
                            8B 76 0C). A constant pushed to one becomes an 'fpop' xref with the
                            double's initial value.
  message_funcs() -> {(unit, cs_off): label}
                            functions whose first argument is a message or resource id. Each call
                            with a constant id is listed in messages.tsv.
  write_messages(f, sites, unknown)
                            writes messages.tsv to the open file f, for a program whose ids index
                            a message file. sites = {id: ['func@site', ...]}; unknown = [(func_key,
                            unit, site, arg_source, label)] for calls whose id is computed. Without
                            it, messages.tsv is a generic id/nsites/sites table. Without
                            message_funcs, no messages.tsv is written.

A minimal map module, for a small-model MZ program with no overlays: a 0x200-byte header (MZ
header word 4, paragraphs, times 16), one code segment at CS offset 0, then the data segment. The
entry IP is MZ header word 10; the data segment starts where the entry's `mov ax,<DGROUP>` points.
Copy it to tools/map.py and replace the four numbers with your program's:

    import os
    EXE = os.environ.get('GAME_EXE', 'GAME.EXE')
    HDR, CODE_END, DATA_END, ENTRY_IP = 0x200, 0x4200, 0x6200, 0x0000

    def load():
        with open(EXE, 'rb') as f:
            return f.read()

    def units():
        return [('R', HDR, CODE_END, 0x0000)]

    def seeds():
        return [('R', ENTRY_IP, 'entry')]

    def thunks():
        return {}

    def resolve(caller_unit, target):
        if target < CODE_END - HDR:
            return 'R', target, ''
        return None, target, 'unresolved'

    def ds_range():
        return CODE_END, DATA_END

OUTPUTS (tab-separated; '#' lines are comments): functions, calls, xrefs, strings, globals,
switches, coverage, problems, and messages when the map names message functions. An empty
problems.tsv (header only) is the target: every row is a decode failure or flow the map could not
place, and each one is a hole in the map, not in the code.
"""
import argparse
import collections
import importlib.util
import os
import struct
import sys


def die(msg):
    print('index_starter: ' + msg, file=sys.stderr)
    sys.exit(2)


try:
    from capstone import Cs, CS_ARCH_X86, CS_MODE_16, CS_AC_READ, CS_AC_WRITE
    from capstone import x86_const as X
except ImportError:
    die('capstone is not importable by %s.\n'
             '  python3 -m venv .venv && .venv/bin/pip install capstone\n'
             '  then run this script with .venv/bin/python -I' % sys.executable)

REQUIRED = ('load', 'units', 'seeds', 'thunks', 'resolve', 'ds_range')


def load_map(path):
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        die('map module not found: %s' % path)
    sys.path.append(os.path.dirname(path))   # after the stdlib, so a sibling file cannot shadow it
    spec = importlib.util.spec_from_file_location('decompile_map', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    missing = [n for n in REQUIRED if not callable(getattr(mod, n, None))]
    if missing:
        die('map module %s lacks %s (see this script\'s docstring)' % (path, ', '.join(missing)))
    return path, mod


ap = argparse.ArgumentParser(description='Build index/*.tsv for a 16-bit x86 executable (method in the docstring).')
ap.add_argument('--map', default=os.environ.get('DECOMPILE_MAP'), help='map module path (or DECOMPILE_MAP)')
ap.add_argument('--names', help='names.tsv (default: beside the map module)')
ap.add_argument('outdir', nargs='?', default='index')
args = ap.parse_args()
if not args.map:
    ap.error('no map module: pass --map PATH or set DECOMPILE_MAP')
MAP_PATH, M = load_map(args.map)
OUT = args.outdir
NAMES_FILE = args.names or os.path.join(os.path.dirname(MAP_PATH), 'names.tsv')

D = M.load()
UNITS = {u[0]: tuple(u) for u in M.units()}   # name -> (name, fstart, fend, cs)
CODE_UNITS = list(UNITS)
DS_FILE0, DS_FILE1 = M.ds_range()
DS_END = DS_FILE1 - DS_FILE0
THUNKS = dict(M.thunks())   # cs -> (unit, off)
resolve = M.resolve
NO_GAP = set(getattr(M, 'NO_GAP', ()))
PROLOGUES = list(getattr(M, 'PROLOGUES', [b'\x55\x83\xec', b'\x55\x81\xec', b'\x55\x8b\xec']))
is_lib = getattr(M, 'is_lib', lambda u, off: False)
FP_SIG = getattr(M, 'FP_HELPER_SIG', None)
FP_PTR_SIGS = tuple(getattr(M, 'FP_PTR_SIGS', ()))
MSG_FUNCS = dict(M.message_funcs()) if hasattr(M, 'message_funcs') else {}
md = Cs(CS_ARCH_X86, CS_MODE_16)
md.detail = True


def ds_to_file(off):
    return DS_FILE0 + off


def unit_cs_range(u):
    _, a, b, cs = UNITS[u]
    return cs, cs + (b - a)


def ubytes(u):
    _, a, b, cs = UNITS[u]
    return cs, D[a:b]


def to_file(u, off):
    _, a, b, cs = UNITS[u]
    return a + off - cs


def is_fp_helper(u, start):
    f = to_file(u, start)
    return FP_SIG is not None and D[f:f + len(FP_SIG)] == FP_SIG

# ---------------------------------------------------------------- descent
insn_at = {}          # (unit, off) -> capstone insn
funcs = {}            # (unit, off) -> dict
seed_why = collections.defaultdict(set)
problems = []         # (unit, off, text)

TERM = {'ret', 'retf', 'iret', 'hlt'}


def decode(u, off):
    k = (u, off)
    if k in insn_at:
        return insn_at[k]
    cs, b = ubytes(u)
    i = off - cs
    if not (0 <= i < len(b)):
        return None
    for ins in md.disasm(b[i:i + 16], off, 1):
        insn_at[k] = ins
        return ins
    return None


def walk(fkey):
    """Recursive descent of one function; returns (set of insn offsets, [(site, target, kind)])."""
    u, start = fkey
    lo, hi = unit_cs_range(u)
    fp_dispatch = is_fp_helper(u, start)
    todo = [start]
    seen = set()
    calls = []
    while todo:
        a = todo.pop()
        while True:
            if a in seen:
                break
            if not (lo <= a < hi):
                problems.append((u, a, 'flow leaves unit from %s:%04x' % fkey)); break
            if (u, a) in funcs and a != start:
                break  # fell/jumped into another function start: tail/shared
            ins = decode(u, a)
            if ins is None:
                problems.append((u, a, 'undecodable byte in %s:%04x' % fkey)); break
            seen.add(a)
            m = ins.mnemonic
            nxt = a + ins.size
            if m not in TERM and m != 'jmp':
                FALLPRED[(u, nxt)] = ins
            if m in TERM:
                break
            if m == 'call':
                op = ins.operands[0]
                if op.type == X.X86_OP_IMM:
                    calls.append((a, op.imm & 0xFFFF, 'call'))
                elif op.type == X.X86_OP_MEM or op.type == X.X86_OP_REG:
                    calls.append((a, None, 'call-indirect'))
                a = nxt; continue
            if m == 'jmp':
                op = ins.operands[0]
                if op.type == X.X86_OP_IMM:
                    t = op.imm & 0xFFFF
                    if lo <= t < hi and t >= start and not fp_dispatch and not ((u, t) in funcs and t != start):
                        JUMP_TARGETS.add((u, t))
                        a = t; continue
                    calls.append((a, t, 'tailjmp'))
                else:
                    tg = switch_targets(u, ins)
                    if tg is None:
                        calls.append((a, None, 'jmp-indirect'))
                    else:
                        for t in tg:
                            if lo <= t < hi:
                                todo.append(t)
                                JUMP_TARGETS.add((u, t))
                            else:
                                problems.append((u, a, 'switch target %04x outside unit' % t))
                break
            if m.startswith('j') or m.startswith('loop') or m == 'jcxz':
                op = ins.operands[0]
                t = op.imm & 0xFFFF
                if lo <= t < hi:
                    todo.append(t)
                    JUMP_TARGETS.add((u, t))
                else:
                    problems.append((u, a, 'cond jump out of unit'))
            a = nxt
    return seen, calls


SWITCHES = {}   # (unit, jmp_off) -> dict(kind, table, n, targets, values)


FALLPRED = {}   # (unit, off) -> insn that falls through into off (recorded during descent)
JUMP_TARGETS = set()   # (unit, off) reached by a jump (labels): argument recovery does not walk back across them


def prev_insn(u, a):
    return FALLPRED.get((u, a))


def switch_targets(u, ins):
    """Decode a CS-resident switch dispatch through SI.  The two Lattice C forms (another compiler's
    switch shape falls through to 'jmp-indirect', and its arms are found later by the prologue and
    gap passes):
       dense : cmp si,n ; jae/ja dflt ; shl si,1 ; jmp cs:[si+T]       (n words at T)
       sparse: mov si,4*(n-1) ; L: cmp ax,cs:[si+V] ; jne ; jmp cs:[si+V+2] ; sub si,4 ; jns L
               ({value,target} pairs at V)"""
    if (u, ins.address) in SWITCHES:
        return SWITCHES[(u, ins.address)]['targets']
    op = ins.operands[0]
    if op.type != X.X86_OP_MEM or op.mem.segment != X.X86_REG_CS or op.mem.base != X.X86_REG_SI \
            or op.mem.index != X.X86_REG_INVALID:
        return None
    T = op.mem.disp & 0xFFFF
    p1 = prev_insn(u, ins.address)
    if p1 is None:
        return None
    cs, b = ubytes(u)
    rd = lambda off: struct.unpack_from('<H', b, off - cs)[0]
    if p1.mnemonic == 'shl':
        p2 = prev_insn(u, p1.address)
        p3 = prev_insn(u, p2.address) if p2 else None
        if not (p2 and p3 and p3.mnemonic == 'cmp' and p3.operands[1].type == X.X86_OP_IMM):
            return None
        n = p3.operands[1].imm + (1 if p2.mnemonic == 'ja' else 0)
        tg = [rd(T + 2 * i) for i in range(n)]
        SWITCHES[(u, ins.address)] = dict(kind='dense', table=T, n=n, targets=tg, values=list(range(n)), tbytes=2 * n)
        return tg
    if p1.mnemonic == 'jne':
        p2 = prev_insn(u, p1.address)
        p3 = prev_insn(u, p2.address) if p2 else None
        if not (p2 and p2.mnemonic == 'cmp' and p3 and p3.mnemonic == 'mov' and p3.operands[1].type == X.X86_OP_IMM):
            return None
        V = p2.operands[1].mem.disp & 0xFFFF
        n = p3.operands[1].imm // 4 + 1
        vals = [rd(V + 4 * i) for i in range(n)]
        tg = [rd(V + 4 * i + 2) for i in range(n)]
        SWITCHES[(u, ins.address)] = dict(kind='sparse', table=V, n=n, targets=tg, values=vals, tbytes=4 * n)
        return tg
    return None


def prologue_scan(u, covered):
    cs, b = ubytes(u)
    found = []
    for i in range(len(b) - 3):
        if cs + i in covered:
            continue
        if any(b[i:i + len(p)] == p for p in PROLOGUES):
            found.append(cs + i)
    return found


def add_seed(u, off, why):
    k = (u, off)
    seed_why[k].add(why)
    if k not in funcs:
        funcs[k] = {}
        return True
    return False


for su, so, why in M.seeds():
    add_seed(su, so, why)
for tcs, (u, o) in THUNKS.items():
    add_seed(u, o, 'thunk')

body = {}
for it in range(20):
    changed = True
    while changed:
        changed = False
        for k in list(funcs):
            if k in body:
                continue
            seen, calls = walk(k)
            body[k] = (seen, calls)
            for site, t, kind in calls:
                if t is None:
                    continue
                cu, co, via = resolve(k[0], t)
                if cu is None:
                    problems.append((k[0], site, '%s target %04x %s' % (kind, t, via)))
                    continue
                if add_seed(cu, co, kind):
                    changed = True
    # rewalk everything with final function set (so jumps into other starts split)
    body = {}
    for k in list(funcs):
        body[k] = walk(k)
    covered = collections.defaultdict(set)
    for (u, s), (seen, _) in body.items():
        for a in seen:
            ins = insn_at[(u, a)]
            covered[u].update(range(a, a + ins.size))
    for (su, sa), sw in SWITCHES.items():
        covered[su].update(range(sw['table'], sw['table'] + sw['tbytes']))
    new = 0
    for u in CODE_UNITS:
        for off in prologue_scan(u, covered[u]):
            if add_seed(u, off, 'prologue'):
                new += 1
    if not new:
        # gap pass: seed the first byte of every uncovered non-zero run (unreferenced code)
        for u in CODE_UNITS:
            cs, b = ubytes(u)
            i = 0
            while i < len(b):
                if cs + i in covered[u] or b[i] in (0, 0x90):
                    i += 1; continue
                if (u, cs + i) not in NO_GAP and add_seed(u, cs + i, 'gap'):
                    new += 1
                while i < len(b) and cs + i not in covered[u]:
                    i += 1
    if not new:
        break
    for k in funcs:
        if k not in body:
            body[k] = walk(k)

# final pass
problems.clear()
body = {k: walk(k) for k in funcs}
for k, (seen, calls) in body.items():
    for site, t, kind in calls:
        if t is not None and resolve(k[0], t)[0] is None:
            problems.append((k[0], site, '%s target %04x %s' % (kind, t, resolve(k[0], t)[2])))

# merge 'gap' fragments that lie inside another function's extent (dead case arms etc.)
ext = collections.defaultdict(list)
for k, (seen, _) in body.items():
    if seed_why[k] != {'gap'} and seen:
        ext[k[0]].append((k[1], max(a + insn_at[(k[0], a)].size for a in seen), k))
for k in [k for k in funcs if seed_why[k] == {'gap'}]:
    host = [h for (a, e, h) in ext[k[0]] if a < k[1] < e]
    if host:
        h = min(host, key=lambda h: k[1] - h[1])
        hs, hc = body[h]
        body[h] = (hs | body[k][0], hc + body[k][1])
        del body[k]; del funcs[k]

covered = collections.defaultdict(set)
for (u, s), (seen, _) in body.items():
    for a in seen:
        covered[u].update(range(a, a + insn_at[(u, a)].size))

tables = collections.defaultdict(set)
for (u, a), sw in SWITCHES.items():
    tables[u].update(range(sw['table'], sw['table'] + sw['tbytes']))
    covered[u].update(range(sw['table'], sw['table'] + sw['tbytes']))

# ---------------------------------------------------------------- strings
CODE_IMM = set()
for (u, a), ins in insn_at.items():
    if ins.mnemonic in ('mov', 'push') and ins.operands and ins.operands[-1].type == X.X86_OP_IMM:
        CODE_IMM.add(ins.operands[-1].imm & 0xFFFF)
DATA_WORDS = {struct.unpack_from('<H', D, ds_to_file(o))[0] for o in range(0, DS_END - 1, 2)}


def scan_strings():
    """Printable NUL-terminated runs.  Kept if mostly letters (>=3 chars), or if a code immediate (>=2 chars)
    or a DS word (>=3 chars) points at the run start (format strings such as "%.2f")."""
    out = []
    i = DS_FILE0
    while i < DS_FILE1:
        j = i
        while j < DS_FILE1 and (32 <= D[j] < 127 or D[j] in (9, 10, 13)):
            j += 1
        if j < DS_FILE1 and D[j] == 0 and j - i >= 2:
            txt = D[i:j]
            off = i - DS_FILE0
            letters = sum(chr(c).isalpha() or c == 32 for c in txt)
            wordy = len(txt) >= 3 and letters >= max(2, len(txt) // 2)
            pointed = (off >= 0x40 and off in CODE_IMM) or (len(txt) >= 3 and off >= 0x40 and off in DATA_WORDS)
            if wordy or pointed:
                out.append((off, i, txt.decode('latin1')))
            i = j + 1
        else:
            i = j + 1 if j == i else j
    return out


STRINGS = scan_strings()
# split runs at offsets that code immediates or DS words point to (e.g. a lookup table that runs
# straight into a file name with no NUL between them)
_cands = CODE_IMM | DATA_WORDS
_extra = []
for off, fo, txt in STRINGS:
    for c in sorted(_cands):
        if off < c < off + len(txt) - 1:
            if c < 0x100:
                continue   # small immediates are counts/offsets far more often than pointers
            sub = txt[c - off:]
            if sum(ch.isalpha() for ch in sub) >= 2:
                _extra.append((c, ds_to_file(c), sub))
STRINGS = sorted(set(STRINGS + _extra))
STR_AT = {s[0]: s for s in STRINGS}
STR_SPLIT = {e[0] for e in _extra}

# ---------------------------------------------------------------- FP helpers (identified by FP_HELPER_SIG)
fp_helpers = {k: True for k in funcs if is_fp_helper(*k)}

# ---------------------------------------------------------------- xrefs
xrefs = []   # (ds_off, kind, access, site_unit, site_off, site_file, func_unit, func_off, note)
func_of = {}
for k, (seen, _) in body.items():
    for a in seen:
        func_of.setdefault((k[0], a), k)

REGS_DS_DEFAULT = {X.X86_REG_BX, X.X86_REG_SI, X.X86_REG_DI, X.X86_REG_INVALID}

for (u, a), fk in sorted(func_of.items()):
    ins = insn_at[(u, a)]
    for op in ins.operands:
        if op.type == X.X86_OP_MEM:
            mem = op.mem
            if mem.base == X.X86_REG_BP or mem.index == X.X86_REG_BP:
                continue
            seg = mem.segment
            if seg not in (X.X86_REG_INVALID, X.X86_REG_DS):
                continue
            if mem.base not in REGS_DS_DEFAULT or mem.index not in REGS_DS_DEFAULT:
                continue
            disp = mem.disp & 0xFFFF
            direct = mem.base == X.X86_REG_INVALID and mem.index == X.X86_REG_INVALID
            if not direct and disp < 0x100:
                continue   # [reg+small] is a struct-member / pointer access, not a DS table
            acc = ('r' if op.access & CS_AC_READ else '') + ('w' if op.access & CS_AC_WRITE else '')
            if ins.mnemonic in ('lea',):
                acc = 'addr'
            if ins.mnemonic in ('push',) and not acc:
                acc = 'r'
            xrefs.append((disp, 'mem' if direct else 'idx', acc or '?', u, a, to_file(u, a), fk[0], fk[1],
                          ins.mnemonic + ' ' + ins.op_str))
        elif op.type == X.X86_OP_IMM and ins.mnemonic in ('mov', 'push'):
            v = op.imm & 0xFFFF
            if v in STR_AT and v >= 0x40 and (v >= 0x100 or v not in STR_SPLIT) and v not in (0xB800, 0xB000):
                xrefs.append((v, 'imm', 'addr', u, a, to_file(u, a), fk[0], fk[1], ins.mnemonic + ' ' + ins.op_str))

# argument recovery: walk back along fall-through predecessors from a call site
def reg_value(u, ins0, reg, limit=12):
    """Value of register `reg` just before ins0 if set by 'mov reg,imm' / 'xor reg,reg' earlier in the
    same straight-line run; None if unknown."""
    if (u, ins0.address) in JUMP_TARGETS:
        return None
    ins = FALLPRED.get((u, ins0.address))
    n = 0
    while ins is not None and n < limit:
        if ins.mnemonic in ('call',):
            return None
        _, wr = ins.regs_access()
        if reg in wr:
            if ins.mnemonic == 'mov' and ins.operands[1].type == X.X86_OP_IMM:
                return ins.operands[1].imm & 0xFFFF
            if ins.mnemonic == 'xor' and ins.operands[0].type == X.X86_OP_REG and ins.operands[1].type == X.X86_OP_REG \
                    and ins.operands[0].reg == ins.operands[1].reg:
                return 0
            if ins.mnemonic == 'inc' and ins.operands[0].type == X.X86_OP_REG:
                v = reg_value(u, ins, reg, limit - n)
                return None if v is None else (v + 1) & 0xFFFF
            return None
        if (u, ins.address) in JUMP_TARGETS:
            return None
        ins = FALLPRED.get((u, ins.address)); n += 1
    return None


def pushed_args(u, site, nargs=1, limit=40):
    """Return [(desc, value_or_None, push_insn)] for arg1..argn of the call at site (cdecl, right-to-left)."""
    out = []
    ins = None if (u, site) in JUMP_TARGETS else FALLPRED.get((u, site))
    n = 0
    while ins is not None and len(out) < nargs and n < limit:
        if ins.mnemonic == 'call':
            break
        if ins.mnemonic == 'push':
            op = ins.operands[0]
            if op.type == X.X86_OP_REG:
                out.append((md.reg_name(op.reg), reg_value(u, ins, op.reg), ins))
            elif op.type == X.X86_OP_IMM:
                out.append(('imm', op.imm & 0xFFFF, ins))
            else:
                out.append((ins.op_str, None, ins))
        if (u, ins.address) in JUMP_TARGETS:
            break
        ins = FALLPRED.get((u, ins.address)); n += 1
    return out


FP_PTR_OPS = {}   # binary FP helpers taking a pointer to the second operand (ret 2)
for (u, s_) in fp_helpers:
    f = to_file(u, s_)
    if any(p in D[f:f + 40] for p in FP_PTR_SIGS):
        FP_PTR_OPS[(u, s_)] = True

for k, (seen, calls) in body.items():
    u = k[0]
    for site, t, kind in calls:
        if kind != 'call' or t is None:
            continue
        cu, co, via = resolve(u, t)
        if (cu, co) not in FP_PTR_OPS:
            continue
        args = pushed_args(u, site, 1, limit=3)
        if args and args[0][1] is not None:
            v = args[0][1]
            if v < DS_END - 8:
                dv = struct.unpack_from('<d', D, ds_to_file(v))[0]
                pi = args[0][2]
                xrefs.append((v, 'fpop', 'addr', u, pi.address, to_file(u, pi.address), k[0], k[1],
                              'double %r -> %s:%04x' % (dv, cu, co)))

for o in range(0, DS_END - 1, 2):
    v = struct.unpack_from('<H', D, ds_to_file(o))[0]
    if v in STR_AT and v >= 0x40 and len(STR_AT[v][2]) >= 3 and not (o <= v < o + 2):
        xrefs.append((v, 'dptr', 'addr', 'D', o, ds_to_file(o), 'D', o, 'dw %04x at DS:%04x' % (v, o)))

# ---------------------------------------------------------------- messages
msg_sites = collections.defaultdict(list)
msg_unknown = []
for k, (seen, calls) in body.items():
    u = k[0]
    for site, t, kind in calls:
        if t is None:
            continue
        cu, co, via = resolve(u, t)
        if (cu, co) not in MSG_FUNCS:
            continue
        args = pushed_args(u, site, 1)
        if args and args[0][1] is not None:
            msg_sites[args[0][1]].append('%s:%04x@%s:%04x' % (k[0], k[1], u, site))
        else:
            msg_unknown.append((k, u, site, args[0][0] if args else '?', MSG_FUNCS[(cu, co)]))

# ---------------------------------------------------------------- write
os.makedirs(OUT, exist_ok=True)


def fname(k):
    return '%s:%04x' % k


# call edges
edge_rows = []
callers = collections.defaultdict(set)
for k, (seen, calls) in body.items():
    for site, t, kind in calls:
        if t is None:
            edge_rows.append((fname(k), '%s:%04x' % (k[0], site), '%05x' % to_file(k[0], site), '?', kind, ''))
            continue
        cu, co, via = resolve(k[0], t)
        tgt = '%s:%04x' % (cu, co) if cu else 'UNRESOLVED:%04x' % t
        edge_rows.append((fname(k), '%s:%04x' % (k[0], site), '%05x' % to_file(k[0], site), tgt, kind, via))
        if cu:
            callers[(cu, co)].add(k)


names = {}
if os.path.exists(NAMES_FILE):
    with open(NAMES_FILE) as nf:
        for line in nf:
            if line.startswith('#') or not line.strip():
                continue
            p = line.rstrip('\n').split('\t')
            names[p[0]] = (p[1], p[2] if len(p) > 2 else '')

with open(os.path.join(OUT, 'functions.tsv'), 'w') as f:
    f.write('func\tunit\tcs_off\tfile_off\tfile_end\tsize\tchunks\tninsn\tprologue\tseeds\tncallers\tncallees\tlib\tname\tname_evidence\n')
    for k in sorted(funcs, key=lambda k: to_file(*k)):
        seen, calls = body[k]
        if not seen:
            continue
        end = max(a + insn_at[(k[0], a)].size for a in seen)
        byts = set()
        for a in seen:
            byts.update(range(a, a + insn_at[(k[0], a)].size))
        chunks = sum(1 for x in byts if x - 1 not in byts and not (x - 1 in tables[k[0]]))
        b = D[to_file(*k):to_file(*k) + 3]
        pro = {b'\x55\x83\xec': 'C', b'\x55\x81\xec': 'C', b'\x55\x8b\xec': 'bp'}.get(b, 'none')
        if pro == 'C':
            # stack probe after the allocation: jb short ; cmp sp,[mem]  (Lattice C)
            j = to_file(*k) + (4 if b[1] == 0x83 else 5)
            if D[j] == 0x72 and D[j + 2] == 0x3B and D[j + 3] == 0x26:
                pro = 'C+probe'
        nm, ev = names.get(fname(k), ('', ''))
        lib = 'fp' if k in fp_helpers else ''
        if (nm and ev.startswith('lib')) or is_lib(*k):
            lib = lib or 'lib'
        f.write('\t'.join(map(str, [fname(k), k[0], '%04x' % k[1], '%05x' % to_file(*k), '%05x' % to_file(k[0], end),
                                    end - k[1], chunks, len(seen), pro, ','.join(sorted(seed_why[k])), len(callers[k]),
                                    len(calls), lib, nm, ev])) + '\n')

with open(os.path.join(OUT, 'xrefs.tsv'), 'w') as f:
    f.write('# section 1: DS references.  kind: mem=[disp16] direct (proved); idx=[reg+disp16] table base (inferred);\n')
    f.write('#   imm=immediate equal to a DGROUP string start (inferred pointer); fpop=address of a double operand passed to an FP\n#   helper (insn column shows the initial value in the file); dptr=DGROUP word equal to a string start (pointer table, inferred)\n')
    f.write('ds_off\tds_file\tkind\taccess\tsite\tsite_file\tfunc\tinsn\n')
    for r in sorted(xrefs):
        f.write('%04x\t%05x\t%s\t%s\t%s:%04x\t%05x\t%s:%04x\t%s\n' % (r[0], ds_to_file(r[0]), r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8]))
with open(os.path.join(OUT, 'calls.tsv'), 'w') as f:
    f.write('caller\tsite\tsite_file\tcallee\tkind\tvia\n')
    for r in sorted(edge_rows):
        f.write('\t'.join(r) + '\n')

refd = collections.defaultdict(list)
for r in xrefs:
    refd[r[0]].append('%s:%04x' % (r[3], r[4]))
with open(os.path.join(OUT, 'strings.tsv'), 'w') as f:
    f.write('# source: scan = printable NUL-terminated run (>=3 chars, mostly letters); split = suffix of a run that a pointer targets\n')
    f.write('ds_off\tfile_off\tlen\tsource\tnrefs\tref_sites\ttext\n')
    for off, fo, txt in STRINGS:
        rs = refd.get(off, [])
        f.write('%04x\t%05x\t%d\t%s\t%d\t%s\t%s\n' % (off, fo, len(txt), 'split' if off in STR_SPLIT else 'scan', len(rs), ','.join(rs[:8]) + (',...' if len(rs) > 8 else ''),
                                                 txt.replace('\\', '\\\\').replace('\t', '\\t').replace('\n', '\\n').replace('\r', '\\r')))

glob = collections.defaultdict(lambda: collections.Counter())
gfun = collections.defaultdict(set)
for r in xrefs:
    if r[1] in ('mem', 'idx'):
        glob[(r[0], r[1])][r[2]] += 1
        gfun[(r[0], r[1])].add('%s:%04x' % (r[6], r[7]))
with open(os.path.join(OUT, 'globals.tsv'), 'w') as f:
    f.write('ds_off\tfile_off\tkind\treads\twrites\trw\taddr\tnfuncs\tfuncs\tinit_bytes\tstring\n')
    for (off, kind), c in sorted(glob.items()):
        fo = ds_to_file(off)
        init = D[fo:fo + 4].hex() if fo + 4 <= len(D) else 'bss'
        s = STR_AT.get(off, (0, 0, ''))[2][:30]
        fs = sorted(gfun[(off, kind)])
        f.write('%04x\t%05x\t%s\t%d\t%d\t%d\t%d\t%d\t%s\t%s\t%s\n' % (off, fo, kind, c['r'], c['w'], c['rw'], c['addr'], len(fs),
                                                                  ','.join(fs[:6]) + (',...' if len(fs) > 6 else ''), init, s))

with open(os.path.join(OUT, 'problems.tsv'), 'w') as f:
    f.write('unit\toff\tfile\tproblem\n')
    for u, a, t in sorted(set(problems)):
        try:
            fo = '%05x' % to_file(u, a)
        except Exception:
            fo = '?'
        f.write('%s\t%04x\t%s\t%s\n' % (u, a, fo, t))

if MSG_FUNCS:
    with open(os.path.join(OUT, 'messages.tsv'), 'w') as f:
        if hasattr(M, 'write_messages'):
            M.write_messages(f, msg_sites, msg_unknown)
        else:
            f.write('# sites = func@call_site for calls to %s whose first argument is a constant.\n'
                    % ', '.join('%s=%s:%04x' % (lb, u, o) for (u, o), lb in sorted(MSG_FUNCS.items())))
            f.write('id\tnsites\tsites\n')
            for i in sorted(msg_sites):
                f.write('%d\t%d\t%s\n' % (i, len(msg_sites[i]), ','.join(msg_sites[i])))
            f.write('# call sites whose message id is not a constant (computed id):\n')
            for k, u, site, src, fn in sorted(msg_unknown):
                f.write('#\t%s:%04x@%s:%04x\t%s\targ1=%s\n' % (k[0], k[1], u, site, fn, src))

with open(os.path.join(OUT, 'switches.tsv'), 'w') as f:
    f.write('site\tsite_file\tfunc\tkind\ttable_cs\ttable_file\tn\tcase_value:target ...\n')
    for (u, a), sw in sorted(SWITCHES.items()):
        fk = func_of.get((u, a), ('?', 0))
        f.write('%s:%04x\t%05x\t%s:%04x\t%s\t%04x\t%05x\t%d\t%s\n' % (u, a, to_file(u, a), fk[0], fk[1], sw['kind'], sw['table'],
                to_file(u, sw['table']), sw['n'], ' '.join('%x:%04x' % (v, t) for v, t in zip(sw['values'], sw['targets']))))

# coverage
with open(os.path.join(OUT, 'coverage.tsv'), 'w') as f:
    f.write('unit\tfile_start\tfile_end\tcs_start\tbytes\tcovered(code+tables)\ttable_bytes\tnfuncs\tuncovered_runs(>=8 bytes, cs_off:len)\n')
    for u in CODE_UNITS:
        _, a, b, cs = UNITS[u]
        cov = covered[u]
        runs = []
        i = cs
        while i < cs + (b - a):
            if i not in cov:
                j = i
                while j < cs + (b - a) and j not in cov:
                    j += 1
                if j - i >= 8 and any(D[to_file(u, x)] for x in range(i, j)):
                    runs.append('%04x:%d' % (i, j - i))
                i = j
            else:
                i += 1
        nf = sum(1 for k in funcs if k[0] == u)
        f.write('%s\t%05x\t%05x\t%04x\t%d\t%d\t%d\t%d\t%s\n' % (u, a, b, cs, b - a, len(cov), len(tables[u]), nf, ' '.join(runs)))
print('functions', len(funcs), 'xrefs', len(xrefs), 'edges', len(edge_rows), 'strings', len(STRINGS),
      'fp helpers', len(fp_helpers), 'problems', len(set(problems)))
