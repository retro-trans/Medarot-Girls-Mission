#!/usr/bin/env python3
"""strip_jp.py - copies of the translation for git: work/translation/en/GROUP.en.json, checked to hold no Japanese.

The working .tsv files are ignored by git, like everything in work/source.
"""
import collections, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import text

JP = re.compile('[\u3041-\u309f\u30a1-\u30fa\u4e00-\u9fff]')


def main():
    t, bad = text.translations()
    g = collections.defaultdict(dict)
    for k, v in t.items():
        if JP.search(v):
            bad.append('%s holds Japanese' % k)
        g[k.split('-')[0]][k] = v
    if bad:
        sys.exit('\n'.join(bad[:20]))
    for n, d in g.items():
        d = dict(sorted(d.items(), key=lambda x: int(x[0].split('-')[1])))
        json.dump(d, open(os.path.join(text.EN, n + '.en.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
    print(len(t), 'texts in', len(g), 'files')


if __name__ == '__main__':
    main()
