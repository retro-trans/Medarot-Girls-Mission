#!/usr/bin/env python3
"""scanjp.py - count Japanese text runs per file, in Shift-JIS, UTF-8 and UTF-16LE.

  python tools/scanjp.py DIR [EXT ...]

Run it on the original and on a built RomFS and compare the counts (coverage check).
"""
import os, re, sys
SJ = re.compile(rb'(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81[\x41\x42\x45\x49\x5b\x63]|[\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){4,}')
U8 = re.compile(rb'(?:\xe3[\x80-\x83][\x80-\xbf]|[\xe4-\xe9][\x80-\xbf]{2}|\xef[\xbc\xbd][\x80-\xbf]){3,}')
U16 = re.compile(rb'(?:[\x01-\xff]\x30|[\x00-\xff][\x4e-\x9f]){4,}')
KANA8 = re.compile(rb'\xe3[\x81-\x83]')


def scan(b):
    s = [m for m in SJ.findall(b) if re.search(rb'[\x82\x83]', m)]
    u = [m for m in U8.findall(b) if KANA8.search(m)]
    w = [m for m in U16.findall(b) if m[1::2].count(b'\x30') * 4 > len(m)]
    return [(len(x), sum(map(len, x))) for x in (s, u, w)]


def main():
    root, ext = sys.argv[1], tuple(sys.argv[2:])
    for r, _, fs in os.walk(root):
        for n in sorted(fs):
            if ext and not n.endswith(ext):
                continue
            c = scan(open(os.path.join(r, n), 'rb').read())
            if any(x[0] for x in c):
                print('%-50s sjis %5d/%7d  utf8 %5d/%7d  utf16 %5d/%7d' % (os.path.relpath(os.path.join(r, n), root), *c[0], *c[1], *c[2]))


if __name__ == '__main__':
    main()
