"""Errors of the shipped runtime by where the decision came from (DEV).  Usage: python3 -I lab_kinds.py <workdir> [data.json]"""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'python'))
from common import ud, tatoeba_split, news_split, asciify, WORD
from harfiyen.core import Harfiyen, key_of, tr_lower
W = sys.argv[1]
h = Harfiyen(json.load(open(sys.argv[2], encoding='utf-8'))) if len(sys.argv) > 2 else Harfiyen()
_, td, _ = tatoeba_split(W); _, nd = news_split(W)
def kind(w):
    k = key_of(w)
    if len(w) == 1: return 'letter'
    if k in h.ctx: return 'context'
    if k in h.exceptions: return 'dict'
    return 'known+pattern' if k in h.known else 'unknown'
for sn, sents in {'ud_dev': list(ud(W, ['boun-dev', 'imst-dev'])), 'tatoeba_dev': td, 'news24_dev': nd}.items():
    tot = collections.Counter(); bad = collections.Counter(); ex = collections.defaultdict(collections.Counter)
    for g in sents:
        o, ws = h.analyze(asciify(g))
        uns = {x['start'] for x in ws if x['unsure']}
        for m in WORD.finditer(g):
            gw = m.group(); kd = kind(gw) + ('?' if m.start() in uns else ''); tot[kd] += 1
            if o[m.start():m.end()] != gw:
                bad[kd] += 1; ex[kd][gw + '->' + o[m.start():m.end()]] += 1
    print('==', sn, 'errors', sum(bad.values()))
    for k in sorted(tot, key=lambda k: -bad[k]):
        print(f'  {k}: {bad[k]} / {tot[k]} ({100*bad[k]/tot[k]:.2f}%)  ', ', '.join(f'{x} x{n}' for x, n in ex[k].most_common(45)))
