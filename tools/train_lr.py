"""Train the context choosers: one small logistic regression per key that has more than one real spelling.

  python3 -I train_lr.py <workdir> extract [cap=100000] [balanced=0] [everyday=3]
        -> <workdir>/model/instances.pkl   (training examples grouped by key; uses the SHIPPED feature code)
        cap: examples kept per key. balanced: the cap is shared equally between the spellings of a key, so the
        rare spelling ("öldü" next to "oldu") keeps all its examples; training then corrects the bias for it.
        everyday: how many times an example from the conversational corpus (Tatoeba) counts; the other corpora
        are news and encyclopedia text.
  python3 -I train_lr.py <workdir> train <out.json> [fmin=15] [l1=0.3] [drop=-] [epochs=5]
        -> <workdir>/model/<out.json>
fmin: a feature must be seen this many times. l1: shrink applied to every weight after each epoch (sparse model),
then two more epochs on the surviving features. drop: comma list of feature types to leave out (e.g. b,L,R)."""
import collections, json, math, multiprocessing, os, pickle, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'python'))
from common import train_sentences
from engine import load_counts, candidates
from harfiyen.core import WORD, features, key_of, sentences, tr_lower

W, MODE = sys.argv[1], sys.argv[2]
NW = 8
MP = multiprocessing.get_context('fork')


def ambiguous_keys(forms):
    amb = {}
    for k, g in forms.items():
        if any(c in 'cgiosu' for c in k):
            c = candidates(g)
            if len(c) > 1:
                amb[k] = ([fm for fm, _ in c[:4]], [n for _, n in c[:4]])
    return amb


def keep_rates(counts, cap, balanced):
    """Share of the examples of each spelling to keep."""
    n = len(counts)
    if not balanced:
        return [min(1.0, cap / sum(counts))] * n
    rates = [1.0] * n
    left = cap
    for pos, j in enumerate(sorted(range(n), key=lambda j: counts[j])):
        quota = left / (n - pos)
        if counts[j] > quota:
            rates[j] = quota / counts[j]
            left -= quota
        else:
            left -= counts[j]
    return rates


def extract_worker(j):
    rng = random.Random(100 + j)
    out = collections.defaultdict(list)
    for idx, (src, s) in enumerate(train_sentences(W, with_source=True)):
        if idx % NW != j:
            continue
        everyday = src == 'tatoeba'     # conversational sentences are scarce: never thinned out
        toks = [(m.start(), m.end(), m.group()) for m in WORD.finditer(s)]
        keys = [key_of(w) for _, _, w in toks]
        lo_of = [0] * len(toks)
        hi_of = [0] * len(toks)
        for a, b in sentences(s, toks):
            for j2 in range(a, b):
                lo_of[j2] = a
                hi_of[j2] = b
        for i, k in enumerate(keys):
            a = AMB.get(k)
            if a is None:
                continue
            form = tr_lower(toks[i][2])
            if form not in a[0]:
                continue
            if not everyday and rng.random() > KEEP[k][a[0].index(form)]:
                continue
            prev = tr_lower(toks[i - 1][2]) if i > lo_of[i] else None
            line = str(a[0].index(form)) + '\t' + '\t'.join(features(s, toks, keys, i, prev, lo_of[i], hi_of[i]))
            out[k].append(line)
            if everyday:
                out[k].extend([line] * (EVERYDAY - 1))
    path = f'{W}/model/inst_{j}.pkl'
    with open(path, 'wb') as f:
        pickle.dump(dict(out), f, protocol=pickle.HIGHEST_PROTOCOL)
    return path


def train_key(args):
    k, fl, lines, fmin, l1, drop, epochs, counts = args
    n = len(fl)
    vocab, data, fcount = {}, [], collections.Counter()
    for line in lines:
        p = line.split('\t')
        ids = []
        for ft in p[1:]:
            if drop and ft.startswith(drop):
                continue
            fid = vocab.get(ft)
            if fid is None:
                fid = vocab[ft] = len(vocab)
            ids.append(fid); fcount[fid] += 1
        data.append((int(p[0]), ids))
    if len(data) < 20:
        return k, None
    ok = {fid for fid, c in fcount.items() if c >= fmin}
    data = [(y, [fid for fid in ids if fid in ok]) for y, ids in data]
    V = len(vocab)
    w = [[0.0] * n for _ in range(V)]
    gs = [[1e-8] * n for _ in range(V)]
    b = [0.0] * n; gb = [1e-8] * n
    lr, l2 = 0.3, 1e-4
    r2 = random.Random(11)
    for ep in range(epochs + (2 if l1 else 0)):
        if l1 and 0 < ep <= epochs:
            for fid in list(ok):
                vec = w[fid]; mean = sum(vec) / n
                vec = [x - mean for x in vec]
                vec = [(x - l1 if x > l1 else x + l1 if x < -l1 else 0.0) for x in vec]
                w[fid] = vec
                if ep == epochs and not any(vec):
                    ok.discard(fid)
            if ep == epochs:
                data = [(y, [fid for fid in ids if fid in ok]) for y, ids in data]
        r2.shuffle(data)
        for y, ids in data:
            sc = b[:]
            for fid in ids:
                wf = w[fid]
                for j in range(n):
                    sc[j] += wf[j]
            m = max(sc)
            ex = [math.exp(x - m) for x in sc]
            z = sum(ex)
            for j in range(n):
                g = ex[j] / z - (1.0 if j == y else 0.0)
                if g == 0.0:
                    continue
                gb[j] += g * g
                b[j] -= lr * g / math.sqrt(gb[j])
                for fid in ids:
                    gg = g + l2 * w[fid][j]
                    gs[fid][j] += gg * gg
                    w[fid][j] -= lr * gg / math.sqrt(gs[fid][j])
    names = {fid: ft for ft, fid in vocab.items()}
    wout = {}
    for fid in ok:
        vec = w[fid]; mean = sum(vec) / n
        vec = [round(x - mean, 2) for x in vec]
        if max(abs(x) for x in vec) >= 0.1:
            wout[names[fid]] = vec
    if counts:
        # the examples were not kept at the same rate for every spelling: put the real frequencies back
        kept = collections.Counter(y for y, _ in data)
        b = [b[j] - math.log(max(kept[j], 1) / counts[j]) for j in range(n)]
    mb = sum(b) / n
    return k, {'forms': fl, 'b': [round(x - mb, 2) for x in b], 'w': wout}


if __name__ == '__main__':
    t0 = time.time()
    if MODE == 'extract':
        CAP = int(sys.argv[3]) if len(sys.argv) > 3 else 100000
        AMB = ambiguous_keys(load_counts(W))
        BALANCED = len(sys.argv) > 4 and sys.argv[4] == '1'
        EVERYDAY = int(sys.argv[5]) if len(sys.argv) > 5 else 3
        KEEP = {k: keep_rates(a[1], CAP, BALANCED) for k, a in AMB.items()}
        print('ambiguous keys', len(AMB), flush=True)
        with MP.Pool(NW) as pool:
            paths = pool.map(extract_worker, range(NW))
        inst = collections.defaultdict(list)
        for p in paths:
            with open(p, 'rb') as f:
                for k, lines in pickle.load(f).items():
                    inst[k].extend(lines)
            os.remove(p)
        with open(W + '/model/instances.pkl', 'wb') as f:
            pickle.dump({'forms': {k: a[0] for k, a in AMB.items()}, 'counts': {k: a[1] for k, a in AMB.items()} if BALANCED else {},
                         'inst': dict(inst)},
                        f, protocol=pickle.HIGHEST_PROTOCOL)
        print('instances', sum(len(v) for v in inst.values()), 'keys with data', len(inst), 'sec', int(time.time() - t0))
    else:
        OUT = sys.argv[3]
        FMIN = int(sys.argv[4]) if len(sys.argv) > 4 else 15
        L1 = float(sys.argv[5]) if len(sys.argv) > 5 else 0.3
        DROP = tuple(x + ':' for x in sys.argv[6].split(',') if x and x != '-') if len(sys.argv) > 6 else ()
        EPOCHS = int(sys.argv[7]) if len(sys.argv) > 7 else 5
        with open(W + '/model/instances.pkl', 'rb') as f:
            d = pickle.load(f)
        jobs = [(k, d['forms'][k], lines, FMIN, L1, DROP, EPOCHS, d.get('counts', {}).get(k)) for k, lines in d['inst'].items()]
        jobs.sort(key=lambda j: -len(j[2]))
        model, nw = {}, 0
        with MP.Pool(NW) as pool:
            for k, m in pool.imap_unordered(train_key, jobs, chunksize=4):
                if m is not None:
                    model[k] = m; nw += len(m['w'])
        with open(W + '/model/' + OUT, 'w', encoding='utf-8') as fo:
            json.dump(model, fo, ensure_ascii=False, separators=(',', ':'))
        print(OUT, 'keys', len(model), 'weights', nw, 'sec', int(time.time() - t0), 'MB', round(os.path.getsize(W + '/model/' + OUT) / 1e6, 2))
