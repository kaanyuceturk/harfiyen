"""Prove the Python and JavaScript ports give identical output on many generated inputs.
Usage: python3 -I tests/agreement.py <workdir> [n=30000]     (needs node; corpora from <workdir>, see bench/README.md)
Inputs: dev sentences stripped of diacritics, the same sentences untouched, half-stripped, upper-cased,
sentences with web addresses / numbers / odd punctuation mixed in, and sentences typed on keyboards that lack
some Turkish letters."""
import json, os, random, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools')); sys.path.insert(0, os.path.join(ROOT, 'python'))
from common import ud, tatoeba_split, news_split, asciify
from harfiyen.core import Harfiyen

W = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 30000
rng = random.Random(3)
GERMAN = str.maketrans('çğışÇĞİŞ', 'cgisCGIS')     # a keyboard with ö ü but no ç ğ ı ş
NO_DOTLESS = str.maketrans('ıİ', 'iI')
_, td, _ = tatoeba_split(W); _, nd = news_split(W)
src = list(ud(W, ['boun-dev', 'imst-dev'])) + td + nd
rng.shuffle(src)
extras = [' www.ornek.com.tr ', ' ali@ornek.com ', " 2024'un ", " ABD'nin ", ' T.C. ', ' (cok) ', ' "isik" ', ' "son arzu"su ', ' «kitap»tan ',
          ' \\cite{yuret2010} ', ' \\textbf{cok} ', ' <a href="/iletisim">Iletisim</a> ', ' &nbsp; ', ' #gununsozu ', ' `git push` ',
          ' config.json ', ' C:\\Users\\isim\\dosya.txt ', ' yanlýþ ', ' TÃ¼rkÃ§e ', ' overfitting ', ' gidiyom ', ' yapicam ', ' sikiliyom ', ' napiyosun ', ' duzel-\ntilmis ', '\n', ' 😀 ', ' [buraya tikla](https://ornek.com/isik) ', '. Is this ok? ', '\r\n', ',\n', ' café ', ' ISIK ', " 5'i "]
inputs = []
for i, s in enumerate(src[:N]):
    m = i % 8
    if m == 0: t = asciify(s)
    elif m == 1: t = s
    elif m == 2: t = ' '.join(asciify(w) if rng.random() < 0.5 else w for w in s.split(' '))
    elif m == 3: t = asciify(s).upper()
    elif m == 4:
        ws = asciify(s).split(' '); ws.insert(rng.randrange(len(ws) + 1), rng.choice(extras).strip() or '\n'); t = ' '.join(ws)
    elif m == 5 and i % 16 < 8:      # wrapped lines of changing length
        ws = asciify(s).split(' ')
        for k in range(rng.randrange(1, 6), len(ws), 5): ws[k - 1] += '\n'
        t = ' '.join(ws).replace('\n ', '\n')
    elif m == 5: t = asciify(s) + ' ' + asciify(src[(i * 7) % len(src)])
    elif m == 6: t = s.translate(GERMAN)
    else: t = s.translate(NO_DOTLESS)
    inputs.append(t)
h = Harfiyen()
flags = [i % 4 == 1 for i in range(len(inputs))]     # a quarter of the inputs also in circumflex mode
py = []
for t, c in zip(inputs, flags):
    o, words = h.analyze(t, False, c)
    py.append([o, [[x['start'], x['end'], x['restored'], x['unsure'], x['level'], x['alternatives']] for x in words]])
with tempfile.TemporaryDirectory() as d:
    with open(d + '/in.json', 'w', encoding='utf-8') as f:
        json.dump([[t, c] for t, c in zip(inputs, flags)], f, ensure_ascii=False)
    js = '''const h=require(process.argv[2]);const fs=require('fs');const inp=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
fs.writeFileSync(process.argv[4],JSON.stringify(inp.map(([t,c])=>{const r=h.analyze(t,false,c);return [r.text,r.words.map(x=>[x.start,x.end,x.restored,x.unsure,x.level,x.alternatives])];})));'''
    with open(d + '/run.js', 'w') as f:
        f.write(js)
    subprocess.run(['node', d + '/run.js', os.path.join(ROOT, 'js', 'harfiyen.js'), d + '/in.json', d + '/out.json'], check=True)
    with open(d + '/out.json', encoding='utf-8') as f:
        jsout = json.load(f)
# JavaScript counts positions in UTF-16 units; inputs with characters outside the basic plane are compared on text only
diff_text = [i for i in range(len(inputs)) if py[i][0] != jsout[i][0]]
bmp = [i for i in range(len(inputs)) if all(ord(c) < 0x10000 for c in inputs[i])]
diff_words = [i for i in bmp if py[i][1] != jsout[i][1]]
# repair(): the same sentences garbled in the ways wrong code pages do it, and mixed with words that really have ý þ ð
WEST = str.maketrans('ışğİŞĞ', 'ýþðÝÞÐ')
CP1252 = [bytes([b]).decode('cp1252', 'ignore') or chr(b) for b in range(256)]
foreign = ['Guðmundur', 'það', 'dobrý', 'café', 'č', 'Þór', 'ÿ']
garbled = []
for i, s in enumerate(src[:N]):
    m = i % 5
    if m == 0: t = s.translate(WEST)
    elif m == 1: t = ''.join(CP1252[b] for b in s.encode('utf-8'))
    elif m == 2: t = s.encode('utf-8').decode('latin-1')
    elif m == 3: t = s.translate(WEST) + ' ' + ' '.join(rng.choice(foreign) for _ in range(rng.randrange(1, 5)))
    else: t = s
    garbled.append(t)
pyr = [list(h.repair(t)) for t in garbled]
with tempfile.TemporaryDirectory() as d:
    with open(d + '/in.json', 'w', encoding='utf-8') as f:
        json.dump(garbled, f, ensure_ascii=False)
    with open(d + '/run.js', 'w') as f:
        f.write('''const h=require(process.argv[2]);const fs=require('fs');
fs.writeFileSync(process.argv[4],JSON.stringify(JSON.parse(fs.readFileSync(process.argv[3],'utf8')).map(t=>{const r=h.repair(t);return [r.text,r.count];})));''')
    subprocess.run(['node', d + '/run.js', os.path.join(ROOT, 'js', 'harfiyen.js'), d + '/in.json', d + '/out.json'], check=True)
    with open(d + '/out.json', encoding='utf-8') as f:
        jsr = json.load(f)
diff_rep = [i for i in range(len(garbled)) if pyr[i] != jsr[i]]
print(f'repair: inputs {len(garbled)}  differences {len(diff_rep)}')
for i in diff_rep[:5]:
    print(' IN ', garbled[i]); print(' PY ', pyr[i]); print(' JS ', jsr[i])
for m, name in ((0, 'Turkish read as Western Windows'), (1, 'UTF-8 read as Windows'), (2, 'UTF-8 read as Latin-1'), (4, 'correct text')):
    idx = [i for i in range(len(garbled)) if i % 5 == m]
    print(f'  {name}: sentence repaired exactly {100 * sum(pyr[i][0] == src[i] for i in idx) / len(idx):.2f}%')
# tidy(): restored hasty sentences (de/da glued on, no apostrophes), suffixes torn off, untouched sentences, capitals, the odd inputs above
import re
hasty = []
for i, s in enumerate(src[:N]):
    m = i % 5
    if m == 0: t = h.restore(asciify(re.sub("(?<=[a-zçğıöşü])( (?=d[ea]( |$))|['’])", '', s)))
    elif m == 1: t = re.sub('(?<=[a-zçğıöşü]{2})(?=[dt][ea]( |$))', ' ', s)
    elif m == 2: t = s
    elif m == 3: t = s.replace("'", '').upper()
    else: t = py[i][0]
    hasty.append(t)
def rows(words): return [[x['start'], x['end'], x['original'], x['restored'], x['unsure'], x['level'], x['alternatives']] for x in words]
pyt = [[o, rows(words)] for o, words in map(h.tidy, hasty)]
with tempfile.TemporaryDirectory() as d:
    with open(d + '/in.json', 'w', encoding='utf-8') as f:
        json.dump(hasty, f, ensure_ascii=False)
    with open(d + '/run.js', 'w') as f:
        f.write('''const h=require(process.argv[2]);const fs=require('fs');
fs.writeFileSync(process.argv[4],JSON.stringify(JSON.parse(fs.readFileSync(process.argv[3],'utf8')).map(t=>{const r=h.tidy(t);return [r.text,r.words.map(x=>[x.start,x.end,x.original,x.restored,x.unsure,x.level,x.alternatives])];})));''')
    subprocess.run(['node', d + '/run.js', os.path.join(ROOT, 'js', 'harfiyen.js'), d + '/in.json', d + '/out.json'], check=True)
    with open(d + '/out.json', encoding='utf-8') as f:
        jst = json.load(f)
diff_tidy = [i for i in range(len(hasty)) if pyt[i][0] != jst[i][0] or (all(ord(c) < 0x10000 for c in hasty[i]) and pyt[i] != jst[i])]
print(f'tidy: inputs {len(hasty)}  with changes {sum(bool(p[1]) for p in pyt)}  differences {len(diff_tidy)}')
for i in diff_tidy[:5]:
    print(' IN ', hasty[i]); print(' PY ', pyt[i]); print(' JS ', jst[i])
print(f'inputs {len(inputs)}  text differences {len(diff_text)}  word-list differences {len(diff_words)} (of {len(bmp)} compared)')
for i in (diff_text + diff_words)[:5]:
    print(' IN ', inputs[i]); print(' PY ', py[i]); print(' JS ', jsout[i])
sys.exit(1 if diff_text or diff_words or diff_rep or diff_tidy else 0)
