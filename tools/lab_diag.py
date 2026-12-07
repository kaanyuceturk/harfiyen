"""Where do the errors of one engine setting come from? (DEV sets)  Usage: python3 -I lab_diag.py <workdir>"""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ud, tatoeba_split, news_split, load_yuret, asciify, tr_lower, key_of
from engine import Engine, Context, load_counts

W = sys.argv[1]
_, td, _ = tatoeba_split(W); _, nd = news_split(W)
sets = {'ud_dev': list(ud(W, ['boun-dev', 'imst-dev'])), 'tatoeba_dev': td, 'news24_dev': nd}
forms = load_counts(W)
eng = Engine(forms, Context(W + '/model/context_raw.json'), load_yuret(W), 'dl')
for sn, sents in sets.items():
    tot = collections.Counter(); bad = collections.Counter(); ex = collections.defaultdict(collections.Counter)
    for g in sents:
        info = []
        o = eng.restore(asciify(g), info)
        for s, e, kind, margin in info:
            tot[kind] += 1
            if o[s:e] != g[s:e]:
                bad[kind] += 1
                gw = tr_lower(g[s:e]); c = forms.get(key_of(gw), {})
                ex[kind][f'{gw}({c.get(gw, 0)})->{tr_lower(o[s:e])}({c.get(tr_lower(o[s:e]), 0)})'] += 1
    print('==', sn, 'errors', sum(bad.values()), 'of', sum(tot.values()))
    for k in tot:
        print(f'  {k}: {bad[k]} errors / {tot[k]} tokens ({100*bad[k]/max(1,tot[k]):.2f}%)')
        if bad[k]:
            print('     ', ', '.join(f'{x} x{n}' for x, n in ex[k].most_common(45)))
