"""Build the shipped data file from the trained pieces.
Usage: python3 -I build_data.py <workdir> [context_model] [min_count=2] [known_min=2] [experiment_out.json]
min_count: a word must be seen this often to enter the dictionary; known_min: ... to count as "known" (Bloom filter).
Writes python/harfiyen/harfiyen-data.json and js/harfiyen-data.js (same content, wrapped for <script>);
with experiment_out.json given, writes only that file (for measuring a variant without touching the shipped data)."""
import base64, datetime, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'python'))
from engine import load_counts, candidates
from harfiyen.core import Patterns, Bloom, key_of, feat_hash

W = sys.argv[1]
CTX = sys.argv[2] if len(sys.argv) > 2 else 'ctx.json'
MINC = int(sys.argv[3]) if len(sys.argv) > 3 else 2
KNOWN_MIN = int(sys.argv[4]) if len(sys.argv) > 4 else 3
EXP_OUT = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != '-' else None
WMIN = int(sys.argv[6]) if len(sys.argv) > 6 else 1        # drop weights smaller than this (in 1/16 units)
HEXTRA = int(sys.argv[7]) if len(sys.argv) > 7 else 8      # hash bits beyond log2(number of weights of the key)
BLOOM_BITS = int(sys.argv[8]) if len(sys.argv) > 8 else 9  # Bloom filter bits per known word
VERSION = '0.3.0'

sys.path.insert(0, W + '/pkg_yuret/turkish-deasciifier-master')
from turkish.deasciifier import Deasciifier
patterns = {k: dict(v) for k, v in Deasciifier.turkish_pattern_table.items()}
pat = Patterns(patterns)

forms = load_counts(W)
with open(W + '/model/' + CTX, encoding='utf-8') as f:
    model = json.load(f)

SCALE = 16                      # weights are stored as signed bytes: 16 = 1.0
ctx_forms, ctx_meta, ctx_w = [], [], bytearray()
exceptions, known = [], []
nweights = 0


def varint(x):
    out = bytearray()
    while True:
        b = x & 127
        x >>= 7
        if x:
            out.append(b | 128)
        else:
            out.append(b)
            return out


def clip(x):
    return max(-127, min(127, x))


def add_ctx(fl, bias, weights):
    """weights: {feature string: [w per form]} (floats). Packs them under a per-key hash of the feature string."""
    global nweights
    n = len(fl)
    hbits = min(24, max(8, len(weights).bit_length() + HEXTRA))
    mask = (1 << hbits) - 1
    table = {}
    for ft, vec in weights.items():
        q = [round(SCALE * x) for x in vec]
        if max(abs(x) for x in q) < WMIN:
            continue
        h = feat_hash(ft) & mask
        old = table.get(h)
        table[h] = q if old is None else [a + b for a, b in zip(old, q)]
    block = bytearray()
    prev = 0
    for h in sorted(table):
        block += varint(h - prev)
        prev = h
        q = [clip(x) for x in table[h]]
        for x in (q[:1] if n == 2 else q):
            block.append(x & 255)
    nweights += len(table)
    ctx_forms.append(' '.join(fl))
    ctx_meta.extend([round(SCALE * b) for b in bias] + [hbits, len(block)])
    ctx_w.extend(block)


def pack_words(words):
    out, prev = [], ''
    for w in sorted(set(words)):
        n = 0
        while n < len(prev) and n < len(w) and prev[n] == w[n]:
            n += 1
        out.append(chr(48 + n) + w[n:])
        prev = w
    return '\n'.join(out)


for key in sorted(forms):
    g = forms[key]
    if not any(c in 'cgiosu' for c in key) or sum(g.values()) < MINC:
        continue
    if sum(g.values()) >= KNOWN_MIN:
        known.append(key)
    cands = candidates(g)
    if len(cands) == 1:
        form = cands[0][0]
        assert len(form) == len(key) and key_of(form) == key, (key, form)
        if pat.word(key) != form:
            exceptions.append(form)
        continue
    m = model.get(key)
    if m is None:       # several real forms but too little data for a model: frequency only
        add_ctx([fm for fm, _ in cands[:4]], [math.log(c) for _, c in cands[:4]], {})
    else:
        add_ctx(m['forms'], m['b'], m['w'])

k = 6 if BLOOM_BITS >= 9 else 5
mbits = (len(known) * BLOOM_BITS + 7) // 8 * 8
bits = bytearray(mbits // 8)
for key in known:
    for p in Bloom.positions(key, mbits, k):
        bits[p >> 3] |= 1 << (p & 7)

# opt-in circumflex mode: forms that careful writers in the training corpora spell with â î û (tools/build_circ.py);
# a form whose plain twin is also a different common word is only offered as an alternative
CIRC_MIN, CIRC_SHARE = 20, 0.1
# (not ama/âmâ, an/ân, kara/kâra, dahi/dâhi: the circumflex word is too rare to mark every common one)
CIRC_ASK = {'hala', 'kar', 'karı', 'karlı', 'alem', 'adet', 'yar', 'hal', 'şura'}
circ, circ_ask = [], []
if os.path.exists(W + '/model/circ.tsv'):
    seen = set()
    with open(W + '/model/circ.tsv', encoding='utf-8') as f:
        for line in f:
            form, c, p = line.rstrip('\n').split('\t')
            c, p = int(c), int(p)
            twin = form.translate(str.maketrans('âîû', 'aiu'))
            if c < CIRC_MIN or (c / (c + p) < CIRC_SHARE and twin not in CIRC_ASK) or len(form) < 3 or twin in seen:
                continue
            seen.add(twin)
            (circ_ask if twin in CIRC_ASK else circ).append(form)

data = {
    'version': VERSION,
    'built': datetime.date.today().isoformat(),
    'unsure_margin': 3 * SCALE,
    'patterns': patterns,
    'exceptions': pack_words(exceptions),
    'ctx_forms': '\n'.join(ctx_forms),
    'ctx_meta': ctx_meta,
    'ctx_w': base64.b64encode(bytes(ctx_w)).decode('ascii'),
    'circ': pack_words(circ),
    'circ_ask': pack_words(circ_ask),
    'bloom': {'m': mbits, 'k': k, 'bits': base64.b64encode(bytes(bits)).decode('ascii')},
}
if os.path.exists(W + '/model/tidy.json'):      # opt-in tidy step (tools/train_tidy.js)
    with open(W + '/model/tidy.json', encoding='utf-8') as f:
        data['tidy'] = json.load(f)
text = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
out_py = EXP_OUT or os.path.join(ROOT, 'python', 'harfiyen', 'harfiyen-data.json')
out_js = os.path.join(ROOT, 'js', 'harfiyen-data.js')
os.makedirs(os.path.dirname(out_py) or '.', exist_ok=True)
with open(out_py, 'w', encoding='utf-8') as f:
    f.write(text)
if not EXP_OUT:
    with open(out_js, 'w', encoding='utf-8') as f:
        f.write('/* harfiyen data ' + VERSION + ' - generated by tools/build_data.py, do not edit. Licences: see NOTICE. */\n')
        f.write('(function(g){var d=' + text + ';if(typeof module!=="undefined"&&module.exports){module.exports=d;}else{g.HARFIYEN_DATA=d;}})(typeof globalThis!=="undefined"?globalThis:this);\n')
part = lambda o: len(json.dumps(o, ensure_ascii=False, separators=(',', ':')).encode()) / 1e6
print(f'circumflex forms {len(circ)} (+{len(circ_ask)} offered only)')
print(f'known keys {len(known)}  exceptions {len(exceptions)}  ctx keys {len(ctx_forms)}  weights {nweights}')
print(f'sizes MB: patterns {part(patterns):.2f}  exceptions {part(data["exceptions"]):.2f}  ctx_forms {part(data["ctx_forms"]):.2f}  ctx_meta {part(ctx_meta):.2f}  ctx_w {part(data["ctx_w"]):.2f}  bloom {part(data["bloom"]):.2f}  total {os.path.getsize(out_py)/1e6:.2f}')
