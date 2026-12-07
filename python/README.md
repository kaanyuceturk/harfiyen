# harfiyen

**Turkish diacritics restoration tool · Türkçe karakter düzeltici**

Puts the letters ç, ğ, ı, ö, ş, ü back into Turkish text typed on an English keyboard (a "deasciifier").
İngilizce klavyeyle yazılmış Türkçe metne ç, ğ, ı, ö, ş, ü harflerini geri koyar.

    pip install harfiyen

    from harfiyen import restore, analyze

    restore("Cok guzel bir gun gecirdik, Istanbul'da hava sicakti.")
    # 'Çok güzel bir gün geçirdik, İstanbul'da hava sıcaktı.'

    text, words = analyze("Dedem gecen yil oldu.")
    # text: 'Dedem geçen yıl öldü.'
    # words: [{'start':…, 'end':…, 'original':'oldu', 'restored':'öldü', 'unsure':True, 'alternatives':['oldu']}, …]

Command line: `harfiyen "cok guzel"` · `--mark` puts a ? after each unsure word · `--force` also restores
sentences that already have Turkish letters · `--words file.txt` personal dictionary (one word per line).

- Decides by the sentence: `Dedem gecen yil oldu` → *öldü*, `Cok iyi oldu` → *oldu*.
- Marks the words it is unsure about and gives the other spelling.
- Leaves text that already has Turkish letters, web and e-mail addresses, abbreviations and English sentences alone.
- Pure Python, standard library only, about 3 MB of data, works offline.

Word accuracy on held-out test text (version 0.2.0): 99.36% academic, 99.76% everyday, 99.68% news. The method cannot be
right every time; check the words marked as unsure.

Documentation, measurements, the JavaScript version and a page to try it in the browser:
https://github.com/kaanyuceturk/harfiyen ([Türkçe](https://github.com/kaanyuceturk/harfiyen/blob/main/README.md) ·
[English](https://github.com/kaanyuceturk/harfiyen/blob/main/README.en.md))

Licence: MIT for the code. The data file contains Deniz Yüret's pattern table (MIT) and word statistics computed from
Leipzig Corpora Collection (CC BY) and Tatoeba (CC BY 2.0 FR) texts; see the NOTICE file.
