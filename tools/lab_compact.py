"""Size experiments (DEV sets).  Usage: python3 -I lab_compact.py <workdir>"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ud, tatoeba_split, news_split, load_yuret
from engine import Engine, LRContext, load_counts, candidates, evaluate

W = sys.argv[1]
_, td, _ = tatoeba_split(W); _, nd = news_split(W)
sets = {'ud_dev': list(ud(W, ['boun-dev', 'imst-dev'])), 'tatoeba_dev': td, 'news24_dev': nd}
forms = load_counts(W); lrc = LRContext(W + '/model/context_lr.json'); yuret = load_yuret(W)
cache = {}
def iso(key):
    r = cache.get(key)
    if r is None:
        r = cache[key] = yuret(key)
    return r
def show(name, eng):
    row = []
    for sn, sents in sets.items():
        r = evaluate(eng.restore, sents, with_damage=False)
        row.append(f"{sn} {r['word_acc']} / {r['sentence_acc']}")
    print(name, '|', ' | '.join(row), flush=True)

show('A in-context yuret, min_known=1', Engine(forms, lrc, yuret, min_known=1))
show('B word-alone yuret, min_known=1', Engine(forms, lrc, yuret, min_known=1, word_fn=iso))
show('B word-alone yuret, min_known=2', Engine(forms, lrc, yuret, min_known=2, word_fn=iso))
show('B word-alone yuret, min_known=3', Engine(forms, lrc, yuret, min_known=3, word_fn=iso))

# exceptions: single-candidate keys whose dictionary form differs from what the table gives for the word alone
t0 = time.time()
stats = {}
for mc in (1, 2, 3, 5):
    n = ex = chars = 0
    for k, g in forms.items():
        if not any(c in 'cgiosu' for c in k) or sum(g.values()) < mc:
            continue
        c = candidates(g)
        if len(c) > 1:
            continue
        n += 1
        if iso(k) != c[0][0]:
            ex += 1; chars += len(k) + 1
    stats[mc] = (n, ex, chars)
    print(f'min_count {mc}: single-form keys {n}, exceptions {ex} ({100*ex/n:.1f}%), ~{chars/1e6:.2f} MB of keys', flush=True)
print('sec', int(time.time() - t0))

# context model pruning
raw = lrc.m
tot = {k: sum(forms[k].values()) for k in raw}
for min_tot, thr in [(0, 0.15), (0, 0.5), (0, 1.0), (50, 0.5), (50, 1.0), (200, 0.5), (200, 1.0), (200, 1.5), (1000, 1.0)]:
    m = {}
    nw = 0
    for k, e in raw.items():
        if tot[k] < min_tot:
            continue
        w = {f: v for f, v in e['w'].items() if max(abs(x) for x in v) >= thr}
        nw += len(w)
        m[k] = {'forms': e['forms'], 'b': e['b'], 'w': w}
    size = len(json.dumps(m, ensure_ascii=False, separators=(',', ':')).encode())
    lr2 = LRContext.__new__(LRContext); lr2.m = m
    show(f'C keys>={min_tot} |w|>={thr}: {len(m)} keys, {nw} weights, {size/1e6:.2f} MB json', Engine(forms, lr2, yuret, min_known=1, word_fn=iso))
