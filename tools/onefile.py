#!/usr/bin/env python3
"""onefile.py - reading a decrypted NCCH with its RomFS, and the hash helpers; a library used by romfile.py."""
import hashlib, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = 0x1000


def up(n, a=B):
    return (n + a - 1) // a * a


def sha(b):
    return hashlib.sha256(b).digest()


class Image:
    """Reads from disk piece by piece: the image is larger than a 32-bit Python can hold twice."""

    def __init__(self, path):
        self.f = open(path, 'rb')
        self.length = os.path.getsize(path)
        h = self.at(0, 0x200)
        if h[0x100:0x104] != b'NCCH' or not h[0x18F] & 4:
            sys.exit('not a decrypted NCCH: ' + path)
        self.start, self.size, self.hashed = (x * 512 for x in struct.unpack('<3I', h[0x1B0:0x1BC]))
        self.head = self.at(0, self.start)                  # everything before the RomFS
        r = self.ivfc = self.at(self.start, 0x60)
        assert r[:4] == b'IVFC'
        self.master = struct.unpack('<I', r[8:12])[0]
        self.sizes = [struct.unpack('<Q', r[o + 8:o + 16])[0] for o in (0x0C, 0x24, 0x3C)]
        self.l3 = self.start + up(0x60 + self.master)
        t = struct.unpack('<10I', self.at(self.l3, 40))
        self.dirs, self.meta, self.data = t[3:5], t[7:9], t[9]
        self.table = self.at(self.l3, self.data)            # level 3 up to the file data
        self.files = {}                                     # path: (metadata position in level 3, offset, size)
        self.walk(0, '')

    def at(self, off, n):
        self.f.seek(off)
        return self.f.read(n)

    def walk(self, d, path):
        T = self.table
        while d != 0xFFFFFFFF:
            o = self.dirs[0] + d
            _, sib, child, f, _, n = struct.unpack('<6I', T[o:o + 24])
            here = path + T[o + 24:o + 24 + n].decode('utf-16le') + '/' if n else ''
            while f != 0xFFFFFFFF:
                q = self.meta[0] + f
                _, nxt, off, size, _, n = struct.unpack('<IIQQII', T[q:q + 32])
                self.files[here + T[q + 32:q + 32 + n].decode('utf-16le')] = (q, off, size)
                f = nxt
            if child != 0xFFFFFFFF:
                self.walk(child, here)
            d = sib

    def read(self, name):
        _, off, size = self.files[name]
        return self.at(self.l3 + self.data + off, size)


def pad(b):
    return bytes(b) + bytes(up(len(b)) - len(b))


def level(data):
    data = pad(data)
    return b''.join(sha(data[i:i + B]) for i in range(0, len(data), B))


def level_of_file(f, off, size):
    """hashes of the blocks of a stretch of an open file"""
    f.seek(off)
    return b''.join(sha(f.read(B)) for _ in range(up(size) // B))
