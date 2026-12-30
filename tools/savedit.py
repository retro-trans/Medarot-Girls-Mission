#!/usr/bin/env python3
"""savedit.py - copy a test session's save with other story progress, to reach late scenes quickly.

  python tools/savedit.py FROM TO [match=N] [phase=N] [flags=all] [OFFSET=HEX ...]
Then: py -3.11 tools/session.py start NAME --save TO ...
FROM and TO are folders in work/emulator/runs. Offsets are described in docs/formats.md. Test saves only.
"""
import glob, os, shutil, struct, sys

RUNS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work/emulator/runs')


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    a, b = (os.path.join(RUNS, x, 'out/user') for x in sys.argv[1:3])
    if os.path.exists(b):
        shutil.rmtree(b)
    for d in ('sdmc', 'nand'):
        shutil.copytree(os.path.join(a, d), os.path.join(b, d))
    p = glob.glob(b + '/sdmc/**/all.dat', recursive=True)[0]
    s = bytearray(open(p, 'rb').read())
    for x in sys.argv[3:]:
        k, v = x.split('=')
        if k == 'flags':
            s[0x10:0x50] = b'\xff' * 0x40                # events seen: opens every girl and the gallery
        elif k in ('match', 'phase'):
            struct.pack_into('<I', s, {'match': 0x1220, 'phase': 0x1224}[k], int(v))
        else:
            v = bytes.fromhex(v); s[int(k, 16):int(k, 16) + len(v)] = v
    open(p, 'wb').write(s)


main()
