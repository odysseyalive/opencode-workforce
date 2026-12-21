#!/usr/bin/env python3
"""check_anchors.py — regression check: the index must reproduce the anchors verified by hand.

    python3 -I check_anchors.py [indexdir]     (default: index in the current directory; no capstone)

Copy this template into the project (tools/check_anchors.py) and replace the commented examples
below with the project's own anchors: facts proved by hand from the bytes (a global read at a site,
a call edge, a function at a file offset). Run it after every rebuild of the index by
index_starter.py. A rebuild that loses an anchor means the map module or the indexer changed what
it finds, and the index is not to be trusted until the cause is known.

Prints one PASS or FAIL line per anchor. Exits 0 when every anchor holds, and 1 when any fails or
when no anchor is defined yet, so a fresh copy can never pass by checking nothing.

Generalised from the Wilderness (WILD.EXE) check. The examples are its anchors, left as comments.
"""
import csv, os, sys
IDX = sys.argv[1] if len(sys.argv) > 1 else 'index'


def rows(name):
    with open(os.path.join(IDX, name)) as f:
        return list(csv.DictReader((l for l in f if not l.startswith('#')), delimiter='\t'))


X = rows('xrefs.tsv')
C = rows('calls.tsv')
F = {r['func']: r for r in rows('functions.tsv')}
ok = True
n = 0


def check(cond, msg):
    global ok, n
    print(('PASS ' if cond else 'FAIL ') + msg)
    ok &= bool(cond)
    n += 1


sites = {(r['ds_off'], r['site_file']) for r in X}     # (DS offset, file offset of the referencing insn)
calls = {(r['site_file'], r['callee']) for r in C}     # (file offset of the call, callee unit:off)

# --- anchors: replace these examples with the project's own ---------------------------------
#
# A global read or written at known sites (xrefs.tsv: ds_off, site_file):
# for f in ('0b5ac', '0b6ff', '0b714', '0b761', '1ba0b', '1bd25'):
#     check(('c64a', f) in sites, 'DS:C64A (edition lock) referenced at file %s' % f)
#
# A table indexed at known sites (an 'idx' xref has the table base as ds_off):
# for f in ('0b5b7', '0b71b'):
#     check(('d432', f) in sites, 'DS:D432 (country table) indexed at file %s' % f)
#
# A call edge (calls.tsv: site_file, callee):
# check(('0b5c3', 'R2:ae50') in calls, 'call at file B5C3 -> R2:ae50 (sprintf)')
#
# A function found at its file offset (functions.tsv: func -> file_off):
# check(F.get('O15:53e5', {}).get('file_off') == '0b565', 'title routine O15:53e5 at file 0xB565')
#
# A string referenced from a known site (xrefs.tsv: ds_off, site as unit:off):
# check(any(r['ds_off'] == '97ca' and r['site'] == 'R:28d6' for r in X), '"MESSAGES.TXT" (DS:97CA) opened by main at R:28d6')
#
# ---------------------------------------------------------------------------------------------

if not n:
    print('FAIL no anchors defined yet: add check() lines above (examples in the comments)')
    ok = False
sys.exit(0 if ok else 1)
