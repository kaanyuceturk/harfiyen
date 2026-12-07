"""Unknown words (not in the dictionary): compare ways of restoring them.
Usage: python3 -I lab_unknown.py <workdir> <data.json>
Material: (1) word types seen exactly once in training - the dictionary only holds words seen twice or more, so these
behave like the unknown words of real text; (2) the unknown tokens of the DEV sets."""
import collections, json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'python'))
from common import ud, tatoeba_split, news_split, WORD
from engine import load_counts
from harfiyen.core import Harfiyen, key_of, tr_lower, _PAT_LEFT, _TOGGLE, UPPER

W = sys.argv[1]
h = Harfiyen(json.load(open(sys.argv[2], encoding='utf-8')))
AMB = set('cgiosu')


def known(k):
    return k in h.ctx or k in h.exceptions or k in h.known


def form_of(k):
    if k in h.ctx:
        e = h.ctx[k]
        return e[0][max(range(len(e[0])), key=lambda j: e[1][j])]
    return h.exceptions.get(k) or h._pattern(k)


def pattern_from(key, head):
    """Pattern table on the rest of the word, the first letters (head) being already decided."""
    tblall = h.patterns.table
    out = list(head) + list(key[len(head):])
    n = len(key)
    for i in range(len(head), n):
        tbl = tblall.get(key[i])
        if tbl is None:
            continue
        left = ''.join(_PAT_LEFT.get(c, c) for c in out[max(0, i - 10):i]).rjust(10)
        rest = key[i + 1:i + 11]
        s = left + 'X' + rest + (' ' if len(rest) < 10 else '')
        rank = 2 * len(tbl)
        for start in range(11):
            for end in range(11, len(s) + 1):
                r = tbl.get(s[start:end])
                if r and abs(r) < abs(rank):
                    rank = r
        if rank > 0:
            out[i] = _TOGGLE[key[i]]
    return ''.join(out)


def s_pattern(k):
    return h._pattern(k)


def make_prefix(minlen, minrest=0, split=False, half=False):
    def f(k):
        n = len(k)
        for p in range(n - max(1, minrest), minlen - 1, -1):
            if half and p * 2 < n:
                break
            if known(k[:p]):
                rest = k[p:]
                if split and len(rest) >= 3 and known(rest):
                    return form_of(k[:p]) + form_of(rest)
                return pattern_from(k, form_of(k[:p]))
        return h._pattern(k)
    return f


def s_split(k):
    n = len(k)
    for p in range(n - 3, 2, -1):
        if known(k[:p]) and known(k[p:]):
            return form_of(k[:p]) + form_of(k[p:])
    return h._pattern(k)


STRATS = {'asis': lambda k: k, 'pattern': s_pattern, 'split': s_split,
          'prefix3': make_prefix(3), 'prefix4': make_prefix(4), 'prefix5': make_prefix(5), 'prefix6': make_prefix(6),
          'prefix4+split': make_prefix(4, split=True), 'prefix5+split': make_prefix(5, split=True),
          'prefix4half': make_prefix(4, half=True), 'prefix5half': make_prefix(5, half=True)}

forms = load_counts(W)
single = [(k, next(iter(g))) for k, g in forms.items() if sum(g.values()) == 1 and AMB & set(k) and not known(k) and len(k) > 1]
random.Random(7).shuffle(single)
single = single[:20000]
sets = {'singletons': [(k, f, 'x') for k, f in single]}
_, td, _ = tatoeba_split(W); _, nd = news_split(W)
for sn, sents in {'ud_dev': list(ud(W, ['boun-dev', 'imst-dev'])), 'tatoeba_dev': td, 'news24_dev': nd}.items():
    rows = []
    for g in sents:
        first = True
        for m in WORD.finditer(g):
            w = m.group(); k = key_of(w)
            if len(w) > 1 and AMB & set(k) and not known(k) and not set(k) & set('qwx'):
                allcaps = all(c in UPPER for c in w)
                if not allcaps:
                    rows.append((k, tr_lower(w), 'name' if (w[0] in UPPER and not first) else 'first' if w[0] in UPPER else 'lower'))
            first = False
    sets[sn] = rows
for sn, rows in sets.items():
    print('==', sn, len(rows), collections.Counter(r[2] for r in rows).most_common())
    for name, fn in STRATS.items():
        ok = collections.Counter(); tot = collections.Counter()
        for k, f, kind in rows:
            tot[kind] += 1; ok[kind] += fn(k) == f
        print(f'  {name:14s} {100*sum(ok.values())/max(1,len(rows)):.2f}   ' + '  '.join(f'{kd} {100*ok[kd]/tot[kd]:.2f}' for kd in sorted(tot)))
