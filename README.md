# harfiyen

**Türkçe karakter düzeltici · Turkish diacritics restoration tool** · [English](README.en.md)

İngilizce klavyeyle yazılmış Türkçe metne ç, ğ, ı, ö, ş, ü harflerini geri koyar:

    Cok guzel bir gun gecirdik, Istanbul'da hava sicakti.
    Çok güzel bir gün geçirdik, İstanbul'da hava sıcaktı.

> **Beta.** Bu kolda 0.3.0'dan sonraki yenilikler var: de/da ve kesme işareti, bozuk harf ve altyazı onarımı, macOS'ta yazarken otomatik düzeltme. Otomatik mod yenidir ve uygulamalarda henüz az denendi. Kararlı sürüm: [main](https://github.com/kaanyuceturk/harfiyen/tree/main). Canlı sayfa da kararlı sürümdür; betayı denemek için bu kolu indirip `web/index.html` dosyasını açın.

## Ne yapar

- Cümleye bakarak karar verir: `Dedem gecen yil oldu` → **öldü**, `Cok iyi oldu` → **oldu**; `Su kitabi ver` → **Şu**, `su icmek` → **su**.
- Zaten Türkçe harflerle yazılmış cümleye dokunmaz; yalnızca kesin yanlış yazımları düzeltir (`Çatı onarımı için usta cagrildi` → *çağrıldı*).
- Emin olmadığı kelimeleri işaretler ve diğer seçeneği verir; iki seviyede: *sarı* bir göz atın, *turuncu* yazı tura kadar belirsiz. Tek harflik baş harfleri de işaretler (`Ahmet S.` → *Ş.* olabilir; `A.S.` → *A.Ş.*).
- Klavyesinde bazı Türkçe harfler olmayanın metnini de tamamlar: Almanca klavyede ö ü vardır, ç ğ ı ş yoktur; `Türkce cok güzel` → *Türkçe çok güzel*. Yazdığınız harflere dokunmaz, metinde hiç geçmeyen harfleri yerine koyar.
- Yanlış kodlamayla bozulmuş harfleri onarır (`yanlýþ` → *yanlış*, `TÃ¼rkÃ§e` → *Türkçe*): sayfada kendiliğinden, kodda `repair`, komut satırında `--repair` ile. Altyazı ve metin dosyası (.srt, .vtt, .sub, .txt) sayfaya bırakılabilir, düzeltilmiş hali kaydedilir.
- Yapıya dokunmaz: LaTeX komutları (`\cite{…}`), HTML etiketleri, #etiketler, `kod`, dosya adları ve yolları, İngilizce terimler (`overfitting`). PDF'ten kopyalanmış, satır sonunda bölünmüş kelimeyi (`duzel-` / `tilmis`) tek kelime olarak düzeltir.
- İsteğe bağlı de/da ve kesme işareti (`tidy`): hızlı yazarken atlananları tamamlar: `bende geliyorum` → *ben de geliyorum*, `okul da kaldim` → *okulda kaldım*, `Ankarada` → *Ankara'da*. Cümle karar verdirmiyorsa değiştirmez ya da işaretler.
- Konuşma dilindeki fiilleri resmileştirmeden düzeltir: `sikiliyom` → *sıkılıyom*. Altyazı ve e-postada satıra bölünmüş cümleyi bir bütün olarak okur.
- İsteğe bağlı şapkalı harfler: `hâlâ`, `kâğıt`, `rüzgâr`, `millî`.
- Her cümleye ayrı bakar: bir cümlenin kararı yanındaki cümleden etkilenmez.
- Web adresi, e-posta, kısaltma (SGK, m.m.o), İngilizce cümle ve tanımadığı büyük harfli kodları olduğu gibi bırakır.
- Kişisel sözlük: sizin için hep aynı yazılması gereken kelimeler (özel isimler).
- Kurulum gerektirmez, internete bağlanmaz, bağımlılığı yoktur.

## Denemek

Tarayıcıda: **https://kaanyuceturk.github.io/harfiyen/** (yazdıklarınız sayfadan dışarı gönderilmez; her şey tarayıcıda çalışır). İndirdiyseniz `web/index.html` dosyasını çift tıklayın. Sol kutuya yazın, sağda düzeltilmiş hali çıkar. Sarı kelimeye dokununca diğer seçeneğe geçer; ikiden fazla yazılışı olan kelimede (▾ işaretli) seçenek listesi açılır. Alttaki "… kelimeden emin değilim" sayacına her basışta sıradaki sarı kelimeye gidilir; Tab tuşu da sarı kelimeler arasında dolaşır, sonuncudan sonra "Kopyala" düğmesine, oradan yine ilk sarı kelimeye geçer. Baktığınız sarı kelimeler soluklaşır, sayaç kaç tanesinin kaldığını gösterir. Bir yazılışı seçtikten sonra kelimenin altında beliren "hep böyle yaz" etiketi o yazılışı kişisel sözlüğe ekler. Turuncu kelimeler yazı tura kadar belirsizdir: önce onlara bakın. "Şapkalı harfler" kutusu hâlâ, kâğıt gibi yazılışları açar; "Daha çok işaretle" kutusu daha çok kelimeyi sarıyla gösterir (gözden kaçan hata azalır). Sayfa bir web adresinden açıldığında (yukarıdaki gibi) bir kez yüklendikten sonra internet olmadan da çalışır ve telefonun ana ekranına eklenebilir.

Altyazı: dosyayı sayfanın üstüne bırakın ya da "Dosya aç" deyin, sonra "Dosyayı kaydet". UTF-8, UTF-16 ve Türkçe Windows (1254) dosyaları tanınır; UTF-8 olarak, aynı adla kaydedilir.

## Python

    import sys; sys.path.insert(0, "python")      # paket henüz PyPI'da değil
    from harfiyen import restore, analyze, repair, tidy

    restore("yonetim kurulu uyeleri soyle dedi")   # 'yönetim kurulu üyeleri şöyle dedi'
    metin, kelimeler = analyze("Dedem gecen yil oldu.")
    # kelimeler: [{'start':…, 'end':…, 'original':'oldu', 'restored':'öldü', 'unsure':True, 'level':1, 'alternatives':['oldu']}, …]
    # level: 0 işaretsiz · 1 bir göz atın · 2 yazı tura kadar belirsiz
    repair("yanlýþ altyazý")                       # ('yanlış altyazı', 3): metin ve onarılan harf sayısı; restore'dan önce çağırın
    tidy(restore("bende geldim, Ankarada"))[0]      # "ben de geldim, Ankara'da"; restore'dan sonra çağırın, metnin uzunluğu değişebilir
    analyze("kagit ve ruzgar", circumflex=True)    # şapkalı harfler: 'kâğıt ve rüzgâr'

Daha çok işaretlemek için: `h = Harfiyen(); h.unsure_margin *= 2` (JavaScript'te `unsureMargin`).

Komut satırı (`python/` klasöründen): `python3 -m harfiyen "cok guzel"` · `--mark` emin olunmayan kelimenin sonuna ? koyar ·
`--force` Türkçe harfli cümleleri de düzeltir · `--circumflex` şapkalı harfler · `--repair < film.srt > yeni.srt` önce bozuk harfleri onarır · `--tidy` de/da ve kesme işareti · `--words dosya.txt` kişisel sözlük.

## JavaScript

    <script src="js/harfiyen-data.js"></script>
    <script src="js/harfiyen.js"></script>
    <script> harfiyen.restore("cok guzel"); </script>

Node: `const harfiyen = require('./js/harfiyen.js'); harfiyen.restore('cok guzel')` · şapkalı harfler: `harfiyen.analyze(metin, false, true)` · komut satırı: `node js/cli.js "cok guzel"`.

## macOS'ta her uygulamada

    python3 extras/macos/make_service.py ~/Library/Services

Seçili metni düzelten bir servis kurar: Services menüsünde "harfiyen: Türkçe harfleri düzelt". Kısayol tuşu vermek için: System Settings > Keyboard > Keyboard Shortcuts > Services > Text. Biçimi korumaya çalışır (yazı tipi, kalın, liste, resim): yalnızca değişen harfleri değiştirir; sonucun ne kadar korunduğu uygulamaya bağlıdır. Derlemek için Xcode Command Line Tools (`swiftc`) gerekir; servis kendi motor kopyasını taşır, yeni bir sürümden sonra komutu yeniden çalıştırın. Yalnızca düz metin döndüren, derleme gerektirmeyen bir Automator sürümü de var: `extras/macos/make_quick_action.py`.

Bazı uygulamalar (örneğin WhatsApp) Services menüsü göstermez. Onlar için servisi sürekli açık kalacak şekilde başlatın:

    open -a ~/Library/Services/harfiyen.service --args --stay

Böyle başlatılınca her uygulamada ⌃⌥⌘- tuşunu dinler: seçimi ⌘C ile kopyalar, düzeltir, ⌘V ile yapıştırır ve panodaki eski içeriği geri koyar. Seçim yoksa imlecin solundaki paragrafı, yani az önce yazdığınızı düzeltir (Terminal ve kod editörlerinde yalnızca seçimle). de/da ve kesme işareti de düzelsin isterseniz: `defaults write io.github.kaanyuceturk.harfiyen tidy -bool true`. Başka bir uygulamada tuşa basabilmesi için bir kez izin gerekir: System Settings > Privacy & Security > Accessibility (macOS 27'de Privacy & Security > Device Control and Data Access altında). İzin derlemeye bağlıdır: servisi yeniden derleyince yeniden verilir.

### Yazarken otomatik

`--stay` ile açıkken menü çubuğunda **ğ** durur. Menüden bir uygulama için "içinde otomatik"i açarsanız, orada cümle bitince (`. ! ?` ve boşluk, Enter ya da kısa bir duraklama) cümle kendiliğinden düzelir; yalnızca değişen yerler değiştirilir, biçim kalır. Hiçbir uygulamada baştan açık değildir; Terminal ve kod editörlerinde çalışmaz.

**Sağ ⌥ tuşuna tek başına dokunmak** son düzeltmeyi geri alır; geri alınacak bir şey yoksa imlecin solundaki paragrafı (ya da seçimi) düzeltir. Geri aldığınız cümleye otomatik mod bir daha dokunmaz.

Gizlilik: yazdığınız tuşlar biriktirilmez. Cümle bitince imlecin solundaki metin Accessibility arayüzünden okunur, bellekte düzeltilir; diske ya da internete yazılmaz. Metni okunamayan alana dokunulmaz.

## Doğruluk

Doğru yazılmış metnin Türkçe harfleri silinip araca geri düzelttirildi. Test metinleri eğitimde kullanılmadı; ayarlar ayrı geliştirme setlerinde yapıldı. Ölçüm: 9 Aralık 2026, sürüm 0.3.0 (0.2.0: 7 Aralık).

| | Akademik (UD, 2.079 cümle) | Günlük (Tatoeba, 20.000) | Haber 2024 (20.000) |
|---|---|---|---|
| **Kelime doğruluğu** | | | |
| harfiyen 0.3.0 | **%99,36** | **%99,76** | **%99,69** |
| harfiyen 0.2.0 | %99,36 | %99,76 | %99,68 |
| harfiyen 0.1.0 | %99,19 | %99,68 | %99,57 |
| Yüret tablosu (2010) | %98,53 | %99,09 | %98,78 |
| turkce-kit 0.2.1 | %98,40 | %98,90 | %98,61 |
| **Cümlenin tamamı doğru** | | | |
| harfiyen 0.3.0 | **%94,9** | **%98,8** | **%96,0** |
| harfiyen 0.2.0 | %94,9 | %98,8 | %95,9 |
| harfiyen 0.1.0 | %93,5 | %98,4 | %94,6 |
| Yüret tablosu (2010) | %88,8 | %95,6 | %85,5 |
| turkce-kit 0.2.1 | %87,6 | %94,6 | %83,6 |
| **Zaten doğru metinde değiştirilen kelime** | | | |
| harfiyen 0.3.0 | %0,06 | %0,04 | %0,01 |
| harfiyen 0.2.0 | **%0,03** | **%0,03** | **%0,01** |
| harfiyen 0.1.0 | %0,04 | %0,04 | %0,01 |
| Yüret tablosu (2010) | %1,47 | %0,91 | %1,22 |
| turkce-kit 0.2.1 | %0,32 | %0,33 | %0,21 |

harfiyen 0.3.0 kelimelerin %1,5–3,7'sini "emin değilim" diye işaretler (haber %1,5 · günlük %1,6 · akademik %3,7); işaretlemediği kelimelerde hata oranı %0,05–0,17'dir (günlük %0,05 · haber %0,07 · akademik %0,17). 0.2.0'da bu değerler %1,4–3,7 ve %0,05–0,17 (haber %0,09), 0.1.0'da %2,0–4,9 ve %0,07–0,17 idi. 0.3.0 zaten doğru metinde biraz daha çok kelime değiştirir (5 / 29 / 26 yerine 10 / 38 / 39 kelime); bu, bazı Türkçe harfleri eksik yazılmış metni düzeltebilmenin bedelidir (sürüm notlarına bakın).

Sınırlar: yöntem yüzde yüz doğru olamaz. "Dedem oldu / öldü" gibi cümlelerde bilgi yazıda yoktur; özel isimler ve yabancı kelimeler tahmindir. Tatoeba eğitim ve test cümleleri birbirine benzeyebildiği için o sütun biraz iyimser olabilir. Test setleri üç kez kullanıldı (0.1.0, 0.2.0 ve 0.3.0 için birer ölçüm); ayarlar her seferinde yalnızca geliştirme setlerinde seçildi. Kalan "hataların" bir kısmı test metnindeki yazım hatalarıdır (araç doğrusunu yazıyor, metin yanlış).

## Nasıl çalışır

1. **Sözlük**: 136 milyon kelimelik metinden (haber, ansiklopedi, web, günlük cümleler) çıkarılan kelime listesi. Tek doğru yazımı olan kelime doğrudan düzeltilir.
2. **Bağlam**: birden çok doğru yazımı olan ~7.500 kelime (oldu/öldü, su/şu, on/ön, -in/-ın ekleri…) için aynı cümledeki komşu kelimelere ve onların ilk harflerine (köküne), ünlü uyumuna, sayılara ve kısaltmalara bakan küçük bir istatistik modeli karar verir.
3. **Kalıp tablosu**: sözlükte olmayan kelimeler için Deniz Yüret'in harf kalıpları tablosu kullanılır.
4. **Güven**: modelin kararsız kaldığı ve sözlükte olmayan kelimeler işaretlenir.

Python ve JavaScript sürümleri aynı veri dosyasını okur ve 30.000 üretilmiş girdide birebir aynı sonucu verir (`tests/agreement.py`).

## Sürüm notları

**Sıradaki sürüm**
- de/da ve kesme işareti (`tidy`, sayfada kutu, isteğe bağlı): 4 milyon cümleyle eğitilmiş küçük bir model ve 7.931 ad. Geliştirme setlerinde (günlük / haber / akademik): hepsi bitişik yazılmış de/da'nın %89 / %82 / %76'sı, atılmış kesme işaretlerinin %70 / %63 / %51'i yerine kondu; doğru metinde işaretsiz değiştirilen kelime %0,02 / %0,01 / %0,02 (bir kısmı metnin kendi yazım hatası). Eşikler bu setlerde seçildi. Bazı kurum adlarına (TDK'ye göre) kesme koymaz; küçük harfle yazılmış özel adlara dokunmaz. Veri dosyası 3,2 MB oldu.
- Satıra bölünmüş cümle: günlük cümleler 38 harfte bölününce hata 86'dan 144'e çıkıyordu, artık 86.
- Konuşma dilindeki fiiller (`gidiyom`, `yapcaz`), kısa İngilizce cümleler (`Is this ok`), Markdown bağlantı metni.
- macOS kısayolu: seçim yoksa imlecin solundaki paragrafı düzeltir.
- Bozuk kodlama onarımı (`repair`) ve sayfada dosya açma / kaydetme. Geliştirme setlerindeki cümleler bilerek bozulup onarıldı: tek cümlede %97,7–99,8'i, 20 cümlelik metinlerde hepsi onarıldı. ý þ ð harflerini gerçekten kullanan dillerde (İzlandaca, Çekçe, Slovakça, Faroece; 2.511 cümle) 4 cümle yanlışlıkla değişti, 20 cümlelik metinlerde hiçbiri. Eşik bu cümlelere bakılarak seçildi; bağımsız bir test değildir.

**0.3.0** (9 Aralık 2026) — bazı Türkçe harfleri eksik metin, yapı koruma, isteğe bağlı şapkalı harfler, iki işaret seviyesi, internetsiz sayfa. Test setlerinde ölçüldü (akademik / günlük / haber); ölçümün tamamı `bench/results/2026-12-09_harfiyen_0.3.0_test.txt` dosyasında.
- Eksik harfli klavye: Almanca klavye gibi ö ü yazıp ç ğ ı ş yazamayan metinde kelime doğruluğu %95,0 / %96,0 / %95,4 → %99,3 / %99,7 / %99,7; yalnızca ı/İ eksikse %89,2 / %92,4 / %88,6 → %99,5 / %99,7 / %99,8. Bunun bedeli: zaten doğru metinde değiştirilen kelime %0,028 / %0,028 / %0,009 → %0,055 / %0,037 / %0,014.
- Noktalı kısaltmalar: `A.S.` → A.Ş., `M.O.` → M.Ö. (işaretli; kişi baş harfleri de olabilir); içlerindeki büyük harfler işaretleniyor. Kapanan tırnaktan sonra gelen ek (`"son arzu"su`) tırnaklı kelimeye bağlanıyor (model yeniden eğitildi). Haber setinde hata 904 → 885, işaretsiz kalan hata %0,092 → %0,073; diğer iki sette değişmedi.
- Yapı koruma (LaTeX, HTML, #etiket, `kod`, dosya yolları, bozuk kodlama, İngilizce terimler) ve satır sonunda bölünmüş kelimeler; test setlerinin sayıları değişmedi.
- İsteğe bağlı şapkalı harfler: eğitim metninde yazarların en az %10'unun şapkalı yazdığı 923 yazılış (`tools/build_circ.py`). TDK listesiyle karşılaştırılmadı; hala/hâlâ, kar/kâr gibi iki anlamlılar yalnızca işaretlenir. Test metinlerinin yazarları şapkayı nerdeyse hiç kullanmadığı için doğruluğu ölçülemedi.
- İki işaret seviyesi (`level`): turuncu işaretler, işaretlerin %7 / %8 / %14'ü ama işaretli hataların %28 / %31 / %37'si. "Daha çok işaretle" (eşik iki katı): işaretli kelime %3,7 / %1,6 / %1,5 → %5,9 / %2,9 / %3,2; işaretsiz kalan hata 29 / 52 / 203 → 21 / 41 / 157.
- Sayfa internet olmadan çalışır ve ana ekrana eklenebilir (manifest, service worker, simge).

**0.2.0** (7 Aralık 2026) — hatalar yaklaşık dörtte bir azaldı, veri dosyası 3 MB'ın altında kaldı.
- Eğitim metni 3 katına çıktı (44 → 136 milyon kelime); bağlama bakılan kelime sayısı 3.300 → 7.500.
- Yeni bağlam bilgisi: komşu kelimenin ilk dört harfi ("işe git-", "su iç-"); günlük dil cümlelerine eğitimde daha fazla ağırlık.
- Düzeltme: çok cümleli metinde bir cümlenin kararı artık sonraki cümlenin ilk kelimesinden etkilenmiyor.
- Baş harfler (`S.`) "emin değilim" diye işaretleniyor.
- Veri dosyası daha sıkı bir biçimde saklanıyor (0.1.0 veri dosyasıyla uyumlu değil; kod ve veri birlikte güncellenmeli).

**0.1.0** (7 Aralık 2026) — ilk sürüm.

## Geliştirme

    python3 tests/test_vectors.py
    node tests/test_vectors.js

Veri dosyasını yeniden üretmek ve ölçmek için `tools/` ve `bench/README.md`.

## Lisans ve teşekkür

Kod: MIT. Veri dosyasındaki kalıp tablosu Deniz Yüret'e aittir (MIT); kelime istatistikleri Leipzig Corpora Collection ve Tatoeba metinlerinden hesaplanmıştır. Ayrıntılar: `NOTICE`.

Bu alandaki önceki çalışmalar: Gökhan Tür'ün deasciifier'ı, Deniz Yüret'in Emacs turkish-mode'u, Emre Sevinç'in Python aktarımı, turkce-kit.
