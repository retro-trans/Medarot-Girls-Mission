#!/usr/bin/env python3
"""sweep.py - punctuation habits of the whole script, by rule. Writes FILE (id<TAB>new line) for
`review.py apply proof FILE` and prints a sample.   python tools/sweep.py FILE"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import textcheck


def quotes(s):
    out, inside = [], False
    i = 0
    while i < len(s):
        c = s[i]
        if c == '"':
            if inside and i + 1 < len(s) and s[i + 1] in ',.' and s[i + 1:i + 3] != '..' and s[i - 1] not in '.,?!~':
                out += [s[i + 1], '"']                    # American style: comma and period go inside
                i += 2; inside = False
                continue
            inside = not inside
        out.append(c)
        i += 1
    return ''.join(out) if s.count('"') % 2 == 0 else s


def fix(s):
    s = re.sub(r"(?<=[\w~!?'\"])\.{6}(?!\.)", '...', s)
    s = re.sub(r"(?<![.\w])\.{6}(?=\w)", '...', s)
    s = re.sub(r'\bGeez\b', 'Jeez', re.sub(r'\bgeez\b', 'jeez', s))
    return quotes(s)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    u, t, _ = textcheck.load()
    new = {k: fix(v) for k, v in t.items() if k.split('-')[0] not in ('names', 'desc', 'mission')}
    new = {k: v for k, v in new.items() if v != t[k]}
    open(sys.argv[1], 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%s\n' % x for x in new.items()))
    print(len(new))
    for k in list(new)[::max(1, len(new) // 25)]:
        print(k, '|', t[k][:150], '\n      ->', new[k][:150])
