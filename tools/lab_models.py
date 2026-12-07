"""Compare trained context models (DEV sets).  Usage: python3 -I lab_models.py <workdir> model1.json model2.json ..."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ud, tatoeba_split, news_split, load_yuret
from engine import Engine, LRContext, load_counts, evaluate

W = sys.argv[1]
_, td, _ = tatoeba_split(W); _, nd = news_split(W)
sets = {'ud_dev': list(ud(W, ['boun-dev', 'imst-dev'])), 'tatoeba_dev': td, 'news24_dev': nd}
forms = load_counts(W); yuret = load_yuret(W)
cache = {}
def iso(key):
    r = cache.get(key)
    if r is None:
        r = cache[key] = yuret(key)
    return r
for name in sys.argv[2:]:
    lrc = LRContext(W + '/model/' + name)
    nw = sum(len(e['w']) for e in lrc.m.values())
    eng = Engine(forms, lrc, yuret, min_known=1, word_fn=iso)
    row = []
    for sn, sents in sets.items():
        r = evaluate(eng.restore, sents, with_damage=False)
        row.append(f"{sn} {r['word_acc']} / {r['sentence_acc']}")
    print(f'{name}: {len(lrc.m)} keys {nw} weights {os.path.getsize(W + "/model/" + name)/1e6:.2f} MB |', ' | '.join(row), flush=True)
