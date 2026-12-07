"""Research engine (reference behaviour for the shipped ports). Not the shipped code."""
import collections, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import WORD, VOWELS, TR_CHARS, key_of, tr_lower, recase, asciify

APOS = ("'", '’', '‘', 'ʼ')


def load_counts(workdir, min_total=1):
    forms = {}
    with open(workdir + '/model/counts.tsv', encoding='utf-8') as f:
        for line in f:
            k, rest = line.rstrip('\n').split('\t')
            g = {}
            for p in rest.split(' '):
                fm, c = p.rsplit(':', 1)
                g[fm] = int(c)
            if sum(g.values()) >= min_total:
                forms[k] = g
    return forms


def candidates(g, share=0.005, min_c=5):
    """Forms of one key worth choosing between, most frequent first."""
    tot = sum(g.values())
    out = [(fm, c) for fm, c in g.items() if c >= min_c and c >= share * tot]
    out.sort(key=lambda x: -x[1])
    return out or [max(g.items(), key=lambda x: x[1])]


def last_vowel(form):
    for ch in reversed(form):
        if ch in VOWELS:
            return ch
    return '-'


def tokenize(text):
    return [(m.start(), m.end(), m.group()) for m in WORD.finditer(text)]


def features(text, toks, keys, i, prev_form):
    """Context features of token i. prev_form = already restored (or gold) lower-case form of token i-1."""
    s, e, w = toks[i]
    f = []
    l1 = keys[i - 1] if i > 0 else '^'
    r1 = keys[i + 1] if i + 1 < len(toks) else '$'
    f.append('l:' + l1)
    f.append('r:' + r1)
    f.append('L:' + (keys[i - 2] if i > 1 else '^'))
    f.append('R:' + (keys[i + 2] if i + 2 < len(toks) else '$'))
    f.append('ls:' + l1[-3:])
    f.append('rs:' + r1[-3:])
    f.append('lr:' + l1 + '_' + r1)
    stem = glued_stem(text, toks, i)
    if stem is not None:
        kind, val = stem
        if kind == 'word':
            pw = toks[i - 1][2]
            if len(pw) > 1 and pw.isupper():
                f.append('ac:' + asciify(pw[-1]))          # acronym: read letter by letter or as a word
                f.append('acv:' + (last_vowel(prev_form) if prev_form else '-'))
            else:
                f.append('a:' + (last_vowel(prev_form) if prev_form else '-'))
        else:
            f.append('d:' + val)
    elif prev_form is not None:
        f.append('v:' + last_vowel(prev_form))
    if w[0].isupper() and i > 0 and stem is None:
        f.append('c:1')
    nxt = text[e:e + 1]
    if nxt and not nxt.isspace() and not nxt.isalpha():
        f.append('p:' + nxt)
    return f


def digit_class(num):
    """How a number ends when spoken: last non-zero digit, or the size of the trailing zeros."""
    z = len(num) - len(num.rstrip('0'))
    if z == 0:
        return num[-1]
    if z == 1:
        return (num[-2] if len(num) > 1 else '') + '0'
    return 'z' + str(min(z, 9))


def glued_stem(text, toks, i):
    """If token i is a suffix written after an apostrophe, say what it is attached to:
    ('word', None) for the previous token, ('num', digit_class) for a number, else None."""
    s = toks[i][0]
    if s < 2 or text[s - 1] not in APOS:
        return None
    if i > 0 and toks[i - 1][1] == s - 1:
        return ('word', None)
    j = s - 1
    while j > 0 and text[j - 1].isdigit():
        j -= 1
    if j < s - 1:
        return ('num', digit_class(text[j:s - 1]))
    return None


class LRContext:
    """Per-key logistic regression: model[key] = {'forms': [...], 'b': [...], 'w': {feature: [...]}}."""
    def __init__(self, path):
        with open(path, encoding='utf-8') as f:
            self.m = json.load(f)

    def choose(self, key, feats, mode=None):
        e = self.m.get(key)
        if e is None:
            return None, 0.0
        sc = list(e['b'])
        w = e['w']
        for ft in feats:
            v = w.get(ft)
            if v is not None:
                for j in range(len(sc)):
                    sc[j] += v[j]
        order = sorted(range(len(sc)), key=lambda j: -sc[j])
        return e['forms'][order[0]], sc[order[0]] - sc[order[1]]


class Context:
    def __init__(self, path):
        with open(path, encoding='utf-8') as f:
            self.m = json.load(f)

    def choose(self, key, feats, mode='nb', alpha=0.5, wcap=None):
        """Return (form, margin). margin = log-odds gap between best and second."""
        e = self.m.get(key)
        if e is None:
            return None, 0.0
        forms, prior, table = e['forms'], e['n'], e['f']
        tot = sum(prior)
        scores = [math.log((p + alpha) / (tot + alpha * len(forms))) for p in prior]
        if mode == 'nb':
            for ft in feats:
                c = table.get(ft)
                if c is None:
                    continue
                for j in range(len(forms)):
                    scores[j] += math.log((c[j] + alpha) / (prior[j] + alpha * 2)) - math.log((sum(c) + alpha) / (tot + alpha * 2))
        else:  # decision list: strongest single piece of evidence wins
            best = None
            for ft in feats:
                c = table.get(ft)
                if c is None:
                    continue
                rates = sorted(((c[j] + alpha) / (prior[j] + alpha * 2), j) for j in range(len(forms)))
                strength = math.log(rates[-1][0] / rates[-2][0])
                if best is None or strength > best[0]:
                    best = (strength, [math.log((c[j] + alpha) / (prior[j] + alpha * 2)) for j in range(len(forms))])
            if best:
                scores = [scores[j] + best[1][j] for j in range(len(forms))]
        order = sorted(range(len(forms)), key=lambda j: -scores[j])
        return forms[order[0]], scores[order[0]] - scores[order[1]]


class Engine:
    def __init__(self, forms, ctx, yuret=None, mode='nb', min_known=2, share=0.005, min_c=5, protect=True, word_fn=None):
        self.forms, self.ctx, self.yuret, self.mode = forms, ctx, yuret, mode
        self.min_known, self.share, self.min_c, self.protect = min_known, share, min_c, protect
        self.word_fn = word_fn   # unknown words: restore the word on its own (no sentence context)

    @staticmethod
    def typed_segments(text, toks):
        """Per token: True if its sentence was evidently typed with Turkish letters already (leave it alone).
        Rule: at least one word with a Turkish letter per six words of the sentence."""
        flags = [False] * len(toks)
        start = 0
        for i in range(len(toks) + 1):
            if i == len(toks) or (i > start and any(c in '.!?\n' for c in text[toks[i - 1][1]:toks[i][0]])):
                n = i - start
                t = sum(1 for j in range(start, i) if any(c in TR_CHARS for c in toks[j][2]))
                if t >= 1 and t * 6 >= n:
                    for j in range(start, i):
                        flags[j] = True
                start = i
        return flags

    def restore(self, text, info=None):
        """info (optional list) receives per token (start, end, kind, margin) for confidence work."""
        toks = tokenize(text)
        keys = [key_of(w) for _, _, w in toks]
        y = self.yuret(text) if (self.yuret and not self.word_fn) else text
        if len(y) != len(text):
            y = text
        out = list(text)
        prev_form = None
        typed = self.typed_segments(text, toks) if self.protect else [False] * len(toks)
        for i, (s, e, w) in enumerate(toks):
            kind, margin = 'plain', 99.0
            if typed[i] or any(c in TR_CHARS for c in w):
                form, kind = tr_lower(w), 'typed'
            elif not any(c in 'cgiosu' for c in keys[i]):
                form = keys[i]
            elif len(w) == 1 and glued_stem(text, toks, i) is None:
                form, kind = tr_lower(w) if w != 'I' else 'ı', 'letter'   # initials, "o", list letters: keep as typed
            else:
                g = self.forms.get(keys[i])
                if g is None or sum(g.values()) < self.min_known:
                    form, kind, margin = (self.word_fn(keys[i]) if self.word_fn else tr_lower(y[s:e])), 'unknown', 0.0
                else:
                    cands = candidates(g, self.share, self.min_c)
                    if len(cands) == 1:
                        form, kind = cands[0][0], 'known'
                        margin = math.log((cands[0][1] + 1) / (sum(g.values()) - cands[0][1] + 1))
                    else:
                        form, margin = (self.ctx.choose(keys[i], features(text, toks, keys, i, prev_form), self.mode) if self.ctx else (None, 0.0))
                        kind = 'context'
                        if form is None:
                            form, kind = cands[0][0], 'prior'
                            margin = math.log((cands[0][1] + 1) / (cands[1][1] + 1))
                if len(form) == e - s:
                    out[s:e] = recase(w, form)
            if info is not None:
                info.append((s, e, kind, margin))
            prev_form = tr_lower(''.join(out[s:e]))
        return ''.join(out)


def evaluate(fn, sents, with_damage=True, max_errors=40):
    import time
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
            continue
        ok_all = True
        for s, e in spans:
            gw, ow = g[s:e], o[s:e]
            if ow == gw:
                st['ok'] += 1
            else:
                ok_all = False; errs[(tr_lower(gw), tr_lower(ow))] += 1
        st['sent_ok'] += ok_all
    dmg = dw = 0
    if with_damage:
        for g in sents:
            o = fn(g)
            spans = [m.span() for m in WORD.finditer(g)]
            dw += len(spans)
            dmg += len(spans) if len(o) != len(g) else sum(1 for s, e in spans if o[s:e] != g[s:e])
    return {'word_acc': round(100 * st['ok'] / st['words'], 3), 'sentence_acc': round(100 * st['sent_ok'] / st['sent'], 2),
            'damage': round(100 * dmg / max(1, dw), 3), 'wps': int(st['words'] / dt), 'words': st['words'],
            'top_errors': [f'{g}->{o} x{n}' for (g, o), n in errs.most_common(max_errors)]}
