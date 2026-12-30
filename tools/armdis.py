#!/usr/bin/env python3
"""armdis.py - look things up in the decompressed executable (ARM11, loaded at 0x100000).

  python tools/armdis.py ADDR [COUNT] [--ver V]       disassemble
  python tools/armdis.py func ADDR [--ver V]          the whole function around ADDR
  python tools/armdis.py xref ADDR [--ver V]          bl/b callers and literal-pool references
  python tools/armdis.py str TEXT [--ver V]           places of an ASCII or UTF-16 string, with references
"""
import os, struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x100000


def load(ver='kabuto'):
    return open(os.path.join(ROOT, 'work/source/%s/content0/exefs/code.dec.bin' % ver), 'rb').read()


md = Cs(CS_ARCH_ARM, CS_MODE_ARM)


def dis(b, a, n):
    for i in range(n):
        w = b[a - BASE:a - BASE + 4]
        r = next(md.disasm(w, a), None)
        t = '%s %s' % (r.mnemonic, r.op_str) if r else '.word'
        if r and '[pc' in t:
            try:
                q = a + 8 + int(t.split('#')[1].rstrip(']'), 0)
                v = struct.unpack_from('<I', b, q - BASE)[0]
                t += '   ; =0x%x' % v
                s = b[v - BASE:v - BASE + 40].split(b'\0')[0] if BASE <= v < BASE + len(b) else b''
                if len(s) > 3 and all(32 <= c < 127 for c in s):
                    t += ' "%s"' % s.decode()
            except (IndexError, ValueError, struct.error):
                pass
        print('%08x  %08x  %s' % (a, struct.unpack('<I', w)[0], t))
        a += 4


def words(b):
    import numpy as np
    return np.frombuffer(b[:len(b) // 4 * 4], '<u4')


def xref(b, a):
    import numpy as np
    w = words(b)
    out = [('lit', BASE + 4 * int(i)) for i in np.nonzero(w == a)[0]]
    c = (w & 0x0E000000) == 0x0A000000
    i = np.nonzero(c)[0]
    off = (w[i] & 0xFFFFFF).astype(np.int64)
    off = np.where(off & 0x800000, off - 0x1000000, off)
    t = BASE + 4 * i + 8 + 4 * off
    return out + [('bl' if w[j] >> 24 & 1 else 'b', BASE + 4 * int(j)) for j in i[t == a]]


def bounds(b, a):
    """push {..., lr} at or before a, to the last return before the next push"""
    s = a
    while struct.unpack_from('<I', b, s - BASE)[0] & 0xFFFF4000 != 0xE92D4000:
        s -= 4
    e = a + 4
    while struct.unpack_from('<I', b, e - BASE)[0] & 0xFFFF4000 != 0xE92D4000:
        e += 4
    return s, e


def main():
    a = sys.argv[1:]
    ver = 'kabuto'
    if '--ver' in a:
        i = a.index('--ver'); ver = a[i + 1]; del a[i:i + 2]
    b = load(ver)
    if a[0] == 'xref':
        for k, x in xref(b, int(a[1], 0)):
            print(k, hex(x))
    elif a[0] == 'func':
        s, e = bounds(b, int(a[1], 0))
        dis(b, s, (e - s) // 4)
    elif a[0] == 'str':
        for enc in ('latin1', 'utf-16le'):
            k, p = a[1].encode(enc, 'ignore'), -1
            while k and (p := b.find(k, p + 1)) >= 0:
                print(enc, hex(BASE + p), [(t, hex(x)) for t, x in xref(b, BASE + p)][:12])
    else:
        dis(b, int(a[0], 0), int(a[1], 0) if len(a) > 1 else 40)


if __name__ == '__main__':
    main()
