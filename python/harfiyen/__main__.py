"""Command line: python -m harfiyen [--force] [--mark] [--circumflex] [--repair] [--tidy] [--words FILE] [text ...]   (reads standard input when no text is given)"""
import argparse
import sys

from .core import Harfiyen, decode_bytes


def main(argv=None):
    ap = argparse.ArgumentParser(prog='harfiyen', description='Turkish diacritics restoration: "cok guzel" -> "çok güzel"')
    ap.add_argument('text', nargs='*', help='text to restore (default: read standard input)')
    ap.add_argument('--force', action='store_true', help='also restore sentences that already contain Turkish letters')
    ap.add_argument('--mark', action='store_true', help='put a ? after every word the tool is unsure about')
    ap.add_argument('--circumflex', action='store_true', help='write â î û where careful writers do (hâlâ, kâğıt, askerî)')
    ap.add_argument('--repair', action='store_true', help='first repair letters garbled by a wrong code page (yanlýþ); '
                    'standard input may be UTF-8, UTF-16 or Turkish Windows')
    ap.add_argument('--tidy', action='store_true', help="also write de/da apart or joined and the apostrophe after names "
                    "(bende geldim -> ben de geldim, Ankarada -> Ankara'da)")
    ap.add_argument('--words', metavar='FILE', help='personal dictionary: one word per line, always written that way')
    a = ap.parse_args(argv)
    h = Harfiyen()
    if a.words:
        with open(a.words, encoding='utf-8') as f:
            h.add_words(f.read().split('\n'))

    def do(t):
        out, words = h.analyze(t, a.force, a.circumflex)
        if a.mark:
            for w in reversed(words):
                if w['unsure']:
                    out = out[:w['end']] + '?' + out[w['end']:]
        return h.tidy(out)[0] if a.tidy else out

    if a.text:
        t = ' '.join(a.text)
        print(do(h.repair(t)[0] if a.repair else t))
    elif a.repair:
        sys.stdout.buffer.write(do(h.repair(decode_bytes(sys.stdin.buffer.read()))[0]).encode('utf-8', 'replace'))
    else:
        for line in sys.stdin:
            sys.stdout.write(do(line))


if __name__ == '__main__':
    main()
