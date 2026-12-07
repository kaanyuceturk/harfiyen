"""Damage with the typed-sentence rule, and the confidence trade-off (DEV sets).  Usage: python3 -I lab_conf.py <workdir>"""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ud, tatoeba_split, news_split, load_yuret, asciify
from engine import Engine, LRContext, load_counts, evaluate

W = sys.argv[1]
_, td, _ = tatoeba_split(W); _, nd = news_split(W)
sets = {'ud_dev': list(ud(W, ['boun-dev', 'imst-dev'])), 'tatoeba_dev': td, 'news24_dev': nd}
forms = load_counts(W); lrc = LRContext(W + '/model/context_lr.json'); yuret = load_yuret(W)
for mk in (1, 2):
    eng = Engine(forms, lrc, yuret, min_known=mk)
    for sn, sents in sets.items():
        r = evaluate(eng.restore, sents)
        print(f'min_known={mk} protect=on', sn, {k: v for k, v in r.items() if k != 'top_errors'}, flush=True)
eng = Engine(forms, lrc, yuret, min_known=1)
allrows = []
for sn, sents in sets.items():
    rows = []
    for g in sents:
        info = []
        o = eng.restore(asciify(g), info)
        for s, e, kind, margin in info:
            rows.append((kind, margin, o[s:e] == g[s:e]))
    allrows += rows
    n = len(rows)
    byk = collections.Counter(k for k, _, _ in rows); bad = collections.Counter(k for k, _, ok in rows if not ok)
    print('==', sn, 'tokens', n, {k: f'{bad[k]}/{byk[k]}' for k in byk})
    for tc in (0.5, 1.0, 1.5, 2.0, 3.0):
        for tk in (0.0, 1.0, 2.0, 3.0):
            for unk in ('all', 'none'):
                fl = lambda k, m: (k == 'unknown' and unk == 'all') or (k in ('context', 'prior') and m < tc) or (k == 'known' and m < tk)
                flagged = sum(1 for k, m, ok in rows if fl(k, m))
                err_un = sum(1 for k, m, ok in rows if not ok and not fl(k, m))
                err_fl = sum(1 for k, m, ok in rows if not ok and fl(k, m))
                if tk in (0.0, 2.0) or tc == 1.5:
                    print(f'  ctx<{tc} known<{tk} unknown={unk}: flagged {100*flagged/n:.2f}%  unflagged-error {100*err_un/(n-flagged):.3f}%  (errors caught {err_fl}, missed {err_un})')
