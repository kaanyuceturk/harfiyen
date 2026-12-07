"""Pass 2: for every key with more than one real form, count context features per form.
Usage: python3 -I train_context.py <workdir>  ->  <workdir>/model/context_raw.json"""
import collections, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import key_of, tr_lower, train_sentences
from engine import load_counts, candidates, tokenize, features

W = sys.argv[1]
t0 = time.time()
forms = load_counts(W)
amb = {}
for k, g in forms.items():
    if any(c in 'cgiosu' for c in k):
        c = candidates(g)
        if len(c) > 1:
            amb[k] = [fm for fm, _ in c[:4]]
print('ambiguous keys', len(amb))
prior = {k: [0] * len(v) for k, v in amb.items()}
table = {k: collections.defaultdict(lambda n=len(v): [0] * n) for k, v in amb.items()}
for s in train_sentences(W):
    toks = tokenize(s)
    keys = [key_of(w) for _, _, w in toks]
    for i, k in enumerate(keys):
        fl = amb.get(k)
        if fl is None:
            continue
        form = tr_lower(toks[i][2])
        if form not in fl:
            continue
        j = fl.index(form)
        prior[k][j] += 1
        prev = tr_lower(toks[i - 1][2]) if i > 0 else None
        for ft in features(s, toks, keys, i, prev):
            table[k][ft][j] += 1
out = {}
nf = 0
for k, fl in amb.items():
    # keep a feature only if it was seen at least 3 times
    f = {ft: c for ft, c in table[k].items() if sum(c) >= 3}
    nf += len(f)
    out[k] = {'forms': fl, 'n': prior[k], 'f': f}
with open(W + '/model/context_raw.json', 'w', encoding='utf-8') as fo:
    json.dump(out, fo, ensure_ascii=False, separators=(',', ':'))
print('features kept', nf, 'sec', int(time.time() - t0), 'bytes', os.path.getsize(W + '/model/context_raw.json'))
