"""What does the shipped runtime change in text that is already correct? (DEV sets)  Usage: python3 -I lab_damage.py <workdir>"""
import collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'python'))
from common import ud, tatoeba_split, news_split
from harfiyen.core import Harfiyen
W = sys.argv[1]
h = Harfiyen()
_, td, _ = tatoeba_split(W); _, nd = news_split(W)
for sn, sents in {'ud_dev': list(ud(W, ['boun-dev', 'imst-dev'])), 'tatoeba_dev': td, 'news24_dev': nd}.items():
    c = collections.Counter()
    for g in sents:
        o, words = h.analyze(g)
        for x in words:
            if x['restored'] != x['original']:
                c[x['original'] + '->' + x['restored']] += 1
    print(sn, sum(c.values()), '|', ', '.join(f'{k} x{v}' for k, v in c.most_common(70)))
