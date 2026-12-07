# Measurement harness: strip Turkish diacritics from correct text, restore with each system, compare.
import sys, re, json, time, bz2, random, collections
W = sys.argv[1]
sys.path.insert(0, W + '/pkg_turkcekit/turkce_kit-0.2.1/src')
sys.path.insert(0, W + '/pkg_yuret/turkish-deasciifier-master')
from turkish.deasciifier import Deasciifier
import turkce_kit

CIRC = str.maketrans('âîûÂÎÛ', 'aiuAİU')
ASC = str.maketrans('çğıöşüÇĞİÖŞÜ', 'cgiosuCGIOSU')
WORD = re.compile(r"[A-Za-zçğıöşüÇĞİÖŞÜ]+")
def asciify(s): return s.translate(ASC)
def norm(s): return s.translate(CIRC)

# ---- data
def ud(names):
    out = []
    for n in names:
        for line in open(f'{W}/data_ud/{n}.conllu', encoding='utf-8'):
            if line.startswith('# text = '): out.append(norm(line[9:].strip()))
    return out
def tatoeba(n, seed):
    rows = [norm(l.rstrip('\n').split('\t', 2)[2]) for l in bz2.open(f'{W}/data_tatoeba/tur_sentences.tsv.bz2', 'rt', encoding='utf-8')]
    random.Random(seed).shuffle(rows)
    return rows[:n]

# ---- systems
def sys_none(t): return t
def sys_yuret(t): return Deasciifier(t).convert_to_turkish()
def sys_tk(t): return turkce_kit.deasciify(t)

TABLE = {}
def build_table(min_count=3):
    groups = collections.defaultdict(dict)
    for line in open(f'{W}/data_freq/tr_full.txt', encoding='utf-8'):
        p = line.split()
        if len(p) != 2: continue
        w, c = p[0], int(p[1])
        if c < min_count or not WORD.fullmatch(w): continue
        w = norm(w)
        groups[asciify(w)][w] = groups[asciify(w)].get(w, 0) + c
    for a, forms in groups.items():
        best = max(forms, key=forms.get)
        TABLE[a] = (best, forms[best] / sum(forms.values()))
def tr_upper(c): return {'i': 'İ', 'ı': 'I'}.get(c, c.upper())
def ascii_lower(w): return w.replace('I', 'i').lower()
def table_word(w):
    hit = TABLE.get(ascii_lower(w))
    if not hit: return None
    return ''.join(tr_upper(o) if s.isupper() else o for s, o in zip(w, hit[0]))
def sys_table(t):
    return WORD.sub(lambda m: table_word(m.group()) or m.group(), t)
def sys_hybrid(t):
    y = sys_yuret(t)
    if len(y) != len(t): y = t
    out = list(y)
    for m in WORD.finditer(t):
        r = table_word(m.group())
        if r is not None: out[m.start():m.end()] = r
    return ''.join(out)

SYSTEMS = [('none', sys_none), ('yuret_2010_table', sys_yuret), ('turkce_kit_0.2.1', sys_tk), ('freq_table_v0', sys_table), ('freq_table_v0+yuret', sys_hybrid)]

def evaluate(fn, sents):
    st = collections.Counter(); errs = collections.Counter()
    t0 = time.perf_counter()
    outs = [fn(asciify(g)) for g in sents]
    dt = time.perf_counter() - t0
    for g, o in zip(sents, outs):
        a = asciify(g)
        spans = [m.span() for m in WORD.finditer(g)]
        st['sent'] += 1; st['words'] += len(spans)
        if len(o) != len(g):
            st['len_mismatch'] += 1
            st['dia'] += sum(1 for s, e in spans if g[s:e] != a[s:e]); st['plain'] += sum(1 for s, e in spans if g[s:e] == a[s:e])
            continue
        ok_all = True
        for s, e in spans:
            gw, ow, aw = g[s:e], o[s:e], a[s:e]
            need = gw != aw
            st['dia' if need else 'plain'] += 1
            if ow == gw:
                st['ok'] += 1; st['dia_ok' if need else 'plain_ok'] += 1
            else:
                ok_all = False; errs[(aw.lower(), gw.lower(), ow.lower())] += 1
        if ok_all: st['sent_ok'] += 1
    # damage on already-correct text
    dmg = dw = 0
    for g in sents:
        o = fn(g)
        spans = [m.span() for m in WORD.finditer(g)]
        dw += len(spans)
        dmg += len(spans) if len(o) != len(g) else sum(1 for s, e in spans if o[s:e] != g[s:e])
    return {
        'word_acc': round(100 * st['ok'] / st['words'], 2),
        'diacritic_word_acc': round(100 * st['dia_ok'] / max(1, st['dia']), 2),
        'plain_word_broken': round(100 * (1 - st['plain_ok'] / max(1, st['plain'])), 2),
        'sentence_acc': round(100 * st['sent_ok'] / st['sent'], 2),
        'damage_on_correct_text': round(100 * dmg / dw, 2),
        'words_per_sec': int(st['words'] / dt),
        'len_mismatch': st['len_mismatch'], 'words': st['words'], 'sentences': st['sent'],
        'top_errors': [f'{a}: want {g}, got {o} x{n}' for (a, g, o), n in errs.most_common(40)],
    }

build_table()
sets = {'ud_test_2079': ud(['boun-test', 'imst-test']), 'tatoeba_20k': tatoeba(20000, 20261207)}
res = {'table_size': len(TABLE)}
for sn, sents in sets.items():
    for name, fn in SYSTEMS:
        res[f'{sn} | {name}'] = evaluate(fn, sents)
json.dump(res, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
