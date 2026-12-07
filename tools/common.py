"""Shared helpers for the research/build scripts (not shipped in the package)."""
import bz2, os, random, re, sys

CIRC = str.maketrans('âîûÂÎÛ', 'aiuAİU')
ASC = str.maketrans('çğıöşüÇĞİÖŞÜ', 'cgiosuCGIOSU')
TR_CHARS = set('çğıöşüÇĞİÖŞÜ')
WORD = re.compile(r"[A-Za-zçğıöşüÇĞİÖŞÜ]+")
VOWELS = 'aeıioöuü'


def norm(s):
    """Fold circumflex letters; they are not restored by this tool."""
    return s.translate(CIRC)


def asciify(s):
    return s.translate(ASC)


def tr_lower(w):
    return w.replace('İ', 'i').replace('I', 'ı').lower()


def tr_upper_char(c):
    return {'i': 'İ', 'ı': 'I'}.get(c, c.upper())


def key_of(w):
    """Lookup key: what the word looks like typed on an English keyboard, lower-cased."""
    return asciify(w).replace('I', 'i').lower()


def recase(src, form):
    """Give lower-case form the capitalisation pattern of src (same length)."""
    return ''.join(tr_upper_char(o) if s.isupper() else o for s, o in zip(src, form))


def looks_turkish(s):
    """Training/test filter: drop sentences that were themselves typed without Turkish letters, or are foreign."""
    n = len(WORD.findall(s))
    return n >= 3 and sum(1 for c in s if c in TR_CHARS) >= max(1, n // 6)


def leipzig(workdir, name):
    with open(f'{workdir}/data_leipzig/{name}/{name}/{name}-sentences.txt', encoding='utf-8') as f:
        for line in f:
            p = line.rstrip('\n').split('\t', 1)
            if len(p) == 2:
                yield norm(p[1])


def ud(workdir, names):
    for n in names:
        with open(f'{workdir}/data_ud/{n}.conllu', encoding='utf-8') as f:
            for line in f:
                if line.startswith('# text = '):
                    yield norm(line[9:].strip())


def tatoeba_split(workdir):
    """Fixed shuffle: first 20k = test, next 20k = dev, rest = train (minus sentences whose key form is in test/dev)."""
    with bz2.open(f'{workdir}/data_tatoeba/tur_sentences.tsv.bz2', 'rt', encoding='utf-8') as f:
        rows = [norm(l.rstrip('\n').split('\t', 2)[2]) for l in f]
    random.Random(20261207).shuffle(rows)
    test, dev, rest = rows[:20000], rows[20000:40000], rows[40000:]
    held = {key_of(s) for s in test} | {key_of(s) for s in dev}
    return test, dev, [s for s in rest if key_of(s) not in held]


def news_split(workdir):
    """Leipzig news 2024 (a year not used for training): fixed shuffle, 20k test + 10k dev, Turkish-looking only."""
    rows = [s for s in leipzig(workdir, 'tur_news_2024_100K') if looks_turkish(s)]
    random.Random(20261207).shuffle(rows)
    return rows[:20000], rows[20000:30000]


TRAIN_CORPORA = ('tur_news_2020_1M', 'tur_wikipedia_2021_1M', 'tur-tr_web_2019_1M', 'tur_news_2019_1M', 'tur_news_2022_1M',
                 'tur_news_2023_1M', 'tur_newscrawl_2018_1M', 'tur_mixed_2014_1M', 'tur_wikipedia_2016_1M', 'tur-tr_web_2015_1M')


def held_out_keys(workdir):
    """Key forms of every sentence used for measuring (dev + test); none of them may be trained on."""
    held = {key_of(s) for s in ud(workdir, ['boun-dev', 'imst-dev', 'boun-test', 'imst-test'])}
    held |= {key_of(s) for s in leipzig(workdir, 'tur_news_2024_100K')}
    t, d, _ = tatoeba_split(workdir)
    held |= {key_of(s) for s in t} | {key_of(s) for s in d}
    return held


def train_sentences(workdir, corpora=None, with_source=False):
    """Every training sentence once: Turkish-looking, not held out, duplicates across corpora dropped.
    with_source: yield (corpus name, sentence) instead of the sentence."""
    held = held_out_keys(workdir)
    seen = set()
    for name in (corpora or TRAIN_CORPORA):
        if not os.path.exists(f'{workdir}/data_leipzig/{name}/{name}/{name}-sentences.txt'):
            continue
        for s in leipzig(workdir, name):
            if not looks_turkish(s):
                continue
            k = key_of(s)
            h = hash(k)
            if h in seen or k in held:
                continue
            seen.add(h)
            yield (name, s) if with_source else s
    for s in tatoeba_split(workdir)[2]:
        if (looks_turkish(s) or len(WORD.findall(s)) < 3) and key_of(s) not in held:
            yield ('tatoeba', s) if with_source else s

def load_yuret(workdir):
    sys.path.insert(0, workdir + '/pkg_yuret/turkish-deasciifier-master')
    from turkish.deasciifier import Deasciifier
    return lambda t: Deasciifier(t).convert_to_turkish()
