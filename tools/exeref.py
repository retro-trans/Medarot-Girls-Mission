#!/usr/bin/env python3
"""exeref.py - places where the code computes the address of a string as 'loaded base + constant'.

  python tools/exeref.py [VER]      all such references to Japanese strings

exestr.refs finds pointers and pc-relative adds; this follows constants through each function for the third kind:
ldr rB, =base ... add rD, rB, #n. Straight-line approximation: a call forgets r0-r3, ip and lr, branches are ignored.
"""
import bisect, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import armdis as A

RODATA = 0x423000


def rot(w):
    r, i = (w >> 8 & 15) * 2, w & 255
    return ((i >> r) | (i << (32 - r))) & 0xFFFFFFFF if r else i


def based(b, spans):
    """[(address of the add, computed address, base, register)] for sums inside spans [(start, end)]"""
    code = np.frombuffer(b[:RODATA - A.BASE], '<u4').tolist()
    spans = sorted(spans)
    st = [s[0] for s in spans]

    def hit(v):
        i = bisect.bisect_right(st, v) - 1
        return i >= 0 and v < spans[i][1]
    out = []
    reg = {}
    for i, w in enumerate(code):
        op, cond = w >> 24 & 15, w >> 28
        if cond == 15:
            if op in (10, 11):                           # blx
                for r in (0, 1, 2, 3, 12, 14):
                    reg.pop(r, None)
            continue
        if w & 0xFFFF4000 == 0xE92D4000:                 # push {.., lr}: next function
            reg = {}
            continue
        if op == 11 or w & 0x0FFFFFF0 == 0x012FFF30:     # bl, blx reg
            for r in (0, 1, 2, 3, 12, 14):
                reg.pop(r, None)
            continue
        if op in (10,) or op >= 12:
            continue
        rd, rn = w >> 12 & 15, w >> 16 & 15
        if w & 0x0F7F0000 == 0x051F0000:                 # ldr rd, [pc, #n]
            k = i + 2 + ((w & 0xFFF) if w & 0x800000 else -(w & 0xFFF)) // 4
            if 0 <= k < len(code) and 0x400000 <= code[k] < 0x4C0000:
                reg[rd] = (code[k], code[k])
            else:
                reg.pop(rd, None)
            continue
        kind = w & 0x0FE00000
        if kind in (0x02800000, 0x02400000):             # add / sub immediate
            if rn in reg:
                v = reg[rn][0] + (rot(w) if kind == 0x02800000 else -rot(w))
                if hit(v):
                    out.append((A.BASE + 4 * i, v, reg[rn][1], rd))
                reg[rd] = (v, reg[rn][1])
            elif cond == 14:
                reg.pop(rd, None)
            continue
        if w & 0x0FFF0FF0 == 0x01A00000 and (w & 15) in reg:      # mov rd, rm
            reg[rd] = reg[w & 15]
            continue
        if w & 0x0E000000 == 0x08000000:                 # ldm / stm
            if w & 0x00100000:
                for r in range(15):
                    if w >> r & 1:
                        reg.pop(r, None)
            if w & 0x00200000:
                reg.pop(rn, None)
            continue
        if w & 0x0C000000 == 0x04000000:                 # ldr / str: pre-indexed [rB, #n]! or plain
            if w & 0x01200000 == 0x01200000 and rn in reg:
                v = reg[rn][0] + ((w & 0xFFF) if w & 0x800000 else -(w & 0xFFF))
                if hit(v):
                    out.append((A.BASE + 4 * i, v, reg[rn][1], rn))
                reg[rn] = (v, reg[rn][1])
            if w & 0x00100000:
                reg.pop(rd, None)
            continue
        if cond == 14 and w & 0x0C000000 == 0 and w & 0x01900000 != 0x01100000:
            reg.pop(rd, None)
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    import exe
    for v in sys.argv[1:] or ['kabuto', 'kuwagata']:
        b = A.load(v)
        st = exe.scan(b)
        for at, a, base, r in based(b, [(a, a + 2 * len(t) + 2) for a, t, q in st if a >= RODATA]):
            i, (s, t, q) = next((i, x) for i, x in enumerate(st) if x[0] <= a < x[0] + 2 * len(x[1]) + 2)
            print(v, 'add at %x (base %x, r%d) -> %x string %d+%d %r' % (at, base, r, a, i, (a - s) // 2, t[(a - s) // 2:][:40]))


if __name__ == '__main__':
    main()
