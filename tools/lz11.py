#!/usr/bin/env python3
"""lz11.py - Nintendo LZ11 (type 0x11) codec used by almost every file in the game's RomFS.

  python tools/lz11.py d IN OUT        decompress
  python tools/lz11.py c IN OUT        compress
  python tools/lz11.py all SRC DST     decompress a RomFS tree in parallel (sound and video are skipped)
"""
import os, sys


def is_lz11(b):
    return len(b) > 4 and b[0] == 0x11


def decompress(b):
    if b[0] != 0x11:
        raise ValueError('not LZ11')
    size, i = int.from_bytes(b[1:4], 'little'), 4
    if not size:
        size, i = int.from_bytes(b[4:8], 'little'), 8
    out = bytearray()
    n = len(b)
    while len(out) < size:
        flags = b[i]
        i += 1
        for k in range(8):
            if len(out) >= size:
                break
            if not flags & (0x80 >> k):
                out.append(b[i])
                i += 1
                continue
            t = b[i] >> 4
            if t == 0:
                ln = ((b[i] & 15) << 4 | b[i + 1] >> 4) + 0x11
                i += 1
            elif t == 1:
                ln = ((b[i] & 15) << 12 | b[i + 1] << 4 | b[i + 2] >> 4) + 0x111
                i += 2
            else:
                ln = t + 1
            d = ((b[i] & 15) << 8 | b[i + 1]) + 1
            i += 2
            p = len(out) - d
            if p < 0:
                raise ValueError('bad reference')
            if d >= ln:
                out += out[p:p + ln]
            else:
                s = bytes(out[p:])
                out += (s * (ln // d + 1))[:ln]
    return bytes(out[:size])


def compress(b, chain=48):
    """hash chains with greedy matching; never uses distance 1, as the original encoder does (VRAM safe)"""
    n = len(b)
    out = bytearray(b'\x11' + n.to_bytes(3, 'little')) if n < 1 << 24 else bytearray(b'\x11\0\0\0' + n.to_bytes(4, 'little'))
    table, i = {}, 0
    get = table.get
    while i < n:
        flags, body = 0, bytearray()
        for k in range(8):
            if i >= n:
                break
            best, dist = 0, 0
            c = get(b[i:i + 3]) if i + 3 <= n else None
            if c:
                cap = min(n - i, 0x10110)
                for p in reversed(c[-chain:]):
                    d = i - p
                    if d > 4096:
                        break
                    if d < 2 or (best and b[p + best:p + best + 1] != b[i + best:i + best + 1]):
                        continue
                    ln = 3
                    while ln + 32 <= cap and b[p + ln:p + ln + 32] == b[i + ln:i + ln + 32]:
                        ln += 32
                    while ln < cap and b[p + ln] == b[i + ln]:
                        ln += 1
                    if ln > best:
                        best, dist = ln, d
                        if ln >= cap or ln > 512:
                            break
            if best >= 3:
                flags |= 0x80 >> k
                d = dist - 1
                if best <= 16:
                    body += bytes((best - 1 << 4 | d >> 8, d & 255))
                elif best <= 0x110:
                    x = best - 0x11
                    body += bytes((x >> 4, (x & 15) << 4 | d >> 8, d & 255))
                else:
                    x = best - 0x111
                    body += bytes((0x10 | x >> 12, x >> 4 & 255, (x & 15) << 4 | d >> 8, d & 255))
            else:
                best = 1
                body.append(b[i])
            for p in range(i, min(i + best, n - 2)) if best <= 64 else list(range(i, i + 32)) + list(range(i + best - 32, min(i + best, n - 2))):
                key = b[p:p + 3]
                q = get(key)
                if q is None:
                    table[key] = [p]
                else:
                    q.append(p)
                    if len(q) > 4 * chain:
                        del q[:-chain]
            i += best
        out.append(flags)
        out += body
    while len(out) % 4:
        out.append(0)
    return bytes(out)


def _one(a):
    s, d = a
    b = open(s, 'rb').read()
    try:
        o = decompress(b) if is_lz11(b) else b
        ok = is_lz11(b)
    except (ValueError, IndexError):
        o, ok = b, False
    os.makedirs(os.path.dirname(d), exist_ok=True)
    open(d, 'wb').write(o)
    return ok


def main():
    a = sys.argv[1:]
    if len(a) != 3:
        sys.exit(__doc__)
    if a[0] == 'all':
        from multiprocessing import Pool
        jobs = [(os.path.join(r, n), os.path.join(a[2], os.path.relpath(os.path.join(r, n), a[1])))
                for r, _, fs in os.walk(a[1]) for n in fs if not n.endswith(('.bcstm', '.bcsar', '.moflex'))]
        with Pool(max(1, os.cpu_count() // 2)) as p:
            r = p.map(_one, jobs, 32)
        print(len(r), 'files,', sum(r), 'were LZ11')
    else:
        b = open(a[1], 'rb').read()
        open(a[2], 'wb').write(decompress(b) if a[0] == 'd' else compress(b))


if __name__ == '__main__':
    main()
