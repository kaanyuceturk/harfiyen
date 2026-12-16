"""harfiyen core: restore Turkish diacritics in text typed on an English keyboard.

The JavaScript port (js/harfiyen.js) follows this file step by step; change both together and
run tests/agreement to prove they still give identical output.
"""
import base64
import json
import os
import re

LETTERS = 'A-Za-zçğıöşüÇĞİÖŞÜâîûÂÎÛ'
WORD = re.compile('[' + LETTERS + ']+')
TR_CHARS = frozenset('çğıöşüÇĞİÖŞÜâîûÂÎÛ')
UPPER = frozenset('ABCDEFGHIJKLMNOPQRSTUVWXYZÇĞİÖŞÜÂÎÛ')
AMBIGUOUS = frozenset('cgiosu')
INITIALS = frozenset('CIOSU')        # capitals that may stand for Ç İ Ö Ş Ü when used as an initial (no name starts with Ğ)
VOWELS = 'aeıioöuü'
APOS = ("'", '’', '‘', 'ʼ')
SPACES = ' \t\r\n\u00a0'
CLOSERS = '"\'”’)]»'
QUOTE_ENDS = '"”»'
FOREIGN_LETTERS = frozenset('qwx')
WRAP_MIN = 15                        # shortest line that can be the first part of a wrapped sentence
# frequent English words that are not Turkish words: a sentence where they are a quarter of the words is left alone
ENGLISH = frozenset('the and of to for with this that are was you have from by or we they his will would what which there '
                    'their but all were been your if my she its our who how when where why than then them these those '
                    'about into over after before because could should does did being more most some any'.split())
# English words that are also Turkish ones or too short to tell: a short sentence made only of these and the words above
# ("Is this ok") is English
ENGLISH_TOO = frozenset('a i is it in on at an as am be he me no not so do can us up ok yes good go see has had did one new '
                        'here now just like know want time right very much thanks please'.split())

_ASCII_UP = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
_ASCII_LO = 'abcdefghijklmnopqrstuvwxyz'
# what a letter looks like when typed on an English keyboard, lower-cased
FOLD = dict(zip(_ASCII_UP, _ASCII_LO))
FOLD.update({'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u', 'Ç': 'c', 'Ğ': 'g', 'İ': 'i', 'Ö': 'o',
             'Ş': 's', 'Ü': 'u', 'â': 'a', 'î': 'i', 'û': 'u', 'Â': 'a', 'Î': 'i', 'Û': 'u'})
LOWER = dict(zip(_ASCII_UP, _ASCII_LO))
LOWER.update({'I': 'ı', 'İ': 'i', 'Ç': 'ç', 'Ğ': 'ğ', 'Ö': 'ö', 'Ş': 'ş', 'Ü': 'ü', 'Â': 'â', 'Î': 'î', 'Û': 'û'})
UPCHAR = dict(zip(_ASCII_LO, _ASCII_UP))
UPCHAR.update({'i': 'İ', 'ı': 'I', 'ç': 'Ç', 'ğ': 'Ğ', 'ö': 'Ö', 'ş': 'Ş', 'ü': 'Ü', 'â': 'Â', 'î': 'Î', 'û': 'Û'})
# left context of the pattern table: letters carrying a diacritic are written as upper-case ASCII
_PAT_LEFT = {'ç': 'C', 'ğ': 'G', 'ı': 'I', 'ö': 'O', 'ş': 'S', 'ü': 'U'}
_TOGGLE = {'c': 'ç', 'g': 'ğ', 'i': 'ı', 'o': 'ö', 's': 'ş', 'u': 'ü'}
# the six Turkish letters, each with the characters that show the writer can type it
_KEYS_OF = {'ç': 'çÇ', 'ğ': 'ğĞ', 'ı': 'ıİ', 'ö': 'öÖ', 'ş': 'şŞ', 'ü': 'üÜ'}

_DOMAIN = re.compile(r'^[A-Za-z0-9_.-]+\.(com|net|org|edu|gov|io|tr|co|info|biz|me|app|dev|ai|de|uk|ru|fr|eu|tv)(\.[A-Za-z]{2})?([/:?#].*)?$', re.I)
_DOTTED = re.compile(r'^[^\W\d_]{1,2}(\.[^\W\d_]{1,2})+\.?[,;:!?)]*$')
_WRAP_GAP = re.compile(r'[ \t\r]*,?\n[ \t\r]*\Z')
_CHUNK = re.compile(r'\S+')
# dotted abbreviations whose plain spelling stands for a Turkish one: A.S. -> A.Ş. (company), M.O. -> M.Ö. (BC)
_DOTTED_TR = {'A.S': 'A.Ş', 'M.O': 'M.Ö'}
# markup and code that is left alone wherever it stands: LaTeX commands (and the label-like argument of a few),
# HTML tags and entities, hashtags, `code`
_STRUCTURE = re.compile(r'\\(?:cite[A-Za-z]*|[a-z]*ref|label|begin|end|usepackage|documentclass|includegraphics|input|include'
                        r'|bibliography|bibliographystyle|url|href)\*?(?:\[[^\]\n]*\])*\{[^}\n]*\}'
                        r'|\\[A-Za-z]+|</?[A-Za-z][^<>\n]*>|&#?[A-Za-z0-9]+;|#[A-Za-z0-9_çğıöşüÇĞİÖŞÜ]+|`[^`\n]+`')
# everyday spellings of verb endings -> the written one ("gidiyom" -> "gidiyorum"): the stem's letters are learned from the
# written form, the ending stays as typed
_SPOKEN = [(a, b) for a, b in (x.split('>') for x in (
    'yosunuz>yorsunuz yosun>yorsun yolar>yorlar yodum>yordum yodun>yordun yodu>yordu yom>yorum yon>yorsun yoz>yoruz yo>yor '
    'cam>acagim cem>ecegim caz>acagiz cez>ecegiz cak>acak cek>ecek').split())]
# a chunk that is a file name or a path
_FILE = re.compile(r'^(?:[A-Za-z]:\\|~?/|\.\.?/)|\.(?:json|txt|py|js|ts|html?|css|md|pdf|docx?|xlsx?|pptx?|csv|png|jpe?g|gif|svg|zip|exe|sh'
                   r'|ya?ml|xml|log|ini|cfg|tex|bib)[,;:!?)]*$', re.I)
# a chunk whose Turkish letters were garbled by a wrong code page ("yanlýþ", "TÃ¼rkÃ§e")
_MOJIBAKE = re.compile('[þýðÞÝÐ]|[ÃÄÅ][\u0080-\u00bf\u0152\u0153\u0160\u0161\u0178\u017d\u017e\u0192\u02c6\u02dc'
                       '\u2013-\u203a\u20ac\u2122]')
# repair(): Turkish letters (and common punctuation) whose UTF-8 bytes were read as single Windows or Latin-1 letters.
# Windows leaves some bytes without a letter; those are seen as control characters, so a few entries come twice.
_UTF8_READ = {'Ã§': 'ç', 'ÄŸ': 'ğ', 'Ä\x9f': 'ğ', 'Ä±': 'ı', 'Ã¶': 'ö', 'ÅŸ': 'ş', 'Å\x9f': 'ş', 'Ã¼': 'ü',
              'Ã‡': 'Ç', 'Ã\x87': 'Ç', 'Äž': 'Ğ', 'Ä\x9e': 'Ğ', 'Ä°': 'İ', 'Ã–': 'Ö', 'Ã\x96': 'Ö', 'Åž': 'Ş', 'Å\x9e': 'Ş',
              'Ãœ': 'Ü', 'Ã\x9c': 'Ü', 'Ã¢': 'â', 'Ã®': 'î', 'Ã»': 'û', 'Ã‚': 'Â', 'Ã\x82': 'Â', 'ÃŽ': 'Î', 'Ã\x8e': 'Î',
              'Ã›': 'Û', 'Ã\x9b': 'Û', 'â€™': '’', 'â\x80\x99': '’', 'â€˜': '‘', 'â\x80\x98': '‘', 'â€œ': '“', 'â\x80\x9c': '“',
              'â€\x9d': '”', 'â\x80\x9d': '”', 'â€“': '–', 'â\x80\x93': '–', 'â€”': '—', 'â\x80\x94': '—',
              'â€¦': '…', 'â\x80¦': '…'}
_UTF8_READ_RE = re.compile('|'.join(_UTF8_READ))
# ... and the six letters that differ between the Turkish and the Western Windows code page
_WESTERN = {'ý': 'ı', 'þ': 'ş', 'ð': 'ğ', 'Ý': 'İ', 'Þ': 'Ş', 'Ð': 'Ğ'}
_WESTERN_T = str.maketrans(_WESTERN)
_LATIN_WORD = re.compile('[' + LETTERS + 'À-ÖØ-öø-ʯ]+')
# an unknown word that looks English ("overfitting", "dashboard") is left as typed
_ENGLISH_LOOK = re.compile(r'(?:ing|ings|tion|tions|ness|ment|ments|ship|ware)$')

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'harfiyen-data.json')


_FOLD_T = str.maketrans(FOLD)
_LOWER_T = str.maketrans(LOWER)
# every Turkish letter replaced by the plain letter of an English keyboard, case kept
_LOWER_LETTERS = frozenset('abcdefghijklmnopqrstuvwxyzçğıöşüâîû')
_CIRC_T = str.maketrans('âîû', 'aiu')
_PLAIN_T = str.maketrans('çğıöşüÇĞİÖŞÜâîûÂÎÛ', 'cgiosuCGIOSUaiuAIU')


def key_of(word):
    return word.translate(_FOLD_T)


def tr_lower(word):
    return word.translate(_LOWER_T)


def recase(src, form):
    """Give the lower-case form the capitalisation pattern of src (same length)."""
    return ''.join(UPCHAR.get(o, o) if s in UPPER else o for s, o in zip(src, form))


def last_vowel(form):
    for ch in reversed(form):
        if ch in VOWELS:
            return ch
    return '-'


def digit_class(num):
    """How a number ends when spoken: its last digit, or how many zeros it ends with."""
    z = len(num) - len(num.rstrip('0'))
    if z == 0:
        return num[-1]
    if z == 1:
        return (num[-2] if len(num) > 1 else '') + '0'
    return 'z' + str(min(z, 9))


def glued_stem(text, toks, i):
    """Token i written right after an apostrophe: ('word', None) if it hangs on the previous token,
    ('num', digit_class) if it hangs on a number, else None. A suffix written right after a closing quote
    ('"son arzu"su') also hangs on the word before the quote."""
    s = toks[i][0]
    if s >= 2 and text[s - 1] in QUOTE_ENDS and i > 0 and toks[i - 1][1] == s - 1:
        return ('word', None)
    if s < 2 or text[s - 1] not in APOS:
        return None
    if i > 0 and toks[i - 1][1] == s - 1:
        return ('word', None)
    j = s - 1
    while j > 0 and '0' <= text[j - 1] <= '9':
        j -= 1
    if j < s - 1:
        return ('num', digit_class(text[j:s - 1]))
    return None


def is_wrap(text, a, b, j):
    """Is the line end at j, in the gap text[a:b] between two words, only a wrapped line? Yes when nothing but spaces
    and perhaps a comma stand in the gap, the next line goes on in lower case and the line before is not short
    (a short one is rather an item of a list)."""
    return (b < len(text) and text[b] in _LOWER_LETTERS and _WRAP_GAP.match(text[a:b]) is not None
            and j - (text.rfind('\n', 0, j) + 1) >= WRAP_MIN)


def is_break(text, a, b):
    """Does a sentence end in text[a:b], the gap between two words? Yes at ! ? or a line end, and at a full stop
    that is followed by a space (closing quotes may stand in between) and does not follow a digit ("19. yuzyil").
    A line end inside a wrapped sentence (subtitles, e-mail) does not count: see is_wrap."""
    for j in range(a, b):
        c = text[j]
        if c == '!' or c == '?' or (c == '\n' and not is_wrap(text, a, b, j)):
            return True
        if c == '.' and not '0' <= text[j - 1] <= '9':
            k = j + 1
            while k < b and text[k] in CLOSERS:
                k += 1
            if k < b and text[k] in SPACES:
                return True
    return False


def sentences(text, toks):
    """Token ranges (first, end) of the sentences of a text."""
    out = []
    start = 0
    for i in range(1, len(toks) + 1):
        if i == len(toks) or is_break(text, toks[i - 1][1], toks[i][0]):
            out.append((start, i))
            start = i
    return out


def features(text, toks, keys, i, prev_form, lo, hi):
    """Context features of token i inside its sentence toks[lo:hi]; prev_form is the restored lower-case form of
    token i-1 (None at the start of the sentence). Nothing outside the sentence is looked at: the models are
    trained on single sentences."""
    s, e, w = toks[i]
    l1 = keys[i - 1] if i > lo else '^'
    r1 = keys[i + 1] if i + 1 < hi else '$'
    f = ['l:' + l1, 'r:' + r1, 'L:' + (keys[i - 2] if i - 2 >= lo else '^'), 'R:' + (keys[i + 2] if i + 2 < hi else '$'),
         'ls:' + l1[-3:], 'rs:' + r1[-3:]]
    # how the neighbours begin: Turkish words carry their meaning at the front ("ise git-", "su ic-")
    if len(l1) > 4:
        f.append('lp:' + l1[:4])
    if len(r1) > 4:
        f.append('rp:' + r1[:4])
    stem = glued_stem(text, toks, i)
    if stem is not None:
        if stem[0] == 'word':
            pw = toks[i - 1][2]
            if len(pw) > 1 and all(c in UPPER for c in pw):
                f.append('ac:' + FOLD.get(pw[-1], pw[-1]).upper())
                f.append('acv:' + (last_vowel(prev_form) if prev_form else '-'))
            else:
                f.append('a:' + (last_vowel(prev_form) if prev_form else '-'))
        else:
            f.append('d:' + stem[1])
    elif prev_form is not None:
        f.append('v:' + last_vowel(prev_form))
    if w[0] in UPPER:
        f.append('C:1')                 # typed with a capital
        if i > lo and stem is None:
            f.append('c:1')             # ... and not at the start: a name
    nxt = text[e:e + 1]
    if nxt and not nxt.isspace() and not nxt.isalpha():
        f.append('p:' + nxt)
    return f


def _fnv(data, h):
    for b in data:
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return h


def feat_hash(s):
    """32-bit hash of a feature string, computed over UTF-16 units so that JavaScript gets the same number."""
    h = 0x811C9DC5
    for ch in s:
        c = ord(ch)
        if c > 0xFFFF:
            c = 0xD800 + ((c - 0x10000) >> 10)
        h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
    return h ^ (h >> 16)


def unpack_words(packed):
    """Sorted word list stored front-coded: each entry = one character saying how many leading letters it
    shares with the previous word (code - 48), then the rest of the word."""
    out = []
    prev = ''
    for e in packed.split('\n'):
        if e:
            prev = prev[:ord(e[0]) - 48] + e[1:]
            out.append(prev)
    return out


class Bloom:
    """Set of known words in a few hundred kB (answers "maybe known" / "certainly not known")."""
    def __init__(self, m, k, bits):
        self.m, self.k, self.bits = m, k, bits

    @staticmethod
    def positions(key, m, k):
        data = key.encode('utf-8')
        h1 = _fnv(data, 0x811C9DC5)
        h2 = _fnv(data, 0x01234567) | 1
        return [(h1 + i * h2) % m for i in range(k)]

    def __contains__(self, key):
        bits = self.bits
        for p in self.positions(key, self.m, self.k):
            if not bits[p >> 3] & (1 << (p & 7)):
                return False
        return True


class Patterns:
    """Deniz Yüret's pattern table (decision list over a 10-character window), applied to one word."""
    def __init__(self, table):
        self.table = table

    def word(self, key):
        """key: lower-case ASCII word -> lower-case Turkish form, as if the word stood between spaces."""
        out = list(key)
        n = len(key)
        for i in range(n):
            tbl = self.table.get(key[i])
            if tbl is None:
                continue
            left = ''.join(_PAT_LEFT.get(c, c) for c in out[max(0, i - 10):i]).rjust(10)
            rest = key[i + 1:i + 11]
            s = left + 'X' + rest + (' ' if len(rest) < 10 else '')
            rank = 2 * len(tbl)
            ls = len(s)
            for start in range(11):
                for end in range(11, ls + 1):
                    r = tbl.get(s[start:end])
                    if r and abs(r) < abs(rank):
                        rank = r
            if rank > 0:
                out[i] = _TOGGLE[key[i]]
        return ''.join(out)


# ---- tidy: de/da and the apostrophe
_TIDY_TOKEN = re.compile('[' + LETTERS + "]+(?:['’][" + LETTERS + r']+)?|[.!?,;:…"”“()\n]|[0-9]+')
_TIDY_PARTICLES = ('de', 'da', 'te', 'ta')
_TIDY_HARD = 'fstkçşhp'
_TIDY_ENDS = '.!?…\n'
_TIDY_SUFFIXES = ('nin nın nun nün in ın un ün da de ta te dan den tan ten nda nde ndan nden a e ya ye na ne ı i u ü yı yi yu yü '
                  'nı ni nu nü la le yla yle daki deki taki teki ndaki ndeki dır dir dur dür tır tir tur tür').split(' ')
# Scores are sums of weights, 16 = one unit of log odds. Below the first limit nothing changes, between the two the change is marked;
# between TIDY_ASK and TIDY_SPLIT the word stays ("oda") and is marked, the other spelling being offered ("o da").
TIDY_ASK, TIDY_SPLIT, TIDY_SPLIT_SURE, TIDY_JOIN, TIDY_JOIN_SURE = -8, 16, 64, 80, 112
_NARROW = {'a': 'ı', 'ı': 'ı', 'e': 'i', 'i': 'i', 'o': 'u', 'u': 'u', 'ö': 'ü', 'ü': 'ü'}
_CAPS_SUFFIX = re.compile('([A-ZÇĞİÖŞÜ]{2,})([a-zçğıöşü]+)')


def tidy_tokens(text):
    """[start, end, text, lower case without circumflex, is a word]; a line end inside a wrapped sentence is no token"""
    out = []
    for m in _TIDY_TOKEN.finditer(text):
        t, s = m.group(), m.start()
        if t == '\n':
            q = s + 1
            while q < len(text) and text[q] in ' \t\r':
                q += 1
            if out and is_wrap(text, out[-1][1] if out[-1][4] else out[-1][0], q, s):
                continue
        out.append((s, s + len(t), t, tr_lower(t).translate(_CIRC_T), t[0] in UPCHAR or t[0] in UPPER))
    return out


def tidy_features(toks, i, stem, d, nxt):
    """Features of "stem + d" (d: de da te ta) standing at token i; nxt: index of the token after it. Nothing beyond
    the end of the sentence is looked at. tools/train_tidy.js trains with the JavaScript twin of this function."""
    p1 = p2 = n1 = n2 = '^'
    if i > 0 and toks[i - 1][3] not in _TIDY_ENDS:
        p1 = toks[i - 1][3]
        if i > 1 and toks[i - 2][3] not in _TIDY_ENDS:
            p2 = toks[i - 2][3]
    if nxt < len(toks):
        n1 = toks[nxt][3]
        if n1 not in _TIDY_ENDS and nxt + 1 < len(toks):
            n2 = toks[nxt + 1][3]
        if n1 == '\n':
            n1 = '^'
        if n2 == '\n':
            n2 = '^'
    harm = '1' if (last_vowel(stem) in 'aıou') == (d[1] == 'a') else '0'
    k = harm + d[0] + ('1' if stem[-1] in _TIDY_HARD else '0')
    e2, e3 = stem[-2:], stem[-3:]
    c = str((1 if toks[i][2][0] in UPPER else 0) + (0 if p1 == '^' else 2))
    return ['b', 'k' + k, 's' + stem, '3' + e3, '2' + e2, '4' + stem[-4:], 'l' + str(min(len(stem), 9)), 'n' + n1, 'm' + n1[:4],
            'o' + n1[-3:], 'N' + n2, 'O' + n2[-3:], 'p' + p1, 'q' + p1[-3:], 'P' + p2, 'c' + c + harm,
            'A' + stem + '|' + n1, 'B' + stem + '|' + p1, 'C' + e3 + '|' + n1[-3:], 'D' + e3 + '|' + n1, 'E' + e3 + '|' + p1[-3:],
            'F' + p1 + '|' + n1, 'G' + e2 + k + n1[-2:], 'I' + stem + '|' + n2[-3:], 'J' + stem + '|' + p1[-2:]]


def suffix_fits(name, suffix):
    """Can this suffix follow this name (both lower case)? Vowel harmony, buffer letters, d/t; names in -l go their
    own way (Kemal'e, Kemal'in)."""
    if suffix not in _TIDY_SUFFIXES:
        return False
    v, c = last_vowel(name), name[-1]
    sv = next(x for x in suffix if x in VOWELS)
    if v != '-' and c != 'l':
        if (v in 'aıou') != (sv in 'aıou'):
            return False
        if sv in 'ıiuü' and _NARROW[v] != sv:
            return False
    if c in VOWELS:
        if suffix[0] in VOWELS:
            return False
    elif suffix[0] == 'y' or (suffix[0] == 'n' and suffix[1:2] != 'd'):
        return False
    if suffix[0] in 'dt':
        return (c in _TIDY_HARD) == (suffix[0] == 't')
    return True


# byte -> character in the Turkish Windows code page; unassigned bytes become control characters, as browsers do it
_CP1254 = [bytes([_b]).decode('cp1254', 'ignore') or chr(_b) for _b in range(256)]


def decode_bytes(data):
    """The text of a file of unknown encoding: by its byte order mark, else UTF-8, else Turkish Windows (1254)."""
    if data[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return data[2:].decode('utf-16-le' if data[:1] == b'\xff' else 'utf-16-be', 'replace')
    if data[:3] == b'\xef\xbb\xbf':
        data = data[3:]
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError:
        return ''.join(_CP1254[b] for b in data)


class Harfiyen:
    def __init__(self, data=None):
        if data is None:
            with open(DATA_FILE, encoding='utf-8') as f:
                data = json.load(f)
        self.version = data['version']
        self.patterns = Patterns(data['patterns'])
        self.exceptions = {key_of(f): f for f in unpack_words(data['exceptions'])}
        # context choosers: forms + bias per key, weights packed in one byte string and decoded on first use
        self.blob = base64.b64decode(data['ctx_w'])
        self.ctx = {}
        meta = data['ctx_meta']
        p = off = 0
        for entry in data['ctx_forms'].split('\n'):
            forms = entry.split(' ')
            n = len(forms)
            self.ctx[key_of(forms[0])] = [forms, meta[p:p + n], meta[p + n], off, meta[p + n + 1], None]
            off += meta[p + n + 1]
            p += n + 2
        # opt-in circumflex mode: plain lower-case form -> form with â î û
        self.circ = {f.translate(_CIRC_T): f for f in unpack_words(data.get('circ', ''))}
        self.circ_ask = {f.translate(_CIRC_T): f for f in unpack_words(data.get('circ_ask', ''))}
        # opt-in tidy step (de/da, apostrophe): see tidy()
        td = data.get('tidy')
        self.tidy_weights = base64.b64decode(td['w']) if td else None
        self.tidy_names = frozenset(unpack_words(td['names'])) if td else frozenset()
        self.tidy_not = frozenset(unpack_words(td['not'])) if td else frozenset()
        b = data['bloom']
        self.known = Bloom(b['m'], b['k'], base64.b64decode(b['bits']))
        self.unsure_margin = data['unsure_margin']     # raise it (e.g. double) to mark more words ("strict")
        self.doubt_margin = data['unsure_margin'] // 4   # below this a context choice is close to a coin flip
        self.user = {}
        self._cache = {}

    # ---- personal dictionary
    def add_words(self, words):
        """Words that must always come out this way (names, jargon), e.g. ["Işık", "asma", "su"]."""
        for w in words:
            w = w.strip()
            if w:
                self.user[key_of(w)] = tr_lower(w)

    # ---- pieces
    @staticmethod
    def _segments(toks, keys, sents):
        """Per token, what kind of sentence it stands in: 0 = typed without Turkish letters (restore it),
        1 = evidently typed with Turkish letters already (only repair spellings that cannot be right),
        2 = not Turkish (leave it)."""
        flags = [0] * len(toks)
        for start, end in sents:
            n = end - start
            t = sum(1 for j in range(start, end) if any(c in TR_CHARS for c in toks[j][2]))
            f = sum(1 for j in range(start, end) if keys[j] in ENGLISH)
            g = sum(1 for j in range(start, end) if keys[j] in ENGLISH_TOO)
            kind = 2 if (f >= 3 and f * 4 >= n) or (f >= 1 and n >= 2 and f + g == n) else 1 if (t >= 1 and t * 6 >= n) else 0
            if kind:
                for j in range(start, end):
                    flags[j] = kind
        return flags

    @staticmethod
    def _skip_spans(text):
        """Web addresses and e-mail addresses are left alone (kind 0); in dotted abbreviations (kind 1) only
        capital initials are looked at."""
        out = []
        for m in _CHUNK.finditer(text):
            c = m.group()
            low = c.lower()
            cut = c.find('](')
            if cut > 0 and '://' not in c[:cut]:       # markdown link: the address is left alone, its text is not
                out.append((m.start() + cut + 1, m.end(), 0))
            elif '@' in c or '://' in c or low.startswith('www.') or _DOMAIN.match(c) or _FILE.search(c) or _MOJIBAKE.search(c):
                out.append((m.start(), m.end(), 0))
            elif _DOTTED.match(c):
                out.append((m.start(), m.end(), 1))
        extra = [(m.start(), m.end(), 0) for m in _STRUCTURE.finditer(text)]
        if not extra:
            return out
        merged = []
        for sp in sorted(out + extra):
            if merged and sp[0] < merged[-1][1]:
                last = merged[-1]
                merged[-1] = (last[0], max(last[1], sp[1]), 0)
            else:
                merged.append(sp)
        return merged

    def _weights(self, e):
        """Decode one key's weights: (hash delta as varint, then one signed byte per form; a single byte when
        there are two forms, the second being its negative)."""
        n = len(e[0])
        blob = self.blob
        pos, end = e[3], e[3] + e[4]
        w = {}
        h = 0
        while pos < end:
            d = shift = 0
            while True:
                b = blob[pos]
                pos += 1
                d |= (b & 127) << shift
                shift += 7
                if b < 128:
                    break
            h += d
            if n == 2:
                v = blob[pos]
                pos += 1
                if v > 127:
                    v -= 256
                w[h] = (v, -v)
            else:
                vec = []
                for j in range(n):
                    v = blob[pos + j]
                    vec.append(v - 256 if v > 127 else v)
                pos += n
                w[h] = vec
        e[5] = w
        return w

    def _choose(self, key, feats):
        e = self.ctx[key]
        forms, bias = e[0], e[1]
        w = e[5] if e[5] is not None else self._weights(e)
        mask = (1 << e[2]) - 1
        n = len(forms)
        sc = list(bias)
        for ft in feats:
            v = w.get(feat_hash(ft) & mask)
            if v is not None:
                for j in range(n):
                    sc[j] += v[j]
        best = 0
        for j in range(1, n):
            if sc[j] > sc[best]:
                best = j
        second = -1
        for j in range(n):
            if j != best and (second < 0 or sc[j] > sc[second]):
                second = j
        return best, sc[best] - sc[second]

    def _pattern(self, key):
        r = self._cache.get(key)
        if r is None:
            if len(self._cache) > 50000:
                self._cache.clear()
            r = self._cache[key] = self.patterns.word(key)
        return r

    # ---- garbled letters
    def _is_spelling(self, low):
        """Is this lower-case form a spelling the data knows for its key?"""
        key = key_of(low)
        if key in self.ctx:
            return low in self.ctx[key][0]
        if key in self.exceptions:
            return self.exceptions[key] == low
        return key in self.known and self._pattern(key) == low

    def repair(self, text):
        """Put back Turkish letters garbled by a wrong code page ("yanlýþ", "TÃ¼rkÃ§e"). Returns (text, number of
        characters repaired). A step of its own, before analyze: it can change the length of the text.
        ý þ ð are real letters in Icelandic or Czech, so they are only replaced when at least half of the different
        words that contain them become known Turkish words; every word with another foreign letter (é, á, æ, č...)
        speaks against it with the weight of three. A word with other foreign letters is never touched."""
        count = 0
        if _UTF8_READ_RE.search(text):
            text, count = _UTF8_READ_RE.subn(lambda m: _UTF8_READ[m.group()], text)
        spots = []
        good = total = 0
        seen = set()
        for m in _LATIN_WORD.finditer(text):
            w = m.group()
            new = w.translate(_WESTERN_T)
            turkish = WORD.fullmatch(new) is not None
            if len(w) > 1 and w not in seen:
                seen.add(w)
                if new == w:
                    total += 0 if turkish else 3
                else:
                    total += 1
                    if turkish and self._is_spelling(tr_lower(new)):
                        good += 1
            if turkish and new != w:
                spots.append((m.start(), m.end(), new))
        if good == 0 or good * 2 < total:
            return text, count
        out = list(text)
        for s, e, new in spots:
            count += sum(1 for a, b in zip(text[s:e], new) if a != b)
            out[s:e] = new
        return ''.join(out), count

    def _spoken(self, key):
        """The form of an everyday verb spelling ("sikiliyom" -> "sıkılıyom"), or None when it is not one."""
        for end, written in _SPOKEN:
            if len(key) > len(end) + 1 and key.endswith(end):
                stem = key[:-len(end)]
                tries = [stem]
                if end[0] == 'c' and stem[-1] in 'iu':        # "yapicam": yapacağım with a vowel of its own
                    tries.append(stem[:-1])
                for st in tries:
                    full = st + written
                    if full in self.ctx:
                        continue
                    if full in self.exceptions:
                        f = self.exceptions[full]
                    elif full in self.known:
                        f = self._pattern(full)
                    else:
                        continue
                    f = f[:len(st)]
                    if st != stem:
                        f += _NARROW.get(last_vowel(f), stem[-1])
                        if key_of(f) != stem:
                            continue
                    return f + end
                return None
        return None

    # ---- main
    def analyze(self, text, force=False, circumflex=False):
        """Returns (restored_text, words). words: one dict per changed or unsure word:
        start, end, original, restored, unsure (bool), level (0 = not marked, 1 = worth a look, 2 = close to a
        coin flip), alternatives (other spellings, lower-case)."""
        # a word broken at a line end ("duzel-\ntilmis", as in text copied from a PDF) is restored as one word
        cut = [j for j in range(1, len(text) - 2) if text[j] == '-' and text[j + 1] == '\n'
               and text[j - 1] in _LOWER_LETTERS and text[j + 2] in _LOWER_LETTERS]
        if not cut:
            return self._analyze(text, force, circumflex)
        pos = []
        prev = 0
        for j in cut:
            pos.extend(range(prev, j))
            prev = j + 2
        pos.extend(range(prev, len(text)))
        joined, jw = self._analyze(''.join(text[p] for p in pos), force, circumflex)
        out = list(text)
        for j, ch in enumerate(joined):
            out[pos[j]] = ch
        words = []
        for x in jw:
            s, e = pos[x['start']], pos[x['end'] - 1] + 1
            inner = pos[x['start']:x['end']]
            alts = []
            for a in x['alternatives']:
                k = 0
                b = []
                for p in range(s, e):
                    if inner[k] == p:
                        b.append(a[k])
                        k += 1
                    else:
                        b.append(text[p])
                alts.append(''.join(b))
            words.append(dict(x, start=s, end=e, original=text[s:e], restored=''.join(out[s:e]), alternatives=alts))
        return ''.join(out), words

    def _analyze(self, text, force, circumflex):
        toks = [(m.start(), m.end(), m.group()) for m in WORD.finditer(text)]
        keys = [key_of(w) for _, _, w in toks]
        sents = sentences(text, toks)
        seg = [0] * len(toks) if force else self._segments(toks, keys, sents)
        lo_of = [0] * len(toks)
        hi_of = [0] * len(toks)
        for a, b in sents:
            for j in range(a, b):
                lo_of[j] = a
                hi_of[j] = b
        skips = self._skip_spans(text)
        plain = []                      # tokens that are Turkish words (not skipped, not foreign)
        si = 0
        out = list(text)
        words = []
        prev_form = None
        ntext = len(text)
        for i, (s, e, w) in enumerate(toks):
            key = keys[i]
            form = None
            unsure = False
            level = 1
            alts = []
            while si < len(skips) and skips[si][1] <= s:
                si += 1
            skipped = si < len(skips) and skips[si][0] <= s
            dotted = skipped and skips[si][2] == 1 and seg[i] == 0 and not force
            foreign = (s > 0 and text[s - 1].isalpha()) or (e < ntext and text[e].isalpha())
            if not (skipped or foreign or seg[i] == 2):
                plain.append(i)
            if dotted:
                # a capital initial inside "A.S." or "S.U.K." may stand for Ç İ Ö Ş Ü: marked for a look;
                # the two abbreviations of _DOTTED_TR are restored (still marked: they can be a person's initials)
                if w in INITIALS:
                    a, b = skips[si][0], skips[si][1]
                    core_ = text[a:b].rstrip('.,;:!?)')
                    fix = _DOTTED_TR.get(core_)
                    form = tr_lower(fix[s - a]) if fix else tr_lower(w)
                    unsure = True
                    level = 2
                    alts = [key if form != key else _TOGGLE[key]]
            elif (skipped or foreign or seg[i] == 2 or any(c in TR_CHARS for c in w) or not any(c in AMBIGUOUS for c in key)
                    or any(c in FOREIGN_LETTERS for c in key)):
                pass
            elif key in self.user:
                form = self.user[key]
            elif seg[i] == 1:
                # sentence already has Turkish letters: touch a word only if its plain spelling is not a word at all
                # (names are left alone: a capitalised word that looks wrong is usually foreign)
                if len(w) > 1 and w[0] not in UPPER and key not in self.ctx:
                    if key in self.exceptions:
                        form = self.exceptions[key]
                    elif key in self.known:
                        form = self._pattern(key)
            elif len(w) == 1 and glued_stem(text, toks, i) is None:
                # a single letter stays as typed; a capital initial ("S." may stand for "Ş.") is marked for a look
                if w in INITIALS and e < ntext and text[e] == '.':
                    form = tr_lower(w)
                    unsure = True
                    level = 2
                    alts = [_TOGGLE[key] if form == key else key]
            elif key in self.ctx:
                forms = self.ctx[key][0]
                lo = lo_of[i]
                best, margin = self._choose(key, features(text, toks, keys, i, prev_form if i > lo else None, lo, hi_of[i]))
                form = forms[best]
                unsure = margin < self.unsure_margin
                if margin < self.doubt_margin:
                    level = 2
                alts = [f for j, f in enumerate(forms) if j != best]
            elif key in self.exceptions:
                form = self.exceptions[key]
            else:
                known = key in self.known
                spoken = None if known else self._spoken(key)
                if spoken is not None and not all(c in UPPER for c in w):
                    form = spoken
                elif not known and len(w) > 1 and all(c in UPPER for c in w):
                    pass                      # unknown word in capitals: an abbreviation or a code, leave it
                elif not known and _ENGLISH_LOOK.search(key):
                    pass                      # unknown word that looks English: leave it
                else:
                    form = self._pattern(key)
                    if not known:
                        unsure = True
                        if form != key:
                            alts = [key]
            if form is not None and len(form) == e - s:
                new = recase(w, form)
                if new != w or unsure:
                    words.append({'start': s, 'end': e, 'original': w, 'restored': new, 'unsure': unsure,
                                  'level': level if unsure else 0, 'alternatives': alts})
                out[s:e] = new
                prev_form = form
            else:
                prev_form = tr_lower(w)
        if not force:
            words = self._partial(text, out, words)
        if circumflex:
            words = self._circumflex(toks, plain, out, words)
        return ''.join(out), words

    def _circumflex(self, toks, plain, out, words):
        """Opt-in: write â î û where careful writers do (hâlâ, kâğıt, askerî); where the plain spelling is also
        a different word (hala, kar) the circumflex form is only offered as an alternative."""
        by_start = {x['start']: x for x in words}
        for i in plain:
            s, e, w = toks[i]
            cur = ''.join(out[s:e])
            low = tr_lower(cur)
            f = self.circ.get(low)
            ask = self.circ_ask.get(low) if f is None else None
            if f is None and ask is None:
                continue
            x = by_start.get(s)
            if x is None:
                x = by_start[s] = {'start': s, 'end': e, 'original': w, 'restored': cur, 'unsure': False, 'level': 0,
                                   'alternatives': []}
            if f is not None:
                new = recase(cur, f)
                out[s:e] = new
                x['restored'] = new
                x['alternatives'] = [a for a in x['alternatives'] if a != f] + ([] if low in x['alternatives'] else [low])
            else:
                x['unsure'] = True
                x['level'] = max(x['level'], 1)
                if ask not in x['alternatives']:
                    x['alternatives'] = x['alternatives'] + [ask]
        return [by_start[k] for k in sorted(by_start)]

    def _partial(self, text, out, words):
        """Text typed on a keyboard that lacks some Turkish letters (a German keyboard has ö ü but no ç ğ ı ş):
        restore the text as if typed in plain letters, and where that changes a letter whose Turkish twin the
        writer never typed anywhere, take the change; every letter the writer did type stays as typed."""
        folded = text.translate(_PLAIN_T)
        if folded == text:
            return words
        _, cand = self.analyze(folded)
        want = set()
        for x in cand:
            if not x['unsure']:
                s, r = x['start'], x['restored']
                for k in range(len(r)):
                    if r[k] != text[s + k] and text[s + k] == folded[s + k]:
                        want.add(_TOGGLE[FOLD[r[k]]])
        missing = {c for c in want if not any(t in text for t in _KEYS_OF[c])}
        if not missing:
            return words
        by_start = {x['start']: x for x in words}
        for x in cand:
            s, e, r = x['start'], x['end'], x['restored']
            free = [text[k] == folded[k] and _TOGGLE.get(FOLD.get(text[k], text[k])) in missing for k in range(s, e)]
            cur = out[s:e]
            new = [r[k] if free[k] else cur[k] for k in range(e - s)]
            if new == cur:
                continue
            out[s:e] = new
            new = ''.join(new)
            low = tr_lower(new)
            alts = []
            for a in x['alternatives']:
                m = ''.join(a[k] if free[k] else low[k] for k in range(e - s))
                if m != low and m not in alts:
                    alts.append(m)
            by_start[s] = {'start': s, 'end': e, 'original': text[s:e], 'restored': new, 'unsure': x['unsure'],
                           'level': x['level'], 'alternatives': alts}
        return [by_start[k] for k in sorted(by_start)]

    def restore(self, text, force=False, circumflex=False):
        return self.analyze(text, force, circumflex)[0]

    # ---- tidy
    def tidy(self, text):
        """Opt-in, after analyze: what a fast typist leaves out. Puts the separate word de/da apart ("bende geldim" ->
        "ben de geldim"), joins the suffix ("ev de kaldim" -> "evde"), writes the apostrophe after a name ("Ankarada" ->
        "Ankara'da"). Expects text whose Turkish letters are right. Returns (text, words); words as in analyze, start
        and end being positions in the given text, but "restored" can be longer or shorter than the original. Where the
        sentence does not decide, nothing changes."""
        words = []
        if not self.tidy_weights:
            return text, words
        toks = tidy_tokens(text)
        skips = self._skip_spans(text)
        wt = [(m.start(), m.end(), m.group()) for m in WORD.finditer(text)]
        seg = self._segments(wt, [key_of(t[2]) for t in wt], sentences(text, wt))
        english = {t[0] for t, g in zip(wt, seg) if g == 2}
        si = 0
        i = -1
        while i + 1 < len(toks):
            i += 1
            s, e, w, lw, is_word = toks[i]
            while si < len(skips) and skips[si][1] <= s:
                si += 1
            if (not is_word or s in english or (si < len(skips) and skips[si][0] < e) or any(c in APOS for c in w)
                    or any(c in FOREIGN_LETTERS for c in key_of(w)) or (s > 0 and text[s - 1].isalpha())
                    or (e < len(text) and text[e].isalpha()) or key_of(w) in self.user):
                continue
            nx = toks[i + 1] if i + 1 < len(toks) else None
            r = None
            unsure = False
            alts = []
            end = e
            if (nx and text[e:nx[0]] == ' ' and nx[3] in _TIDY_PARTICLES and len(w) > 1 and lw not in _TIDY_PARTICLES
                    and text[nx[1]:nx[1] + 1] not in ('-', "'", '’')):
                # "ev de", "kitap ta"
                hard = lw[-1] in _TIDY_HARD
                odd = nx[3][0] == 't'
                if odd and not hard:
                    continue
                z = self._tidy_score(toks, i, lw, 'd' + nx[3][1], i + 2)
                upper = nx[2] != nx[3]
                d = last_vowel(lw)
                back = nx[3][1] == 'a' if d == '-' else d in 'aıou'
                suffix = ('t' if hard else 'd') + ('a' if back else 'e')
                apart = w + ' ' + (nx[2].replace('T', 'D') if upper else 'd' + nx[2][1])
                glued = w + ("'" if w in self.tidy_names else '') + (suffix.upper() if upper else suffix)
                strange = (w[0] in UPPER and not all(c in UPPER for c in w) and w not in self.tidy_names and i > 0
                           and toks[i - 1][3] not in _TIDY_ENDS)      # a name not in the list
                if z < -TIDY_JOIN and not strange:
                    if w in self.tidy_names:          # "Selin de orada": a name keeps what was typed
                        r = text[s:nx[1]]
                        unsure = True
                        alts = [glued]
                    else:
                        r = glued
                        unsure = z > -TIDY_JOIN_SURE
                        alts = [apart]
                elif odd and z > TIDY_SPLIT:
                    r = apart
                    unsure = z < TIDY_SPLIT_SURE
                    alts = [glued]
                end = nx[1]
                i += 1
            else:
                cut = self._name_cut(w)
                named = w[:cut] + "'" + w[cut:]
                if len(w) > 2 and lw[-2:] in _TIDY_PARTICLES:
                    z = self._tidy_score(toks, i, lw[:-2], lw[-2:], i + 1)
                    sep = w[:-2] + ' ' + {'T': 'D', 't': 'd'}.get(w[-2], w[-2]) + w[-1]
                    if cut == len(w) - 2:
                        r = sep if z > 0 else named
                        alts = [named if z > 0 else sep]
                        unsure = abs(z) < TIDY_SPLIT_SURE
                    elif cut > 0:
                        r = named
                    elif z > TIDY_SPLIT:
                        r = sep
                        unsure = z < TIDY_SPLIT_SURE
                        alts = [w]
                    elif z > TIDY_ASK:
                        r = w
                        unsure = True
                        alts = [sep]
                elif cut > 0:
                    r = named
            if r is not None:
                words.append({'start': s, 'end': end, 'original': text[s:end], 'restored': r, 'unsure': unsure,
                              'level': 1 if unsure else 0, 'alternatives': alts})
        out = []
        pos = 0
        for x in words:
            out.append(text[pos:x['start']])
            out.append(x['restored'])
            pos = x['end']
        return ''.join(out) + text[pos:], words

    def _tidy_score(self, toks, i, stem, d, nxt):
        """> 0: the particle "de" (also, too); < 0: the suffix "-de" (in, at)"""
        w = self.tidy_weights
        z = 0
        for f in tidy_features(toks, i, stem, d, nxt):
            v = w[feat_hash(f) & (len(w) - 1)]
            z += v - 256 if v > 127 else v
        return z

    def _name_cut(self, w):
        """Where the apostrophe of a name belongs ("Ankarada" -> 6), or 0"""
        m = _CAPS_SUFFIX.fullmatch(w)
        if m:
            return len(m.group(1)) if m.group(2) in _TIDY_SUFFIXES else 0         # "TBMMnin"
        if w[0] not in UPPER or w in self.tidy_not:
            return 0
        for n in range(len(w) - 1, 1, -1):
            if w[:n] in self.tidy_names and suffix_fits(tr_lower(w[:n]), w[n:]):
                return n
        return 0
