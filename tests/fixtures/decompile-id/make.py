#!/usr/bin/env python3
"""Build the synthetic executables the `decompile-id-*` fixtures run wf-decompile-id on.

    python3 -I tests/fixtures/decompile-id/make.py

Carried from claude-workforce fixtures/scripts/decompile-id-make.py (2670d1d8); the case folders
drop the `decompile-id-` prefix and the ledger sits under opencode-workforce/.

Every byte here is made up. No fixture copies a byte from a commercial executable: the code
shapes (a Lattice C stack probe, a PLINK86 thunk, a packed image with text at 0x1E, a packer's
mark at 0x1C or 0x1E) are written from the fingerprint rows' own descriptions, and the compressed
body of the packed cases is a SHA-256 stream, which has the entropy of compressed data and none
of its content.
Running it twice writes the same bytes, so `git status` after a run shows no change.
"""
import hashlib
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))

# Made-up 8086 that matches nothing: mov ax,1 / add ax,bx / mov [0010],ax / ret, repeated.
FILLER = bytes.fromhex("B8 01 00 01 D8 A3 10 00 C3 90")
# push bp; sub sp,8, then the Lattice stack probe (jb +6; cmp sp,[0017]; ja +3; jmp rel16).
LATTICE_FN = bytes.fromhex("55 83 EC 08 72 06 3B 26 17 00 77 03 E9 F0 FF 8B E5 5D C3")
# push bp; mov bp,sp: a generic prologue, which seeds an indexer and names no compiler.
GENERIC_FN = bytes.fromhex("55 8B EC 8B 46 04 5D C3")


def thunk(opcode, overlay, target):
    """One 12-byte PLINK86-shaped thunk: call far manager | overlay word | jmp far target."""
    return (bytes([opcode]) + struct.pack("<HH", 0x0123, 0x0200) + struct.pack("<H", overlay)
            + b"\xEA" + struct.pack("<HH", target, 0x0300))


def stream(n, seed):
    """n bytes of SHA-256 output: near 8 bits/byte, like a compressed body."""
    out, i = b"", 0
    while len(out) < n:
        out += hashlib.sha256(b"%s:%d" % (seed, i)).digest()
        i += 1
    return out[:n]


def mz(image, relocs=0, cs=0, ip=0, at_1c=b"", header_size=None):
    """An MZ file: header (relocation entries after the 0x1C bytes) then the image."""
    lfarlc = 0x1C + len(at_1c)
    table = b"\x00\x00\x00\x00" * relocs
    hdr_len = header_size or -(-(lfarlc + len(table)) // 16) * 16
    total = hdr_len + len(image)
    cp, cblp = -(-total // 512), total % 512
    header = struct.pack("<2s13H", b"MZ", cblp, cp, relocs, hdr_len // 16, 0x0100, 0xFFFF,
                         0x0010, 0x0200, 0, ip, cs, lfarlc, 0)
    header += at_1c + table
    assert len(header) <= hdr_len, "header overflows its paragraphs"
    return header.ljust(hdr_len, b"\x00") + image


def lattice_plink(opcode):
    code = FILLER * 6 + LATTICE_FN + FILLER * 3 + LATTICE_FN + FILLER * 2
    thunks = thunk(opcode, 1, 0x0010) + thunk(opcode, 2, 0x0040) + thunk(opcode, 3, 0x0080)
    return mz(code + thunks + FILLER * 4, relocs=2)


# A made-up stub that matches nothing.
PLAIN_STUB = bytes.fromhex("FA 8C C8 8E D8 BE 40 00 BF 00 01 B9 00 02 FC F3 A5 FB EB 00") * 2
# The unverified Patrician stub row's fixed bytes, with made-up operands in its wildcards.
PATRICIAN_STUB = bytes.fromhex("B8 34 12 BA 78 56 05 00 00 3B 06 02 00 72 10") + PLAIN_STUB


def packed(at_1c, relocs, stub=PLAIN_STUB):
    """A small stub at the entry, then a compressed-looking body hiding code shapes.

    The body carries a Lattice probe and a PLINK86 thunk pair on purpose: a script that
    fell through to the compiler rows on a packed image would name them."""
    body = (stream(700, b"body-a") + LATTICE_FN + thunk(0x9A, 1, 0x10) + thunk(0x9A, 2, 0x20)
            + stream(700, b"body-b"))
    # CS:IP FFF0:0100 puts the entry at image offset 0, as a COM-style stub does.
    return mz(stub + body, relocs=relocs, cs=0xFFF0, ip=0x0100, at_1c=at_1c, header_size=128)


LEDGER = """\
# Machine ledger (fixture)

Prose and a table that is not a fingerprint table are ignored:

| project | date |
|---|---|
| Example | 2026-12 |

| kind | name | where | pattern | evidence | first seen |
|---|---|---|---|---|---|
| overlay | ACME overlay manager | image | `"ACME Overlay Manager "` | fixture: string in the image | Example, 2026-12 |
| compiler | Broken row | file | `55 ZZ EC` | fixture: a token that is not a hex byte | Example, 2026-12 |
| runtime | Short row | file | `"x"` | fixture: five columns |
| trap | Hand-decoding | - | - | prose only, never matched | Example, 2026-12 |
"""


def cases():
    yield "lattice-plink", {"sample.exe": lattice_plink(0x9A)}
    yield "thunk-opcode-changed", {"sample.exe": lattice_plink(0x9B)}
    yield "bare", {"sample.exe": mz(FILLER * 8 + GENERIC_FN + FILLER * 8, relocs=1)}
    yield "truncated-header", {"sample.exe": b"MZ" + bytes(18)}
    yield "truncated-image", {"sample.exe": mz(FILLER * 60)[:200]}
    yield "ledger-bad-row", {
        "sample.exe": mz(FILLER * 4 + b"ACME Overlay Manager 3.0\x00" + FILLER * 4, relocs=1),
        "xdg/opencode-workforce/decompile/ledger.md": LEDGER.encode(),
    }
    yield "packed-unknown", {
        "sample.exe": packed(b"\x0F\x0DSynthetic Packer Test V1.00, (C) 2026 Nobody\x00", 1)}
    yield "unverified-row-skipped", {
        "sample.exe": packed(b"", 0, stub=PATRICIAN_STUB)}
    yield "lzexe-named", {"sample.exe": packed(b"LZ91", 0)}
    yield "lzexe-tag-changed", {"sample.exe": packed(b"LZ99", 0)}
    # A minor then a major version byte at 0x1C, then the copyright PKLite keeps at 0x1E.
    yield "pklite-named", {
        "sample.exe": packed(b"\x0E\x01PKLITE Copr. Synthetic Test, 2026\x00", 1)}


def main():
    for case, files in cases():
        for rel, data in files.items():
            path = os.path.join(HERE, case, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(data)
            print("%s/%s  %d bytes" % (case, rel, len(data)))


if __name__ == "__main__":
    main()
