#!/usr/bin/env python3
"""exestr.py - find the Japanese UTF-16 strings in the executable and what refers to them.

  python tools/exestr.py list [--ver V]     address, references, text
References: 'ptr' = a word holding the address (literal pools and tables), 'adr' = add rX, pc, #imm.
A string may also be reached by an offset from a neighbouring one; those show no reference.
"""
import os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armdis as A

GOOD = re.compile('[\u3040-\u30ff\uff01-\uff5e\u3000-\u3011\u4e00-\u9fff!-~ \n\u2460-\u2473\u203b\u2026\u2190-\u2193\u25a0-\u25ff\u2605\u2606\u300c-\u300f\u00d7]+$')
KANA = re.compile('[\u3040-\u30ff]')


def font_chars():
    b = open(os.path.join(A.ROOT, 'work/source/dec/MedarotACT_Font.bin'), 'rb').read()
    return set(b[16:16 + 4480].decode('utf-16le', 'ignore')) | {'\n'}


def strings(b):
    f = font_chars()
    ok = np.zeros(65536, bool)
    for c in f:
        ok[ord(c)] = True
    out = {}
    for shift in (0,):                                   # wide strings are 2-byte aligned
        u = np.frombuffer(b[:len(b) // 2 * 2], '<u2')
        good = ok[u] & (u != 0)
        edge = np.nonzero(np.diff(np.concatenate([[0], good.astype(np.int8), [0]])))[0]
        for s, e in zip(edge[::2], edge[1::2]):
            if e < len(u) and u[e] == 0:
                t = u[s:e].tobytes().decode('utf-16le')
                out[A.BASE + 2 * int(s)] = t
    return out


def refs(b, addrs):
    w = A.words(b)
    r = {a: [] for a in addrs}
    s = np.array(sorted(addrs))
    for i in np.nonzero(np.isin(w, s))[0]:
        r[int(w[i])].append(('ptr', A.BASE + 4 * int(i)))
    m = np.nonzero(((w & 0x0FFF0000) == 0x028F0000) | ((w & 0x0FFF0000) == 0x024F0000))[0]
    for i in m:
        v = int(w[i])
        k, imm = (v >> 8 & 15) * 2, v & 255
        imm = (imm >> k | imm << (32 - k)) & 0xffffffff if k else imm
        a = A.BASE + 4 * int(i) + 8 + (imm if v & 0x00800000 else -imm)
        if a in r:
            r[a].append(('adr', A.BASE + 4 * int(i)))
    return r


def real(b):
    """strings that hold kana or kanji and are referenced, or clearly Japanese"""
    s = strings(b)
    r = refs(b, s)
    out = []
    for a, t in sorted(s.items()):
        jp = len(re.findall('[\u3040-\u30ff\u4e00-\u9fff\uff01-\uff5e]', t))
        if not jp:
            continue
        kana = len(KANA.findall(t))
        if r[a] or kana * 2 >= len(t) and len(t) > 2:
            if a < 0x423000 and not r[a] and kana < 3:
                continue
            out.append((a, r[a], t))
    return out


def main():
    a = sys.argv[1:]
    ver = a[a.index('--ver') + 1] if '--ver' in a else 'kabuto'
    sys.stdout.reconfigure(encoding='utf-8')
    x = real(A.load(ver))
    for p, r, t in x:
        print('%x\t%s\t%r' % (p, ','.join('%s:%x' % q for q in r[:4]) + ('+%d' % (len(r) - 4) if len(r) > 4 else ''), t))
    print(len(x), 'strings', sum(len(t) for _, _, t in x), 'characters')


if __name__ == '__main__':
    main()
