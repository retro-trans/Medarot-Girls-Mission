#!/usr/bin/env python3
"""blz.py - backward LZ used for the compressed .code of an ExeFS.  python tools/blz.py test FILE"""
import struct, sys


def compress(data, depth=24):
    """compress so that ctr3ds.blz_decompress (and the console) gives data back, in place"""
    s = bytes(data[::-1])                                # work on the reversed file: ordinary forward LZ
    n, i = len(s), 0
    last, prev = {}, [0] * n
    toks = []                                            # (literal byte) or (length, distance)
    out_len = [0]
    ins = 0
    append = toks.append
    while i < n:
        while ins < i:                                   # register every position before i
            k = s[ins:ins + 3]
            prev[ins] = last.get(k, -1)
            last[k] = ins
            ins += 1
        best, bd = 2, 0
        if i + 3 <= n:
            c, t = last.get(s[i:i + 3], -1), depth
            m = min(18, n - i)
            while c >= 0 and i - c <= 4098 and t:
                d = i - c
                if d >= 3 and s[c + best:c + best + 1] == s[i + best:i + best + 1]:
                    l = 3
                    while l < m and s[c + l] == s[i + l]:
                        l += 1
                    if l > best:
                        best, bd = l, d
                        if l == m:
                            break
                c = prev[c]
                t -= 1
        if best > 2:
            append((best, bd)); i += best
        else:
            append(s[i]); i += 1
    # the start of the file (the end of s) stays raw where compressing would overwrite unread input
    out, src, group = bytearray(), 0, 0
    best_cut, best_gain = (0, 0), 0
    for g in range(0, len(toks), 8):
        part, c = bytearray([0]), 0
        for j, t in enumerate(toks[g:g + 8]):
            if isinstance(t, tuple):
                c |= 0x80 >> j
                v = (t[0] - 3) << 12 | (t[1] - 3)
                part += bytes((v >> 8, v & 255))
                src += t[0]
            else:
                part.append(t)
                src += 1
        part[0] = c
        out += part
        if src - len(out) >= best_gain:                  # best place to stop compressing
            best_gain, best_cut = src - len(out), (src, len(out))
    src, clen = best_cut
    raw = s[src:]                                        # stays as it is, in front
    body = raw[::-1] + bytes(out[:clen][::-1])
    padn = -len(body) % 4
    foot = 8 + padn
    total = len(body) + foot
    return body + b'\xff' * padn + struct.pack('<II', (clen + foot) | foot << 24, len(data) - total)


if __name__ == '__main__':
    import ctr3ds, time
    d = open(sys.argv[2], 'rb').read()
    t = time.time()
    c = compress(d)
    print(len(d), '->', len(c), 'round trip', ctr3ds.blz_decompress(c) == d, '%.0f s' % (time.time() - t))
