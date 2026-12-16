# harfiyen

**Turkish diacritics restoration tool** · [Türkçe](README.md)

Puts the letters ç, ğ, ı, ö, ş, ü back into Turkish text that was typed on an English keyboard (a "deasciifier"):

    Cok guzel bir gun gecirdik, Istanbul'da hava sicakti.
    Çok güzel bir gün geçirdik, İstanbul'da hava sıcaktı.

Pure Python and pure JavaScript with identical output, no dependencies, 3 MB of data, runs offline and in the browser.

> **Beta.** This branch holds what is new since 0.3.0: de/da and apostrophes, repair of garbled letters and subtitles, restoring while you type on macOS. The automatic mode is new and has hardly been tried in real apps yet. Stable version: [main](https://github.com/kaanyuceturk/harfiyen/tree/main). The live page is the stable version too; to try the beta, download this branch and open `web/index.html`.

## What it does

- Decides by looking at the sentence: `Dedem gecen yil oldu` → **öldü** ("my grandfather died last year"), `Cok iyi oldu` → **oldu** ("it went very well"); `Su kitabi ver` → **Şu** ("that book"), `su icmek` → **su** ("to drink water").
- Leaves a sentence that already has Turkish letters alone; it only repairs spellings that cannot be right (`Çatı onarımı için usta cagrildi` → *çağrıldı*).
- Marks the words it is unsure about and gives the other spelling, at two levels: *yellow* worth a look, *orange* close to a coin flip. Single-letter initials are marked too (`Ahmet S.` may be *Ş.*; `A.S.` → *A.Ş.*).
- Also completes text typed on a keyboard that lacks some Turkish letters: a German keyboard has ö ü but no ç ğ ı ş; `Türkce cok güzel` → *Türkçe çok güzel*. The letters you typed stay; the ones that never appear in the text are put in.
- Repairs letters garbled by a wrong code page (`yanlýþ` → *yanlış*, `TÃ¼rkÃ§e` → *Türkçe*): by itself on the page, with `repair` in code, `--repair` on the command line. Subtitle and text files (.srt, .vtt, .sub, .txt) can be dropped on the page and saved back.
- Leaves structure alone: LaTeX commands (`\cite{…}`), HTML tags, #hashtags, `code`, file names and paths, English terms (`overfitting`). A word broken at a line end in text copied from a PDF (`duzel-` / `tilmis`) is restored as one word.
- Optional de/da and apostrophe step (`tidy`) for what a fast typist leaves out: `bende geliyorum` → *ben de geliyorum* ("I'm coming too"), `okul da kaldim` → *okulda kaldım*, `Ankarada` → *Ankara'da*. Where the sentence does not decide, it leaves or marks the word.
- Restores everyday verb forms without making them formal: `sikiliyom` → *sıkılıyom*. Reads a sentence wrapped over two lines (subtitles, e-mail) as one.
- Optional circumflex letters: `hâlâ`, `kâğıt`, `rüzgâr`, `millî`.
- Looks at each sentence on its own: a decision in one sentence is not influenced by the sentence next to it.
- Leaves web addresses, e-mail addresses, abbreviations (SGK, m.m.o), English sentences and unknown upper-case codes as typed.
- Personal dictionary: words that must always come out the same way for you (names).
- Nothing to install, no network access, no dependencies.

## Try it

In the browser: **https://kaanyuceturk.github.io/harfiyen/** (the page is in Turkish; what you type never leaves the page, everything runs in your browser). From a download: double-click `web/index.html`. Type in the left box, the restored text appears on the right. Green = changed word, yellow = unsure word; click a yellow word to switch to the other spelling; a word with more than two spellings (marked ▾) opens a list to pick from. Each press on the count of unsure words under the boxes goes to the next yellow word; the Tab key walks through them too and, after the last one, lands on the copy button and then on the first yellow word again. Yellow words you have been to turn pale, and the count shows how many are left. After you choose a spelling, a small "hep böyle yaz" (always write it this way) tag under the word adds it to the personal dictionary. Orange words are close to a coin flip: look at them first. The "Şapkalı harfler" box turns on spellings like hâlâ, kâğıt; "Daha çok işaretle" (mark more) shows more words in yellow (fewer errors slip through). Opened from a web address (like the one above), the page works without a connection after its first load and can be added to a phone's home screen.

Subtitles: drop the file on the page or press "Dosya aç" (open file), then "Dosyayı kaydet" (save file). UTF-8, UTF-16 and Turkish Windows (1254) files are recognised; the result is saved as UTF-8 under the same name.

## Python

    import sys; sys.path.insert(0, "python")      # not on PyPI yet
    from harfiyen import restore, analyze, repair, tidy

    restore("yonetim kurulu uyeleri soyle dedi")   # 'yönetim kurulu üyeleri şöyle dedi'
    text, words = analyze("Dedem gecen yil oldu.")
    # words: [{'start':…, 'end':…, 'original':'oldu', 'restored':'öldü', 'unsure':True, 'level':1, 'alternatives':['oldu']}, …]
    # level: 0 not marked · 1 worth a look · 2 close to a coin flip
    repair("yanlýþ altyazý")                       # ('yanlış altyazı', 3): text and number of letters repaired; call it before restore
    tidy(restore("bende geldim, Ankarada"))[0]      # "ben de geldim, Ankara'da"; call it after restore, the length can change
    analyze("kagit ve ruzgar", circumflex=True)    # circumflex letters: 'kâğıt ve rüzgâr'

To mark more words: `h = Harfiyen(); h.unsure_margin *= 2` (`unsureMargin` in JavaScript).

Command line (from the `python/` folder): `python3 -m harfiyen "cok guzel"` · `--mark` puts a ? after each unsure word ·
`--force` also restores sentences that already have Turkish letters · `--circumflex` circumflex letters · `--repair < film.srt > new.srt` repairs garbled letters first · `--tidy` de/da and apostrophes · `--words file.txt` personal dictionary.

## JavaScript

    <script src="js/harfiyen-data.js"></script>
    <script src="js/harfiyen.js"></script>
    <script> harfiyen.restore("cok guzel"); </script>

Node: `const harfiyen = require('./js/harfiyen.js'); harfiyen.restore('cok guzel')` · circumflex letters: `harfiyen.analyze(text, false, true)` · command line: `node js/cli.js "cok guzel"`.

## Any app on macOS

    python3 extras/macos/make_service.py ~/Library/Services

Installs a service that restores the selected text: "harfiyen: Türkçe harfleri düzelt" in the Services menu. To give it a key: System Settings > Keyboard > Keyboard Shortcuts > Services > Text. It tries to keep the formatting (font, bold, lists, pictures): only the letters that change are replaced; how much survives depends on the app. Building it needs the Xcode Command Line Tools (`swiftc`); the service carries its own copy of the engine, so run the command again after a new version. There is also an Automator version that returns plain text only and needs no compiling: `extras/macos/make_quick_action.py`.

Some apps (WhatsApp, for one) show no Services menu. For those, start the service so that it keeps running:

    open -a ~/Library/Services/harfiyen.service --args --stay

Started this way it listens for ⌃⌥⌘- in every app: it copies the selection with ⌘C, restores it, pastes with ⌘V and puts the old clipboard contents back. Without a selection it takes the paragraph left of the cursor, i.e. what you just typed (in Terminal and code editors only a selection). To have de/da and apostrophes put right too: `defaults write io.github.kaanyuceturk.harfiyen tidy -bool true`. Pressing keys in another app needs a one-time permission: System Settings > Privacy & Security > Accessibility (on macOS 27 under Privacy & Security > Device Control and Data Access). The permission belongs to the build: it has to be given again after the service is rebuilt.

### While you type

With `--stay` a **ğ** sits in the menu bar. Switch on "… içinde otomatik" (automatic in …) there for an app, and each sentence is restored when it ends (`. ! ?` and a space, Return, or a short pause); only the changed places are replaced, the formatting stays. No app is switched on from the start; it does not work in Terminal and code editors.

**Tapping the right ⌥ key alone** takes the last change back; with nothing to take back it restores the paragraph left of the cursor (or the selection). The automatic mode does not touch a sentence again that you took back.

Privacy: the keys you type are not collected. When a sentence ends, the text left of the cursor is read through the Accessibility interface and restored in memory; nothing is written to disk or sent anywhere. A field whose text cannot be read is left alone.

## Accuracy

Correctly written text had its Turkish letters stripped and was given to each tool to restore. The test texts were not used for training; settings were chosen on separate development sets. Measured on 9 December 2026, version 0.3.0 (0.2.0 on 7 December).

| | Academic (UD, 2,079 sentences) | Everyday (Tatoeba, 20,000) | News 2024 (20,000) |
|---|---|---|---|
| **Words correct** | | | |
| harfiyen 0.3.0 | **99.36%** | **99.76%** | **99.69%** |
| harfiyen 0.2.0 | 99.36% | 99.76% | 99.68% |
| harfiyen 0.1.0 | 99.19% | 99.68% | 99.57% |
| Yüret's table (2010) | 98.53% | 99.09% | 98.78% |
| turkce-kit 0.2.1 | 98.40% | 98.90% | 98.61% |
| **Whole sentence correct** | | | |
| harfiyen 0.3.0 | **94.9%** | **98.8%** | **96.0%** |
| harfiyen 0.2.0 | 94.9% | 98.8% | 95.9% |
| harfiyen 0.1.0 | 93.5% | 98.4% | 94.6% |
| Yüret's table (2010) | 88.8% | 95.6% | 85.5% |
| turkce-kit 0.2.1 | 87.6% | 94.6% | 83.6% |
| **Words changed in text that was already correct** | | | |
| harfiyen 0.3.0 | 0.06% | 0.04% | 0.01% |
| harfiyen 0.2.0 | **0.03%** | **0.03%** | **0.01%** |
| harfiyen 0.1.0 | 0.04% | 0.04% | 0.01% |
| Yüret's table (2010) | 1.47% | 0.91% | 1.22% |
| turkce-kit 0.2.1 | 0.32% | 0.33% | 0.21% |

harfiyen 0.3.0 marks 1.5–3.7% of the words as unsure (news 1.5% · everyday 1.6% · academic 3.7%); among the words it does not mark, the error rate is 0.05–0.17% (everyday 0.05% · news 0.07% · academic 0.17%). For 0.2.0 these were 1.4–3.7% and 0.05–0.17% (news 0.09%); for 0.1.0, 2.0–4.9% and 0.07–0.17%. 0.3.0 changes a few more words of text that was already correct (10 / 38 / 39 words instead of 5 / 29 / 26); this is the price of restoring text typed with some Turkish letters missing (see the release notes).
Limits: the method cannot be right every time. In a sentence like "Dedem oldu / öldü" the information is simply not in the typed text; names and foreign words are guesses. Tatoeba training and test sentences can resemble each other, so that column may be a little optimistic. The test sets were used three times (one measurement each for 0.1.0, 0.2.0 and 0.3.0); each time the settings were chosen on the development sets only. Some of the remaining "errors" are spelling mistakes in the test text itself (the tool writes the right form, the text has the wrong one).

## How it works

1. **Dictionary**: a word list drawn from 136 million words of text (news, encyclopedia, web, everyday sentences). A word with only one correct spelling is restored directly.
2. **Context**: for the ~7,500 words with more than one correct spelling (oldu/öldü, su/şu, on/ön, the suffixes -in/-ın …) a small statistical model decides, looking at the neighbouring words in the same sentence and how they begin (their stems), vowel harmony, numbers and abbreviations.
3. **Pattern table**: words that are not in the dictionary are restored with Deniz Yüret's table of letter patterns.
4. **Confidence**: words the model is undecided about, and words not in the dictionary, are marked.

The Python and JavaScript versions read the same data file and give exactly the same result on 30,000 generated inputs (`tests/agreement.py`).

## Release notes

**Next version**
- de/da and apostrophes (`tidy`, a box on the page, optional): a small model trained on 4 million sentences and 7,931 names. Development sets (everyday / news / academic), with every de/da glued on and every apostrophe removed: 89% / 82% / 76% of de/da and 70% / 63% / 51% of apostrophes put back; words changed without a mark in correct text 0.02% / 0.01% / 0.02% (some of them spelling mistakes of the text itself). The thresholds were chosen on these sets. Some names of institutions get no apostrophe (the TDK rule); names typed in lower case are left alone. The data file is now 3.2 MB.
- Sentences wrapped over two lines: errors on everyday sentences broken at 38 characters went from 86 to 144, now 86.
- Everyday verb forms (`gidiyom`, `yapcaz`), short English sentences (`Is this ok`), Markdown link text.
- macOS key: without a selection it restores the paragraph left of the cursor.
- Repair of garbled letters (`repair`) and opening / saving files on the page. Sentences of the development sets were garbled on purpose and repaired: 97.7–99.8% of single sentences, all texts of 20 sentences. In languages that really use ý þ ð (Icelandic, Czech, Slovak, Faroese; 2,511 sentences) 4 sentences were changed by mistake, none of the 20-sentence texts. The threshold was chosen on these sentences; this is not an independent test.

**0.3.0** (9 December 2026) — text with only some Turkish letters missing, structure protection, optional circumflex letters, two marking levels, offline page. Measured on the test sets (academic / everyday / news); full output in `bench/results/2026-12-09_harfiyen_0.3.0_test.txt`.
- Keyboards missing letters: in text typed like on a German keyboard (ö ü typed, ç ğ ı ş missing) words correct 95.0 / 96.0 / 95.4% → 99.3 / 99.7 / 99.7%; with only ı/İ missing 89.2 / 92.4 / 88.6% → 99.5 / 99.7 / 99.8%. The price: words changed in text that was already correct 0.028 / 0.028 / 0.009% → 0.055 / 0.037 / 0.014%.
- Dotted abbreviations: `A.S.` → A.Ş., `M.O.` → M.Ö. (marked; they can be a person's initials); capitals inside them are marked. A suffix after a closing quote (`"son arzu"su`) hangs on the quoted word (model retrained). News: errors 904 → 885, errors among unmarked words 0.092% → 0.073%; the other two sets did not change.
- Structure protection (LaTeX, HTML, #hashtags, `code`, file paths, garbled code pages, English terms) and words broken at a line end; the test numbers did not change.
- Optional circumflex letters: 923 spellings that at least 10% of the writers in the training text write with a circumflex (`tools/build_circ.py`). Not checked against TDK's list; words like hala/hâlâ, kar/kâr with two meanings are only marked. Its accuracy could not be measured: the writers of the test texts almost never use the circumflex.
- Two marking levels (`level`): orange marks are 7 / 8 / 14% of the marks but hold 28 / 31 / 37% of the marked errors. "Mark more" (doubled threshold): marked words 3.7 / 1.6 / 1.5% → 5.9 / 2.9 / 3.2%; errors left unmarked 29 / 52 / 203 → 21 / 41 / 157.
- The page works without a connection and can be added to the home screen (manifest, service worker, icon).

**0.2.0** (7 December 2026) — about a quarter fewer errors; the data file stays under 3 MB.
- Three times the training text (44 → 136 million words); words decided by context 3,300 → 7,500.
- New context information: the first four letters of the neighbouring word ("işe git-", "su iç-"); everyday sentences weigh more in training.
- Fix: in text with several sentences, a decision is no longer influenced by the first word of the next sentence.
- Initials (`S.`) are marked as unsure.
- The data file is stored more compactly (not compatible with the 0.1.0 data file; update code and data together).

**0.1.0** (7 December 2026) — first version.

## Development

    python3 tests/test_vectors.py
    node tests/test_vectors.js

To rebuild the data file and to measure: see `tools/` and `bench/README.md`.

## Licence and credits

Code: MIT. The pattern table in the data file is by Deniz Yüret (MIT); the word statistics were computed from Leipzig Corpora Collection and Tatoeba texts. Details: `NOTICE`.

Earlier work in this field: Gökhan Tür's deasciifier, Deniz Yüret's Emacs turkish-mode, Emre Sevinç's Python port, turkce-kit.
