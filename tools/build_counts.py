"""Pass 1: count every surface form in the training corpora, grouped by its typed-on-English-keyboard key.
Usage: python3 -I build_counts.py <workdir>   ->  <workdir>/model/counts.tsv  (key \t form:count form:count ...)"""
import collections, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import WORD, key_of, tr_lower, train_sentences

W = sys.argv[1]
t0 = time.time()
counts = collections.Counter()
n = 0
for s in train_sentences(W):
    n += 1
    for w in WORD.findall(s):
        counts[tr_lower(w)] += 1
groups = collections.defaultdict(dict)
for form, c in counts.items():
    groups[key_of(form)][form] = c
os.makedirs(W + '/model', exist_ok=True)
with open(W + '/model/counts.tsv', 'w', encoding='utf-8') as f:
    for k in sorted(groups):
        f.write(k + '\t' + ' '.join(f'{fm}:{c}' for fm, c in sorted(groups[k].items(), key=lambda x: -x[1])) + '\n')
tot = sum(counts.values())
print(f'sentences {n}  tokens {tot}  forms {len(counts)}  keys {len(groups)}  sec {time.time()-t0:.0f}')
for thr in (1, 2, 3, 5, 10, 20):
    ks = [k for k, g in groups.items() if sum(g.values()) >= thr]
    amb = [k for k in ks if any(c in 'cgiosu' for c in k)]
    multi = [k for k in amb if len([1 for c in groups[k].values() if c >= max(2, 0.02 * sum(groups[k].values()))]) > 1]
    print(f'min_count {thr}: keys {len(ks)}  with ambiguous letters {len(amb)}  with a real 2nd form(>=2%) {len(multi)}')
