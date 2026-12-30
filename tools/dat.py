#!/usr/bin/env python3
"""dat.py - the game's script and table files (Script_*.dat, Scr_*.dat, IdxRes_*.dat).

  python tools/dat.py baseline DIR     rebuild every file of a decompressed folder unchanged and compare
  python tools/dat.py dump FILE        print the records and strings

Layout, after LZ11: u32 section offsets (the first one gives the table size), then the sections:
  section 0      u16 number of text columns C, then C x u16: byte offset in a record of that column's text position
  N sections     rows; a row holds one or more fixed-size records
  C x N sections text cells, column after column; a cell holds one NUL-terminated UTF-16LE string per record
  last section   empty (its offset is the file size); files without text columns end after the rows
A text position is a u32: characters from the start of that column's text to the record's string.
"""
import glob, os, struct, sys


class Dat:
    def __init__(self, b):
        n = struct.unpack_from('<I', b)[0]
        if n % 4 or not 8 <= n <= len(b):
            raise ValueError('no section table')
        n //= 4
        o = struct.unpack_from('<%dI' % n, b)
        if list(o) != sorted(o) or o[-1] != len(b):
            raise ValueError('bad section table')
        s = [b[x:y] for x, y in zip(o, o[1:])]
        h = struct.unpack('<%dH' % (len(s[0]) // 2), s[0])
        self.head, self.cols = s[0], h[1:1 + h[0]] if h[0] else ()
        c = len(self.cols)
        if len(h) < 1 + c or (len(s) - 1) % (1 + c):
            raise ValueError('sections do not divide: %d, %d columns' % (len(s), c))
        rows = (len(s) - 1) // (1 + c)
        self.rows = [bytearray(x) for x in s[1:1 + rows]]
        self.text = []                                  # [column][row] -> list of strings
        for k in range(c):
            cells = []
            for x in s[1 + rows * (1 + k):1 + rows * (2 + k)]:
                t = x.decode('utf-16le', 'surrogatepass')
                if t and not t.endswith('\0'):
                    raise ValueError('unterminated text cell')
                cells.append(t.split('\0')[:-1])
            self.text.append(cells)
        self.stride = []
        for r in range(rows):
            m = {len(col[r]) for col in self.text}
            if self.text:
                if len(m) != 1:
                    raise ValueError('row %d: columns differ in string count %s' % (r, m))
                m = m.pop()
                if m and len(self.rows[r]) % m:
                    raise ValueError('row %d: %d bytes, %d strings' % (r, len(self.rows[r]), m))
                self.stride.append(len(self.rows[r]) // m if m else 0)

    def positions(self):
        """[(row, record, column, stored position, computed position)]"""
        for k, off in enumerate(self.cols):
            p = 0
            for r, cell in enumerate(self.text[k]):
                for i, s in enumerate(cell):
                    yield r, i, k, struct.unpack_from('<I', self.rows[r], i * self.stride[r] + off)[0], p
                    p += len(s.encode('utf-16le', 'surrogatepass')) // 2 + 1

    def build(self):
        for r, i, k, old, new in list(self.positions()):
            struct.pack_into('<I', self.rows[r], i * self.stride[r] + self.cols[k], new)
        s = [self.head] + [bytes(x) for x in self.rows]
        for col in self.text:
            s += [''.join(x + '\0' for x in c).encode('utf-16le', 'surrogatepass') for c in col]
        o = [4 * (len(s) + 1)]
        for x in s:
            o.append(o[-1] + len(x))
        return struct.pack('<%dI' % len(o), *o) + b''.join(s)


def files(d):
    return [p for p in sorted(glob.glob(os.path.join(d, '*.dat'))) if 'PackData_' not in p]


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    if a[:1] == ['baseline'] and len(a) == 2:
        good = texts = 0
        for p in files(a[1]):
            b, n = open(p, 'rb').read(), os.path.basename(p)
            try:
                d = Dat(b)
            except (ValueError, struct.error) as e:
                print('%-44s cannot parse: %s' % (n, e))
                continue
            bad = [x for x in d.positions() if x[3] != x[4]]
            if bad:
                print('%-44s %d of %d text positions differ, first %s' % (n, len(bad), len(list(d.positions())), bad[0]))
            if d.build() == b:
                good += 1
                texts += sum(bool(s) for c in d.text for cell in c for s in cell)
            else:
                print('%-44s REBUILD DIFFERS' % n)
        print(good, 'identical,', texts, 'strings')
    elif a[:1] == ['dump'] and len(a) == 2:
        d = Dat(open(a[1], 'rb').read())
        print('columns', d.cols, 'rows', len(d.rows))
        for r, row in enumerate(d.rows):
            st = d.stride[r] if d.stride else len(row)
            for i in range(len(row) // st if st else 0):
                print('%d.%d' % (r, i), row[i * st:i * st + st].hex(' ', 2), *[repr(c[r][i]) for c in d.text])
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
