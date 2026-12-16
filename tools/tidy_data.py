"""Data around the opt-in tidy step (see tools/train_tidy.js).
  python3 -I tidy_data.py prep <workdir>   -> <workdir>/model/tidy_in.json (Tatoeba training sentences, hashes of every held-out sentence)
  python3 -I tidy_data.py add <workdir>    puts <workdir>/model/tidy.json into both shipped data files, nothing else changes"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'python'))
from common import leipzig, tatoeba_split, ud
from harfiyen.core import feat_hash

MODE, W = sys.argv[1], sys.argv[2]
if MODE == 'prep':
    test, dev, rest = tatoeba_split(W)
    held = test + dev + list(leipzig(W, 'tur_news_2024_100K')) + list(ud(W, ['boun-dev', 'imst-dev', 'boun-test', 'imst-test']))
    os.makedirs(W + '/model', exist_ok=True)
    with open(W + '/model/tidy_in.json', 'w', encoding='utf-8') as f:
        json.dump({'train': rest, 'held': [feat_hash(re.sub('[^a-zçğıöşü]', '', s.lower())) for s in held]}, f, ensure_ascii=False)
else:
    with open(W + '/model/tidy.json', encoding='utf-8') as f:
        tidy = json.load(f)
    out_py = os.path.join(ROOT, 'python', 'harfiyen', 'harfiyen-data.json')
    out_js = os.path.join(ROOT, 'js', 'harfiyen-data.js')
    with open(out_py, encoding='utf-8') as f:
        data = json.load(f)
    data['tidy'] = tidy
    text = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    with open(out_py, 'w', encoding='utf-8') as f:
        f.write(text)
    with open(out_js, encoding='utf-8') as f:
        head, body = f.read().split('\n', 1)
    with open(out_js, 'w', encoding='utf-8') as f:
        f.write(head + '\n(function(g){var d=' + text + body[body.rindex(';if(typeof module'):])
    print('data MB', round(len(text.encode()) / 1e6, 2))
