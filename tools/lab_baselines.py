"""Other tools on the same sets, for the comparison table.  Usage: python3 -I lab_baselines.py <workdir> dev|test"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import ud, tatoeba_split, news_split, load_yuret
from engine import evaluate
W, which = sys.argv[1], sys.argv[2]
sys.path.insert(0, W + '/pkg_turkcekit/turkce_kit-0.2.1/src')
import turkce_kit
tt, td, _ = tatoeba_split(W); nt, nd = news_split(W)
sets = ({'ud_test': list(ud(W, ['boun-test', 'imst-test'])), 'tatoeba_test': tt, 'news24_test': nt} if which == 'test'
        else {'ud_dev': list(ud(W, ['boun-dev', 'imst-dev'])), 'tatoeba_dev': td, 'news24_dev': nd})
for name, fn in (('yuret_2010_table', load_yuret(W)), ('turkce_kit_0.2.1', turkce_kit.deasciify)):
    for sn, sents in sets.items():
        r = evaluate(fn, sents)
        print(f"{name} {sn}: word {r['word_acc']}  sentence {r['sentence_acc']}  damage {r['damage']}  {r['wps']} words/s", flush=True)
