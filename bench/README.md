# bench — measurement harness

Strips Turkish diacritics from correct text, restores them with each system, compares word by word.

Run (paths are arguments; nothing is hard-coded):

    python3.12 -I bench.py <workdir> <out.json>
    python3.12 -I analyze.py <workdir>          # writes <workdir>/result2.json

`<workdir>` layout (all re-downloadable, not kept in the repo):
- `data_ud/{boun,imst}-{test,dev}.conllu` — UniversalDependencies UD_Turkish-BOUN / UD_Turkish-IMST (CC BY-SA 4.0)
- `data_tatoeba/tur_sentences.tsv.bz2` — downloads.tatoeba.org per-language export (CC BY 2.0 FR)
- `data_leipzig/<name>/<name>/<name>-sentences.txt` for the ten training corpora listed in `tools/common.py` (TRAIN_CORPORA: news 2019/2020/2022/2023, newscrawl 2018, Wikipedia 2016/2021, web 2015/2019, mixed 2014; 1M sentences each) and tur_news_2024_100K (dev/test) — https://downloads.wortschatz-leipzig.de/corpora/<name>.tar.gz
- `data_freq/tr_full.txt` — hermitdave/FrequencyWords content/2018/tr (CC BY-SA 4.0)
- `pkg_turkcekit/turkce_kit-0.2.1/` — PyPI sdist, unpacked (imported from src, not installed)
- `pkg_yuret/turkish-deasciifier-master/` — GitHub emres/turkish-deasciifier master tarball, unpacked

Metrics: word_acc (all words), diacritic_word_acc (words that need a Turkish letter), plain_word_broken
(words that needed nothing but were changed), sentence_acc (whole sentence right), damage_on_correct_text
(already-correct text fed in: % words changed). Circumflex letters are folded to plain before everything.
