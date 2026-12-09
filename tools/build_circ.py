"""Count the words written with a circumflex (hâlâ, kâğıt, askerî) and their plain twins in the RAW training corpora
(the other build steps fold the circumflex away).
Usage: python3 -I build_circ.py <workdir>   ->  <workdir>/model/circ.tsv  (form with circumflex \t its count \t count of the plain twin)"""
import collections, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TRAIN_CORPORA, WORD, held_out_keys, key_of, looks_turkish, norm

CIRC_LETTERS = set('âîûÂÎÛ')
WORDC = __import__('re').compile('[A-Za-zçğıöşüÇĞİÖŞÜâîûÂÎÛ]+')


def lower(w):
    return w.replace('İ', 'i').replace('I', 'ı').lower()


def raw_sentences(workdir, held):
    seen = set()
    for name in TRAIN_CORPORA:
        p = f'{workdir}/data_leipzig/{name}/{name}/{name}-sentences.txt'
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8') as f:
            for line in f:
                parts = line.rstrip('\n').split('\t', 1)
                if len(parts) != 2:
                    continue
                s = parts[1]
                n = norm(s)
                if not looks_turkish(n):
                    continue
                k = key_of(n)
                h = hash(k)
                if h in seen or k in held:
                    continue
                seen.add(h)
                yield s


W = sys.argv[1]
t0 = time.time()
held = held_out_keys(W)
circ = collections.Counter()
for s in raw_sentences(W, held):
    if any(c in CIRC_LETTERS for c in s):
        for w in WORDC.findall(s):
            if any(c in CIRC_LETTERS for c in w):
                circ[lower(w)] += 1
twins = {lower(norm(f)) for f in circ}
plain = collections.Counter()
for s in raw_sentences(W, held):
    for w in WORDC.findall(s):
        lw = lower(w)
        if lw in twins:
            plain[lw] += 1
with open(W + '/model/circ.tsv', 'w', encoding='utf-8') as f:
    for form, c in sorted(circ.items(), key=lambda x: -x[1]):
        f.write(f'{form}\t{c}\t{plain[lower(norm(form))]}\n')
print(f'circumflex forms {len(circ)}  tokens {sum(circ.values())}  sec {time.time()-t0:.0f}')
