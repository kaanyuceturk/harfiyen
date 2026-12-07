"""Evaluate engine variants on the DEV sets (never the test sets while tuning).
Usage: python3 -I lab_eval.py <workdir> <out.json> [test]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ud, tatoeba_split, news_split, load_yuret
from engine import Engine, Context, LRContext, load_counts, evaluate

W, OUT = sys.argv[1], sys.argv[2]
TEST = len(sys.argv) > 3 and sys.argv[3] == 'test'
tt, td, _ = tatoeba_split(W)
nt, nd = news_split(W)
if TEST:
    sets = {'ud_test': list(ud(W, ['boun-test', 'imst-test'])), 'tatoeba_test': tt, 'news24_test': nt}
else:
    sets = {'ud_dev': list(ud(W, ['boun-dev', 'imst-dev'])), 'tatoeba_dev': td, 'news24_dev': nd}
forms = load_counts(W)
lrc = LRContext(W + '/model/context_lr.json')
yuret = load_yuret(W)
variants = {
    'lr min_known=2': Engine(forms, lrc, yuret, min_known=2).restore,
    'lr min_known=3': Engine(forms, lrc, yuret, min_known=3).restore,
    'lr min_known=5': Engine(forms, lrc, yuret, min_known=5).restore,
    'lr min_known=10': Engine(forms, lrc, yuret, min_known=10).restore,
}
res = {}
for vn, fn in variants.items():
    for sn, sents in sets.items():
        res[f'{vn} | {sn}'] = evaluate(fn, sents)
        print(vn, sn, {k: v for k, v in res[f'{vn} | {sn}'].items() if k != 'top_errors'}, flush=True)
json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
