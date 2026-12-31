#!/usr/bin/env python3
"""package.py - finished images and patches of one version, from work/output/mod-VER

  python tools/package.py 0.1.2

For Kabuto and Kuwagata side by side: build the full image, check every file and hash in it, write the xdelta patch,
apply the patch to the original and compare the result with the image. Sums go to work/output/sha1-VERSION.txt.
xdelta3 is taken from the PATH or from the environment variable XDELTA3_EXE
(not XDELTA: xdelta3 reads that one itself, as arguments).
"""
import concurrent.futures as cf, hashlib, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import romfile

OUT = os.path.join(romfile.ROOT, 'work/output')
XDELTA = os.environ.get('XDELTA3_EXE', 'xdelta3')


def run(*c):
    subprocess.run(c, check=True, stdout=subprocess.DEVNULL)


def sha1(p):
    h = hashlib.sha1()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def one(ver, version):
    old = os.path.join(romfile.ROOT, romfile.NAMES[ver])
    new = os.path.join(OUT, romfile.NAMES[ver].replace('(Japan)', '(English v%s)' % version))
    patch, tmp = os.path.join(OUT, 'Medarot-Girls-Mission-%s-English-v%s.xdelta' % (ver.capitalize(), version)), new + '.tmp'
    tool = os.path.join(romfile.ROOT, 'tools/romfile.py')
    if not os.path.exists(new):                          # an old image fails the check below: delete it by hand
        run(sys.executable, tool, 'build', ver, new)
    r = subprocess.run([sys.executable, tool, 'check', ver, new], check=True, capture_output=True, text=True).stdout.strip()
    if ' 0 problems' not in r:
        raise SystemExit(r)
    run(XDELTA, '-e', '-9', '-S', 'djw', '-f', '-B', '67108864', '-s', old, new, patch)
    try:
        run(XDELTA, '-d', '-f', '-s', old, patch, tmp)
        image = sha1(new)
        if sha1(tmp) != image:
            raise SystemExit(ver + ': the patch gives a different image')
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    print(r, '| patch', os.path.getsize(patch), 'bytes, gives the identical image')
    return [(sha1(old), os.path.basename(old)), (sha1(patch), os.path.basename(patch)), (image, os.path.basename(new))]


def main():
    version = sys.argv[1]
    with cf.ThreadPoolExecutor(2) as ex:
        rows = [x for r in ex.map(lambda v: one(v, version), romfile.NAMES) for x in r]
    with open(os.path.join(OUT, 'sha1-%s.txt' % version), 'w', encoding='utf-8', newline='\n') as f:
        f.writelines('%s  %s\n' % x for x in rows)


if __name__ == '__main__':
    main()
