"""Python side of the shared examples.  Run: python3 tests/test_vectors.py"""
import json, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'python'))
from harfiyen.core import Harfiyen, Patterns, decode_bytes, key_of


class Vectors(unittest.TestCase):
    def test_vectors(self):
        with open(os.path.join(ROOT, 'spec', 'vectors.json'), encoding='utf-8') as f:
            vec = json.load(f)['vectors']
        self.assertGreater(len(vec), 20)
        base = Harfiyen()
        for v in vec:
            h = base
            if v.get('words'):
                h = Harfiyen(); h.add_words(v['words'])
            t = h.repair(v['in'])[0] if v.get('repair') else v['in']
            t = h.restore(t, v.get('force', False), v.get('circumflex', False))
            self.assertEqual(h.tidy(t)[0] if v.get('tidy') else t, v['out'], v['in'])

    def test_length_and_positions(self):
        h = Harfiyen()
        t = "Su kitabi bana ver, cunku 2024'un sonu geldi."
        out, words = h.analyze(t)
        self.assertEqual(len(out), len(t))
        for w in words:
            self.assertEqual(t[w['start']:w['end']], w['original'])
            self.assertEqual(out[w['start']:w['end']], w['restored'])
            self.assertEqual(key_of(w['restored']), key_of(w['original']))

    def test_unsure_is_reported(self):
        out, words = Harfiyen().analyze('Dedem gecen yil oldu.')
        self.assertTrue(any(w['unsure'] and 'oldu' in [w['restored']] + w['alternatives'] for w in words))

    def test_decode_bytes(self):
        t = 'Işık, ağaç; ŞÖYLE İyi.'
        for enc in ('utf-8', 'utf-8-sig', 'utf-16', 'cp1254'):
            self.assertEqual(decode_bytes(t.encode(enc)), t, enc)


if __name__ == '__main__':
    unittest.main()
