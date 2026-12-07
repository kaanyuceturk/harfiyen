"""Measure the SHIPPED Python runtime (python/harfiyen + its data file).
Usage: python3 -I lab_shipped.py <workdir> dev|test [check-patterns|-] [experiment_data.json|-] [brief|-] [para]
para: glue every three sentences into one text first (real text has more than one sentence)."""
import collections, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'python'))
from common import ud, tatoeba_split, news_split, asciify, WORD
from harfiyen.core import Harfiyen

W, which = sys.argv[1], sys.argv[2]
BRIEF = len(sys.argv) > 5 and sys.argv[5] != '-'
PARA = len(sys.argv) > 6
if len(sys.argv) > 4 and sys.argv[4] != '-':
    with open(sys.argv[4], encoding='utf-8') as f:
        h = Harfiyen(json.load(f))
else:
    h = Harfiyen()
if len(sys.argv) > 3 and sys.argv[3] != '-':
    from common import load_yuret
    from engine import load_counts
    yuret = load_yuret(W)
    keys = [k for k in load_counts(W) if any(c in 'cgiosu' for c in k)][::4]
    bad = [(k, h.patterns.word(k), yuret(k + ' ')[:-1]) for k in keys if h.patterns.word(k) != yuret(k + ' ')[:-1]]
    print('pattern port vs original on', len(keys), 'words: mismatches', len(bad), bad[:5], flush=True)
tt, td, _ = tatoeba_split(W); nt, nd = news_split(W)
if which == 'test':
    sets = {'ud_test': list(ud(W, ['boun-test', 'imst-test'])), 'tatoeba_test': tt, 'news24_test': nt}
else:
    sets = {'ud_dev': list(ud(W, ['boun-dev', 'imst-dev'])), 'tatoeba_dev': td, 'news24_dev': nd}
for sn, sents in sets.items():
    if PARA:
        sents = [' '.join(sents[i:i + 3]) for i in range(0, len(sents), 3)]
    st = collections.Counter(); errs = collections.Counter()
    t0 = time.perf_counter()
    for g in sents:
        a = asciify(g)
        o, words = h.analyze(a)
        unsure = {(x['start'], x['end']) for x in words if x['unsure']}
        spans = [m.span() for m in WORD.finditer(g)]
        st['sent'] += 1; st['words'] += len(spans); ok_all = True
        assert len(o) == len(g)
        for s, e in spans:
            fl = (s, e) in unsure
            st['flag'] += fl
            if o[s:e] == g[s:e]:
                st['ok'] += 1
            else:
                ok_all = False; st['err_flagged' if fl else 'err_unflagged'] += 1
                errs[f'{g[s:e]}->{o[s:e]}' + ('?' if fl else '')] += 1
        st['sent_ok'] += ok_all
    dt = time.perf_counter() - t0
    dmg = dw = 0
    for g in sents:
        o = h.restore(g)
        for m in WORD.finditer(g):
            dw += 1; dmg += o[m.start():m.end()] != m.group()
    n = st['words']
    print(f"{sn}: word {100*st['ok']/n:.3f}  sentence {100*st['sent_ok']/st['sent']:.2f}  damage {100*dmg/dw:.4f}  "
          f"marked {100*st['flag']/n:.2f}%  error among unmarked {100*st['err_unflagged']/(n-st['flag']):.3f}%  "
          f"errors {st['err_flagged']+st['err_unflagged']} (marked {st['err_flagged']})  {int(n/dt)} words/s", flush=True)
    if not BRIEF:
        print('   top:', ', '.join(f'{k} x{v}' for k, v in errs.most_common(40)), flush=True)
