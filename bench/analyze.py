# Error analysis for the old table + a "trust table, repair non-words" hybrid.
import sys, collections, json
W = sys.argv[1]
sys.argv = [sys.argv[0], W, '/dev/null']
src = open(W + '/scripts/bench.py', encoding='utf-8').read().split("build_table()\nsets")[0]
exec(compile(src, 'bench_head', 'exec'))
# all known surface forms with counts
FORMS = collections.defaultdict(dict)
for line in open(f'{W}/data_freq/tr_full.txt', encoding='utf-8'):
    p = line.split()
    if len(p) == 2 and WORD.fullmatch(p[0]):
        w = norm(p[0]); FORMS[asciify(w)][w] = FORMS[asciify(w)].get(w, 0) + int(p[1])
def low(w): return w.replace('İ', 'i').replace('I', 'ı').lower()
def recase(src_w, form): return ''.join(tr_upper(o) if s.isupper() else o for s, o in zip(src_w, form))

def make_v1(min_best, ratio):
    def fn(t):
        y = sys_yuret(t)
        if len(y) != len(t): return t
        out = list(y)
        for m in WORD.finditer(t):
            aw = m.group()
            if aw != asciify(aw): out[m.start():m.end()] = aw; continue   # word already has Turkish letters: keep
            forms = FORMS.get(ascii_lower(aw))
            if not forms: continue
            yw = low(y[m.start():m.end()])
            best = max(forms, key=forms.get)
            if best != yw and forms[best] >= min_best and forms[best] >= ratio * forms.get(yw, 0):
                out[m.start():m.end()] = recase(aw, best)
        return ''.join(out)
    return fn

sets = {'ud_dev': ud(['boun-dev', 'imst-dev']), 'ud_test': ud(['boun-test', 'imst-test']), 'tatoeba_20k': tatoeba(20000, 20261207)}
res = {}
# classify yuret errors on test sets
for sn in ('ud_test', 'tatoeba_20k'):
    cls = collections.Counter(); ex = collections.defaultdict(list)
    for g in sets[sn]:
        a = asciify(g); o = sys_yuret(a)
        for m in WORD.finditer(g):
            gw, ow = low(g[m.start():m.end()]), low(o[m.start():m.end()])
            if gw == ow: continue
            forms = FORMS.get(asciify(gw).replace('ı','i'), {}) or FORMS.get(ascii_lower(a[m.start():m.end()]), {})
            gk, ok = forms.get(gw, 0), forms.get(ow, 0)
            if gk and not ok: c = 'A_output_is_nonword_gold_known (dictionary fixes)'
            elif gk and ok and gk >= 20 * ok: c = 'B_both_known_gold_20x_more_frequent (frequency fixes)'
            elif gk and ok: c = 'C_truly_ambiguous (needs context)'
            elif not gk and ok: c = 'D_gold_unknown_output_known'
            else: c = 'E_both_unknown (names, rare)'
            cls[c] += 1
            if len(ex[c]) < 14: ex[c].append(f'{gw}->{ow}')
    res['yuret_errors ' + sn] = {k: [v, ex[k]] for k, v in sorted(cls.items())}
for mb, r in [(5, 20), (20, 20), (5, 50), (20, 100), (50, 10), (5, 5)]:
    fn = make_v1(mb, r)
    for sn in sets:
        e = evaluate(fn, sets[sn])
        res[f'v1(min={mb},ratio={r}) {sn}'] = {k: e[k] for k in ('word_acc', 'diacritic_word_acc', 'plain_word_broken', 'sentence_acc', 'damage_on_correct_text', 'words_per_sec')}
for sn in ('ud_dev',):
    e = evaluate(sys_yuret, sets[sn]); res['yuret ' + sn] = {k: e[k] for k in ('word_acc', 'sentence_acc', 'damage_on_correct_text')}
json.dump(res, open(sys.argv[1] + '/result2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
