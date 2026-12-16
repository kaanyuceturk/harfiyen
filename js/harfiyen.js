/* harfiyen - Turkish diacritics restoration tool ("cok guzel" -> "çok güzel").
 * Classic script: works from a double-clicked page (<script src="harfiyen-data.js"> first) and in Node (require).
 * This file follows python/harfiyen/core.py step by step; change both together and run tests/agreement.py. */
(function (root) {
  'use strict';

  var WORD = /[A-Za-zçğıöşüÇĞİÖŞÜâîûÂÎÛ]+/g;
  var TR_CHARS = 'çğıöşüÇĞİÖŞÜâîûÂÎÛ';
  var UPPER = 'ABCDEFGHIJKLMNOPQRSTUVWXYZÇĞİÖŞÜÂÎÛ';
  var AMBIGUOUS = 'cgiosu';
  var INITIALS = 'CIOSU';              /* capitals that may stand for Ç İ Ö Ş Ü when used as an initial (no name starts with Ğ) */
  var VOWELS = 'aeıioöuü';
  var APOS = "'’‘ʼ";
  var SPACES = ' \t\r\n\u00a0';
  var CLOSERS = '"\'”’)]»';
  var QUOTE_ENDS = '"”»';
  var FOREIGN_LETTERS = 'qwx';
  var WRAP_MIN = 15;                   /* shortest line that can be the first part of a wrapped sentence */
  /* frequent English words that are not Turkish words: a sentence where they are a quarter of the words is left alone */
  var ENGLISH = new Set(('the and of to for with this that are was you have from by or we they his will would what which there ' +
    'their but all were been your if my she its our who how when where why than then them these those ' +
    'about into over after before because could should does did being more most some any').split(' '));
  /* English words that are also Turkish ones or too short to tell: a short sentence made only of these and the words above
   * ("Is this ok") is English */
  var ENGLISH_TOO = new Set(('a i is it in on at an as am be he me no not so do can us up ok yes good go see has had did one new ' +
    'here now just like know want time right very much thanks please').split(' '));
  var ASCII_UP = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', ASCII_LO = 'abcdefghijklmnopqrstuvwxyz';
  var FOLD = {}, LOWER = {}, UPCHAR = {};
  for (var q = 0; q < 26; q++) { FOLD[ASCII_UP[q]] = ASCII_LO[q]; LOWER[ASCII_UP[q]] = ASCII_LO[q]; UPCHAR[ASCII_LO[q]] = ASCII_UP[q]; }
  var pairs = { 'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u', 'Ç': 'c', 'Ğ': 'g', 'İ': 'i', 'Ö': 'o', 'Ş': 's', 'Ü': 'u', 'â': 'a', 'î': 'i', 'û': 'u', 'Â': 'a', 'Î': 'i', 'Û': 'u' };
  for (var k1 in pairs) FOLD[k1] = pairs[k1];
  var low = { 'I': 'ı', 'İ': 'i', 'Ç': 'ç', 'Ğ': 'ğ', 'Ö': 'ö', 'Ş': 'ş', 'Ü': 'ü', 'Â': 'â', 'Î': 'î', 'Û': 'û' };
  for (var k2 in low) LOWER[k2] = low[k2];
  var up = { 'i': 'İ', 'ı': 'I', 'ç': 'Ç', 'ğ': 'Ğ', 'ö': 'Ö', 'ş': 'Ş', 'ü': 'Ü', 'â': 'Â', 'î': 'Î', 'û': 'Û' };
  for (var k3 in up) UPCHAR[k3] = up[k3];
  var PAT_LEFT = { 'ç': 'C', 'ğ': 'G', 'ı': 'I', 'ö': 'O', 'ş': 'S', 'ü': 'U' };
  var TOGGLE = { 'c': 'ç', 'g': 'ğ', 'i': 'ı', 'o': 'ö', 's': 'ş', 'u': 'ü' };
  /* the six Turkish letters, each with the characters that show the writer can type it */
  var CIRC_PLAIN = { 'â': 'a', 'î': 'i', 'û': 'u' };
  var KEYS_OF = { 'ç': 'çÇ', 'ğ': 'ğĞ', 'ı': 'ıİ', 'ö': 'öÖ', 'ş': 'şŞ', 'ü': 'üÜ' };
  /* every Turkish letter replaced by the plain letter of an English keyboard, case kept */
  var PLAIN = {};
  (function () { var a = 'çğıöşüÇĞİÖŞÜâîûÂÎÛ', b = 'cgiosuCGIOSUaiuAIU'; for (var i = 0; i < a.length; i++) PLAIN[a[i]] = b[i]; })();
  var DOMAIN = /^[A-Za-z0-9_.-]+\.(com|net|org|edu|gov|io|tr|co|info|biz|me|app|dev|ai|de|uk|ru|fr|eu|tv)(\.[A-Za-z]{2})?([\/:?#].*)?$/i;
  var DOTTED = /^\p{L}{1,2}(\.\p{L}{1,2})+\.?[,;:!?)]*$/u;
  var CHUNK = /\S+/g;
  /* dotted abbreviations whose plain spelling stands for a Turkish one: A.S. -> A.Ş. (company), M.O. -> M.Ö. (BC) */
  var DOTTED_TR = { 'A.S': 'A.Ş', 'M.O': 'M.Ö' };
  /* markup and code that is left alone wherever it stands: LaTeX commands (and the label-like argument of a few),
   * HTML tags and entities, hashtags, `code` */
  var STRUCTURE = /\\(?:cite[A-Za-z]*|[a-z]*ref|label|begin|end|usepackage|documentclass|includegraphics|input|include|bibliography|bibliographystyle|url|href)\*?(?:\[[^\]\n]*\])*\{[^}\n]*\}|\\[A-Za-z]+|<\/?[A-Za-z][^<>\n]*>|&#?[A-Za-z0-9]+;|#[A-Za-z0-9_çğıöşüÇĞİÖŞÜ]+|`[^`\n]+`/g;
  /* everyday spellings of verb endings -> the written one ("gidiyom" -> "gidiyorum"): the stem's letters are learned from the
   * written form, the ending stays as typed */
  var SPOKEN = ('yosunuz>yorsunuz yosun>yorsun yolar>yorlar yodum>yordum yodun>yordun yodu>yordu yom>yorum yon>yorsun yoz>yoruz yo>yor ' +
    'cam>acagim cem>ecegim caz>acagiz cez>ecegiz cak>acak cek>ecek').split(' ').map(function (x) { return x.split('>'); });
  var NARROW = { a: 'ı', 'ı': 'ı', e: 'i', i: 'i', o: 'u', u: 'u', 'ö': 'ü', 'ü': 'ü' };
  /* a chunk that is a file name or a path */
  var FILE = /^(?:[A-Za-z]:\\|~?\/|\.\.?\/)|\.(?:json|txt|py|js|ts|html?|css|md|pdf|docx?|xlsx?|pptx?|csv|png|jpe?g|gif|svg|zip|exe|sh|ya?ml|xml|log|ini|cfg|tex|bib)[,;:!?)]*$/i;
  /* a chunk whose Turkish letters were garbled by a wrong code page ("yanlýþ", "TÃ¼rkÃ§e") */
  var MOJIBAKE = /[þýðÞÝÐ]|[ÃÄÅ][\x80-\xbf\u{152}\u{153}\u{160}\u{161}\u{178}\u{17d}\u{17e}\u{192}\u{2c6}\u{2dc}\u{2013}-\u{203a}\u{20ac}\u{2122}]/u;
  /* repair(): Turkish letters (and common punctuation) whose UTF-8 bytes were read as single Windows or Latin-1 letters.
   * Windows leaves some bytes without a letter; those are seen as control characters, so a few entries come twice. */
  var UTF8_READ = { 'Ã§': 'ç', 'ÄŸ': 'ğ', 'Ä\x9f': 'ğ', 'Ä±': 'ı', 'Ã¶': 'ö', 'ÅŸ': 'ş', 'Å\x9f': 'ş', 'Ã¼': 'ü',
    'Ã‡': 'Ç', 'Ã\x87': 'Ç', 'Äž': 'Ğ', 'Ä\x9e': 'Ğ', 'Ä°': 'İ', 'Ã–': 'Ö', 'Ã\x96': 'Ö', 'Åž': 'Ş', 'Å\x9e': 'Ş',
    'Ãœ': 'Ü', 'Ã\x9c': 'Ü', 'Ã¢': 'â', 'Ã®': 'î', 'Ã»': 'û', 'Ã‚': 'Â', 'Ã\x82': 'Â', 'ÃŽ': 'Î', 'Ã\x8e': 'Î',
    'Ã›': 'Û', 'Ã\x9b': 'Û', 'â€™': '’', 'â\x80\x99': '’', 'â€˜': '‘', 'â\x80\x98': '‘', 'â€œ': '“', 'â\x80\x9c': '“',
    'â€\x9d': '”', 'â\x80\x9d': '”', 'â€“': '–', 'â\x80\x93': '–', 'â€”': '—', 'â\x80\x94': '—',
    'â€¦': '…', 'â\x80¦': '…' };
  var UTF8_READ_RE = new RegExp(Object.keys(UTF8_READ).join('|'), 'g');
  /* ... and the six letters that differ between the Turkish and the Western Windows code page */
  var WESTERN = { 'ý': 'ı', 'þ': 'ş', 'ð': 'ğ', 'Ý': 'İ', 'Þ': 'Ş', 'Ð': 'Ğ' };
  var LATIN_WORD = /[A-Za-zçğıöşüÇĞİÖŞÜâîûÂÎÛÀ-ÖØ-öø-ʯ]+/g;
  var WHOLE_WORD = /^[A-Za-zçğıöşüÇĞİÖŞÜâîûÂÎÛ]+$/;
  /* an unknown word that looks English ("overfitting", "dashboard") is left as typed */
  var ENGLISH_LOOK = /(?:ing|ings|tion|tions|ness|ment|ments|ship|ware)$/;
  var LOWER_LETTERS = "abcdefghijklmnopqrstuvwxyzçğıöşüâîû";
  var IS_ALPHA = /^\p{L}$/u, IS_SPACE = /^\s$/;

  function mapChars(word, table) { var r = ''; for (var i = 0; i < word.length; i++) { var c = word[i]; r += table[c] !== undefined ? table[c] : c; } return r; }
  function keyOf(word) { return mapChars(word, FOLD); }
  function trLower(word) { return mapChars(word, LOWER); }
  function hasAny(word, set) { for (var i = 0; i < word.length; i++) if (set.indexOf(word[i]) >= 0) return true; return false; }
  function allUpper(word) { for (var i = 0; i < word.length; i++) if (UPPER.indexOf(word[i]) < 0) return false; return true; }
  function isAlpha(c) { return c !== undefined && c !== '' && IS_ALPHA.test(c); }
  function recase(src, form) {
    var r = '';
    for (var i = 0; i < form.length; i++) { var o = form[i]; r += (UPPER.indexOf(src[i]) >= 0 && UPCHAR[o] !== undefined) ? UPCHAR[o] : o; }
    return r;
  }
  function lastVowel(form) { for (var i = form.length - 1; i >= 0; i--) if (VOWELS.indexOf(form[i]) >= 0) return form[i]; return '-'; }
  function digitClass(num) {
    var z = num.length - num.replace(/0+$/, '').length;
    if (z === 0) return num[num.length - 1];
    if (z === 1) return (num.length > 1 ? num[num.length - 2] : '') + '0';
    return 'z' + Math.min(z, 9);
  }
  function gluedStem(text, toks, i) {
    var s = toks[i][0];
    /* a suffix written right after a closing quote ('"son arzu"su') also hangs on the word before the quote */
    if (s >= 2 && QUOTE_ENDS.indexOf(text[s - 1]) >= 0 && i > 0 && toks[i - 1][1] === s - 1) return ['word', null];
    if (s < 2 || APOS.indexOf(text[s - 1]) < 0) return null;
    if (i > 0 && toks[i - 1][1] === s - 1) return ['word', null];
    var j = s - 1;
    while (j > 0 && text[j - 1] >= '0' && text[j - 1] <= '9') j--;
    if (j < s - 1) return ['num', digitClass(text.slice(j, s - 1))];
    return null;
  }
  /* Does a sentence end in text[a:b], the gap between two words? Yes at ! ? or a line end, and at a full stop
   * that is followed by a space (closing quotes may stand in between) and does not follow a digit ("19. yuzyil"). */
  /* Is the line end at j, in the gap text[a:b] between two words, only a wrapped line? Yes when nothing but spaces
   * and perhaps a comma stand in the gap, the next line goes on in lower case and the line before is not short
   * (a short one is rather an item of a list). */
  function isWrap(text, a, b, j) {
    return b < text.length && LOWER_LETTERS.indexOf(text[b]) >= 0 && /^[ \t\r]*,?\n[ \t\r]*$/.test(text.slice(a, b)) &&
      j - (j > 0 ? text.lastIndexOf('\n', j - 1) + 1 : 0) >= WRAP_MIN;
  }
  function isBreak(text, a, b) {
    for (var j = a; j < b; j++) {
      var c = text[j];
      if (c === '!' || c === '?' || (c === '\n' && !isWrap(text, a, b, j))) return true;
      if (c === '.' && !(text[j - 1] >= '0' && text[j - 1] <= '9')) {
        var k = j + 1;
        while (k < b && CLOSERS.indexOf(text[k]) >= 0) k++;
        if (k < b && SPACES.indexOf(text[k]) >= 0) return true;
      }
    }
    return false;
  }
  /* Token ranges [first, end] of the sentences of a text. */
  function sentences(text, toks) {
    var out = [], start = 0;
    for (var i = 1; i <= toks.length; i++) {
      if (i === toks.length || isBreak(text, toks[i - 1][1], toks[i][0])) { out.push([start, i]); start = i; }
    }
    return out;
  }
  /* Context features of token i inside its sentence toks[lo:hi]; prevForm is null at the start of the sentence.
   * Nothing outside the sentence is looked at: the models are trained on single sentences. */
  function features(text, toks, keys, i, prevForm, lo, hi) {
    var s = toks[i][0], e = toks[i][1], w = toks[i][2];
    var l1 = i > lo ? keys[i - 1] : '^', r1 = i + 1 < hi ? keys[i + 1] : '$';
    var f = ['l:' + l1, 'r:' + r1, 'L:' + (i - 2 >= lo ? keys[i - 2] : '^'), 'R:' + (i + 2 < hi ? keys[i + 2] : '$'), 'ls:' + l1.slice(-3), 'rs:' + r1.slice(-3)];
    /* how the neighbours begin: Turkish words carry their meaning at the front ("ise git-", "su ic-") */
    if (l1.length > 4) f.push('lp:' + l1.slice(0, 4));
    if (r1.length > 4) f.push('rp:' + r1.slice(0, 4));
    var stem = gluedStem(text, toks, i);
    if (stem !== null) {
      if (stem[0] === 'word') {
        var pw = toks[i - 1][2];
        if (pw.length > 1 && allUpper(pw)) {
          var lc = pw[pw.length - 1];
          f.push('ac:' + (FOLD[lc] !== undefined ? FOLD[lc] : lc).toUpperCase());
          f.push('acv:' + (prevForm ? lastVowel(prevForm) : '-'));
        } else {
          f.push('a:' + (prevForm ? lastVowel(prevForm) : '-'));
        }
      } else {
        f.push('d:' + stem[1]);
      }
    } else if (prevForm !== null) {
      f.push('v:' + lastVowel(prevForm));
    }
    if (UPPER.indexOf(w[0]) >= 0) {
      f.push('C:1');                                   /* typed with a capital */
      if (i > lo && stem === null) f.push('c:1');      /* ... and not at the start: a name */
    }
    var nxt = text.slice(e, e + 1);
    if (nxt && !IS_SPACE.test(nxt) && !IS_ALPHA.test(nxt)) f.push('p:' + nxt);
    return f;
  }

  function fnv(key, h) {
    for (var i = 0; i < key.length; i++) h = Math.imul(h ^ key.charCodeAt(i), 0x01000193) >>> 0;
    return h;
  }
  /* 32-bit hash of a feature string over its UTF-16 units (the Python port computes the same number) */
  function featHash(s) {
    var h = 0x811C9DC5;
    for (var i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 0x01000193) >>> 0;
    return (h ^ (h >>> 16)) >>> 0;
  }
  /* Sorted word list stored front-coded: each entry = one character saying how many leading letters it shares
   * with the previous word (code - 48), then the rest of the word. */
  function unpackWords(packed) {
    var out = [], prev = '', parts = packed.split('\n');
    for (var i = 0; i < parts.length; i++) {
      var e = parts[i];
      if (e) { prev = prev.slice(0, e.charCodeAt(0) - 48) + e.slice(1); out.push(prev); }
    }
    return out;
  }
  function b64decode(s) {
    var A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
    var lut = new Uint8Array(128), i;
    for (i = 0; i < 64; i++) lut[A.charCodeAt(i)] = i;
    var len = s.length, pad = s[len - 1] === '=' ? (s[len - 2] === '=' ? 2 : 1) : 0;
    var out = new Uint8Array(len / 4 * 3 - pad), o = 0;
    for (i = 0; i < len; i += 4) {
      var v = (lut[s.charCodeAt(i)] << 18) | (lut[s.charCodeAt(i + 1)] << 12) | (lut[s.charCodeAt(i + 2)] << 6) | lut[s.charCodeAt(i + 3)];
      if (o < out.length) out[o++] = (v >> 16) & 255;
      if (o < out.length) out[o++] = (v >> 8) & 255;
      if (o < out.length) out[o++] = v & 255;
    }
    return out;
  }
  function Bloom(m, k, bits) { this.m = m; this.k = k; this.bits = bits; }
  Bloom.prototype.has = function (key) {
    var h1 = fnv(key, 0x811C9DC5), h2 = (fnv(key, 0x01234567) | 1) >>> 0;
    for (var i = 0; i < this.k; i++) {
      var p = (h1 + i * h2) % this.m;
      if (!(this.bits[Math.floor(p / 8)] & (1 << (p % 8)))) return false;
    }
    return true;
  };

  /* Deniz Yüret's pattern table (decision list over a 10-character window), applied to one word. */
  function patternWord(table, key) {
    var out = key.split(''), n = key.length;
    for (var i = 0; i < n; i++) {
      var tbl = table[key[i]];
      if (tbl === undefined) continue;
      var left = '';
      for (var j = Math.max(0, i - 10); j < i; j++) left += PAT_LEFT[out[j]] !== undefined ? PAT_LEFT[out[j]] : out[j];
      while (left.length < 10) left = ' ' + left;
      var rest = key.slice(i + 1, i + 11);
      var s = left + 'X' + rest + (rest.length < 10 ? ' ' : '');
      var size = tbl.__n, rank = 2 * size, ls = s.length;
      for (var start = 0; start < 11; start++) {
        for (var end = 11; end <= ls; end++) {
          var r = tbl.get(s.slice(start, end));
          if (r && Math.abs(r) < Math.abs(rank)) rank = r;
        }
      }
      if (rank > 0) out[i] = TOGGLE[key[i]];
    }
    return out.join('');
  }

  function Harfiyen(data) {
    data = data || defaultData();
    if (!data) throw new Error('harfiyen: data not loaded (include harfiyen-data.js before harfiyen.js)');
    this.version = data.version;
    this.patterns = {};
    for (var letter in data.patterns) {
      var m = new Map(), src = data.patterns[letter], cnt = 0;
      for (var p in src) { m.set(p, src[p]); cnt++; }
      m.__n = cnt;
      this.patterns[letter] = m;
    }
    this.exceptions = new Map();
    var ex = unpackWords(data.exceptions);
    for (var i = 0; i < ex.length; i++) this.exceptions.set(keyOf(ex[i]), ex[i]);
    /* context choosers: forms + bias per key, weights packed in one byte string and decoded on first use */
    this.blob = b64decode(data.ctx_w);
    this.ctx = new Map();
    var meta = data.ctx_meta, entries = data.ctx_forms.split('\n'), mp = 0, off = 0;
    for (i = 0; i < entries.length; i++) {
      var forms = entries[i].split(' '), n = forms.length;
      this.ctx.set(keyOf(forms[0]), [forms, meta.slice(mp, mp + n), meta[mp + n], off, meta[mp + n + 1], null]);
      off += meta[mp + n + 1];
      mp += n + 2;
    }
    /* opt-in circumflex mode: plain lower-case form -> form with â î û */
    this.circ = new Map(); this.circAsk = new Map();
    var cl = unpackWords(data.circ || ''), ca = unpackWords(data.circ_ask || '');
    for (i = 0; i < cl.length; i++) this.circ.set(mapChars(cl[i], CIRC_PLAIN), cl[i]);
    for (i = 0; i < ca.length; i++) this.circAsk.set(mapChars(ca[i], CIRC_PLAIN), ca[i]);
    /* opt-in tidy step (de/da, apostrophe): see tidy() */
    var td = data.tidy;
    this.tidyWeights = td ? b64decode(td.w) : null;
    this.tidyNames = new Set(td ? unpackWords(td.names) : []);
    this.tidyNot = new Set(td ? unpackWords(td.not) : []);
    this.known = new Bloom(data.bloom.m, data.bloom.k, b64decode(data.bloom.bits));
    this.unsureMargin = data.unsure_margin;                  /* raise it (e.g. double) to mark more words ("strict") */
    this.doubtMargin = Math.floor(data.unsure_margin / 4);   /* below this a context choice is close to a coin flip */
    this.user = new Map();
    this.cache = new Map();
  }

  /* Words that must always come out this way (names, jargon), e.g. ["Işık", "asma", "su"]. */
  Harfiyen.prototype.addWords = function (words) {
    for (var i = 0; i < words.length; i++) { var w = words[i].trim(); if (w) this.user.set(keyOf(w), trLower(w)); }
  };

  /* Per token, the kind of sentence it stands in: 0 = typed without Turkish letters (restore it),
   * 1 = evidently typed with Turkish letters already (only repair spellings that cannot be right), 2 = not Turkish. */
  function segments(toks, keys, sents) {
    var flags = [], i, j;
    for (i = 0; i < toks.length; i++) flags.push(0);
    for (i = 0; i < sents.length; i++) {
      var start = sents[i][0], end = sents[i][1], n = end - start, t = 0, f = 0, g = 0;
      for (j = start; j < end; j++) {
        if (hasAny(toks[j][2], TR_CHARS)) t++;
        if (ENGLISH.has(keys[j])) f++;
        if (ENGLISH_TOO.has(keys[j])) g++;
      }
      var kind = ((f >= 3 && f * 4 >= n) || (f >= 1 && n >= 2 && f + g === n)) ? 2 : (t >= 1 && t * 6 >= n) ? 1 : 0;
      if (kind) for (j = start; j < end; j++) flags[j] = kind;
    }
    return flags;
  }
  function skipSpans(text) {
    var out = [], m;
    CHUNK.lastIndex = 0;
    while ((m = CHUNK.exec(text)) !== null) {
      var c = m[0], cut = c.indexOf('](');
      if (cut > 0 && c.slice(0, cut).indexOf('://') < 0) out.push([m.index + cut + 1, m.index + c.length, 0]);   /* markdown link: the address is left alone, its text is not */
      else if (c.indexOf('@') >= 0 || c.indexOf('://') >= 0 || c.toLowerCase().indexOf('www.') === 0 || DOMAIN.test(c) || FILE.test(c) || MOJIBAKE.test(c)) out.push([m.index, m.index + c.length, 0]);
      else if (DOTTED.test(c)) out.push([m.index, m.index + c.length, 1]);
    }
    var extra = [];
    STRUCTURE.lastIndex = 0;
    while ((m = STRUCTURE.exec(text)) !== null) extra.push([m.index, m.index + m[0].length, 0]);
    if (!extra.length) return out;
    var all = out.concat(extra).sort(function (p, q) { return p[0] - q[0] || p[1] - q[1] || p[2] - q[2]; }), merged = [];
    for (var i = 0; i < all.length; i++) {
      var sp = all[i], last = merged[merged.length - 1];
      if (last && sp[0] < last[1]) merged[merged.length - 1] = [last[0], Math.max(last[1], sp[1]), 0];
      else merged.push(sp);
    }
    return merged;
  }
  /* Decode one key's weights: hash delta as varint, then one signed byte per form (a single byte when there
   * are two forms, the second being its negative). */
  Harfiyen.prototype._weights = function (e) {
    var n = e[0].length, blob = this.blob, pos = e[3], end = e[3] + e[4], w = new Map(), h = 0, v, j;
    while (pos < end) {
      var d = 0, shift = 0, b;
      do { b = blob[pos++]; d += (b & 127) * Math.pow(2, shift); shift += 7; } while (b >= 128);
      h += d;
      if (n === 2) {
        v = blob[pos++];
        if (v > 127) v -= 256;
        w.set(h, [v, -v]);
      } else {
        var vec = [];
        for (j = 0; j < n; j++) { v = blob[pos + j]; vec.push(v > 127 ? v - 256 : v); }
        pos += n;
        w.set(h, vec);
      }
    }
    e[5] = w;
    return w;
  };
  Harfiyen.prototype._choose = function (key, feats) {
    var e = this.ctx.get(key), n = e[0].length, sc = e[1].slice(), j;
    var w = e[5] !== null ? e[5] : this._weights(e);
    var mask = Math.pow(2, e[2]) - 1;
    for (var i = 0; i < feats.length; i++) {
      var v = w.get((featHash(feats[i]) & mask) >>> 0);
      if (v !== undefined) for (j = 0; j < n; j++) sc[j] += v[j];
    }
    var best = 0, second = -1;
    for (j = 1; j < n; j++) if (sc[j] > sc[best]) best = j;
    for (j = 0; j < n; j++) if (j !== best && (second < 0 || sc[j] > sc[second])) second = j;
    return [best, sc[best] - sc[second]];
  };
  Harfiyen.prototype._pattern = function (key) {
    var r = this.cache.get(key);
    if (r === undefined) {
      if (this.cache.size > 50000) this.cache.clear();
      r = patternWord(this.patterns, key);
      this.cache.set(key, r);
    }
    return r;
  };

  /* Is this lower-case form a spelling the data knows for its key? */
  Harfiyen.prototype._isSpelling = function (low) {
    var key = keyOf(low);
    if (this.ctx.has(key)) return this.ctx.get(key)[0].indexOf(low) >= 0;
    if (this.exceptions.has(key)) return this.exceptions.get(key) === low;
    return this.known.has(key) && this._pattern(key) === low;
  };
  /* ---- tidy: de/da and the apostrophe */
  var TIDY_TOKEN = /[A-Za-zçğıöşüÇĞİÖŞÜâîûÂÎÛ]+(?:['’][A-Za-zçğıöşüÇĞİÖŞÜâîûÂÎÛ]+)?|[.!?,;:…"”“()\n]|[0-9]+/g;
  var TIDY_PARTICLES = ['de', 'da', 'te', 'ta'], TIDY_HARD = 'fstkçşhp', TIDY_ENDS = '.!?…\n';
  var TIDY_SUFFIXES = ('nin nın nun nün in ın un ün da de ta te dan den tan ten nda nde ndan nden a e ya ye na ne ı i u ü yı yi yu yü ' +
    'nı ni nu nü la le yla yle daki deki taki teki ndaki ndeki dır dir dur dür tır tir tur tür').split(' ');
  /* Scores are sums of weights, 16 = one unit of log odds. Below the first limit nothing changes, between the two the change is marked;
   * between TIDY_ASK and TIDY_SPLIT the word stays ("oda") and is marked, the other spelling being offered ("o da"). */
  var TIDY_ASK = -8, TIDY_SPLIT = 16, TIDY_SPLIT_SURE = 64, TIDY_JOIN = 80, TIDY_JOIN_SURE = 112;
  /* [start, end, text, lower case without circumflex, is a word]; a line end inside a wrapped sentence is no token */
  function tidyTokens(text) {
    var out = [], m;
    TIDY_TOKEN.lastIndex = 0;
    while ((m = TIDY_TOKEN.exec(text)) !== null) {
      var t = m[0], s = m.index;
      if (t === '\n') {
        var p = out[out.length - 1], q = s + 1;
        while (q < text.length && ' \t\r'.indexOf(text[q]) >= 0) q++;
        if (p && isWrap(text, p[4] ? p[1] : p[0], q, s)) continue;
      }
      out.push([s, s + t.length, t, mapChars(trLower(t), CIRC_PLAIN), UPCHAR[t[0]] !== undefined || UPPER.indexOf(t[0]) >= 0]);
    }
    return out;
  }
  /* Features of "stem + d" (d: de da te ta) standing at token i; next: index of the token after it. Nothing beyond the end of the
   * sentence is looked at. tools/train_tidy.js trains with this very function. */
  function tidyFeatures(toks, i, stem, d, next) {
    var p1 = '^', p2 = '^', n1 = '^', n2 = '^';
    if (i > 0 && TIDY_ENDS.indexOf(toks[i - 1][3]) < 0) { p1 = toks[i - 1][3]; if (i > 1 && TIDY_ENDS.indexOf(toks[i - 2][3]) < 0) p2 = toks[i - 2][3]; }
    if (next < toks.length) {
      n1 = toks[next][3];
      if (TIDY_ENDS.indexOf(n1) < 0 && next + 1 < toks.length) n2 = toks[next + 1][3];
      if (n1 === '\n') n1 = '^';
      if (n2 === '\n') n2 = '^';
    }
    var v = lastVowel(stem), harm = ('aıou'.indexOf(v) >= 0) === (d[1] === 'a') ? 1 : 0;
    var k = harm + d[0] + (TIDY_HARD.indexOf(stem[stem.length - 1]) >= 0 ? 1 : 0), e2 = stem.slice(-2), e3 = stem.slice(-3);
    var c = (UPPER.indexOf(toks[i][2][0]) >= 0 ? 1 : 0) + (p1 === '^' ? 0 : 2);
    return ['b', 'k' + k, 's' + stem, '3' + e3, '2' + e2, '4' + stem.slice(-4), 'l' + Math.min(stem.length, 9), 'n' + n1, 'm' + n1.slice(0, 4),
      'o' + n1.slice(-3), 'N' + n2, 'O' + n2.slice(-3), 'p' + p1, 'q' + p1.slice(-3), 'P' + p2, 'c' + c + harm,
      'A' + stem + '|' + n1, 'B' + stem + '|' + p1, 'C' + e3 + '|' + n1.slice(-3), 'D' + e3 + '|' + n1, 'E' + e3 + '|' + p1.slice(-3),
      'F' + p1 + '|' + n1, 'G' + e2 + k + n1.slice(-2), 'I' + stem + '|' + n2.slice(-3), 'J' + stem + '|' + p1.slice(-2)];
  }
  /* Can this suffix follow this name (both lower case)? Vowel harmony, buffer letters, d/t; names in -l go their own way (Kemal'e, Kemal'in) */
  function suffixFits(name, suffix) {
    if (TIDY_SUFFIXES.indexOf(suffix) < 0) return false;
    var v = lastVowel(name), c = name[name.length - 1], sv = '', open = VOWELS.indexOf(c) >= 0;
    for (var i = 0; i < suffix.length && !sv; i++) if (VOWELS.indexOf(suffix[i]) >= 0) sv = suffix[i];
    if (v !== '-' && c !== 'l') {
      if (('aıou'.indexOf(v) >= 0) !== ('aıou'.indexOf(sv) >= 0)) return false;
      if ('ıiuü'.indexOf(sv) >= 0 && NARROW[v] !== sv) return false;
    }
    if (open ? VOWELS.indexOf(suffix[0]) >= 0 : (suffix[0] === 'y' || (suffix[0] === 'n' && suffix[1] !== 'd'))) return false;
    if (suffix[0] === 'd' || suffix[0] === 't') return (TIDY_HARD.indexOf(c) >= 0) === (suffix[0] === 't');
    return true;
  }

  /* Put back Turkish letters garbled by a wrong code page ("yanlýþ", "TÃ¼rkÃ§e"). Returns {text, count}: count = characters repaired.
   * A step of its own, before analyze: it can change the length of the text.
   * ý þ ð are real letters in Icelandic or Czech, so they are only replaced when at least half of the different
   * words that contain them become known Turkish words; every word with another foreign letter (é, á, æ, č...)
   * speaks against it with the weight of three. A word with other foreign letters is never touched. */
  Harfiyen.prototype.repair = function (text) {
    var count = 0, spots = [], good = 0, total = 0, seen = new Set(), m;
    text = text.replace(UTF8_READ_RE, function (g) { count++; return UTF8_READ[g]; });
    LATIN_WORD.lastIndex = 0;
    while ((m = LATIN_WORD.exec(text)) !== null) {
      var w = m[0], nw = mapChars(w, WESTERN);
      var turkish = WHOLE_WORD.test(nw);
      if (w.length > 1 && !seen.has(w)) {
        seen.add(w);
        if (nw === w) total += turkish ? 0 : 3;
        else { total++; if (turkish && this._isSpelling(trLower(nw))) good++; }
      }
      if (turkish && nw !== w) spots.push([m.index, m.index + w.length, nw]);
    }
    if (good === 0 || good * 2 < total) return { text: text, count: count };
    var out = '', pos = 0;
    for (var i = 0; i < spots.length; i++) {
      var s = spots[i][0], e = spots[i][1], r = spots[i][2];
      for (var k = 0; k < r.length; k++) if (r[k] !== text[s + k]) count++;
      out += text.slice(pos, s) + r;
      pos = e;
    }
    return { text: out + text.slice(pos), count: count };
  };

  /* The form of an everyday verb spelling ("sikiliyom" -> "sıkılıyom"), or null when it is not one. */
  Harfiyen.prototype._spoken = function (key) {
    for (var i = 0; i < SPOKEN.length; i++) {
      var end = SPOKEN[i][0];
      if (!(key.length > end.length + 1 && key.slice(-end.length) === end)) continue;
      var stem = key.slice(0, -end.length), tries = [stem];
      if (end[0] === 'c' && 'iu'.indexOf(stem[stem.length - 1]) >= 0) tries.push(stem.slice(0, -1));   /* "yapicam": yapacağım with a vowel of its own */
      for (var j = 0; j < tries.length; j++) {
        var st = tries[j], full = st + SPOKEN[i][1], f;
        if (this.ctx.has(full)) continue;
        if (this.exceptions.has(full)) f = this.exceptions.get(full);
        else if (this.known.has(full)) f = this._pattern(full);
        else continue;
        f = f.slice(0, st.length);
        if (st !== stem) {
          f += NARROW[lastVowel(f)] || stem[stem.length - 1];
          if (keyOf(f) !== stem) continue;
        }
        return f + end;
      }
      return null;
    }
    return null;
  };

  /* Returns {text, words}. words: one entry per changed or unsure word:
   * {start, end, original, restored, unsure, level (0 = not marked, 1 = worth a look, 2 = close to a coin flip), alternatives}. */
  Harfiyen.prototype.analyze = function (text, force, circumflex) {
    /* a word broken at a line end ("duzel-\ntilmis", as in text copied from a PDF) is restored as one word */
    var cut = [], j, k;
    for (j = 1; j < text.length - 2; j++) {
      if (text[j] === '-' && text[j + 1] === '\n' && LOWER_LETTERS.indexOf(text[j - 1]) >= 0 && LOWER_LETTERS.indexOf(text[j + 2]) >= 0) cut.push(j);
    }
    if (!cut.length) return this._analyze(text, force, circumflex);
    var pos = [], prev = 0, joined = '';
    for (j = 0; j < cut.length; j++) { for (k = prev; k < cut[j]; k++) pos.push(k); prev = cut[j] + 2; }
    for (k = prev; k < text.length; k++) pos.push(k);
    for (j = 0; j < pos.length; j++) joined += text[pos[j]];
    var r = this._analyze(joined, force, circumflex), out = text.split(''), words = [];
    for (j = 0; j < r.text.length; j++) out[pos[j]] = r.text[j];
    for (j = 0; j < r.words.length; j++) {
      var x = r.words[j], s = pos[x.start], e = pos[x.end - 1] + 1, inner = pos.slice(x.start, x.end), alts = [];
      for (var a = 0; a < x.alternatives.length; a++) {
        var b = '', q = 0;
        for (var p = s; p < e; p++) { if (inner[q] === p) { b += x.alternatives[a][q]; q++; } else b += text[p]; }
        alts.push(b);
      }
      words.push({ start: s, end: e, original: text.slice(s, e), restored: out.slice(s, e).join(''), unsure: x.unsure, level: x.level, alternatives: alts });
    }
    return { text: out.join(''), words: words };
  };
  Harfiyen.prototype._analyze = function (text, force, circumflex) {
    var toks = [], keys = [], m, i;
    WORD.lastIndex = 0;
    while ((m = WORD.exec(text)) !== null) { toks.push([m.index, m.index + m[0].length, m[0]]); keys.push(keyOf(m[0])); }
    var sents = sentences(text, toks), seg = [], loOf = [], hiOf = [];
    if (force) for (i = 0; i < toks.length; i++) seg.push(0); else seg = segments(toks, keys, sents);
    for (i = 0; i < sents.length; i++) for (var t2 = sents[i][0]; t2 < sents[i][1]; t2++) { loOf.push(sents[i][0]); hiOf.push(sents[i][1]); }
    var skips = skipSpans(text), si = 0, plain = [];   /* plain: tokens that are Turkish words (not skipped, not foreign) */
    var out = text.split(''), words = [], prevForm = null, ntext = text.length;
    for (i = 0; i < toks.length; i++) {
      var s = toks[i][0], e = toks[i][1], w = toks[i][2], key = keys[i];
      var form = null, unsure = false, level = 1, alts = [];
      while (si < skips.length && skips[si][1] <= s) si++;
      var skipped = si < skips.length && skips[si][0] <= s;
      var dotted = skipped && skips[si][2] === 1 && seg[i] === 0 && !force;
      var foreign = (s > 0 && isAlpha(text[s - 1])) || (e < ntext && isAlpha(text[e]));
      if (!(skipped || foreign || seg[i] === 2)) plain.push(i);
      if (dotted) {
        /* a capital initial inside "A.S." or "S.U.K." may stand for Ç İ Ö Ş Ü: marked for a look; */
        /* the two abbreviations of DOTTED_TR are restored (still marked: they can be a person's initials) */
        if (INITIALS.indexOf(w) >= 0) {
          var da = skips[si][0], fix = DOTTED_TR[text.slice(da, skips[si][1]).replace(/[.,;:!?)]+$/, '')];
          form = trLower(fix !== undefined ? fix[s - da] : w);
          unsure = true;
          level = 2;
          alts = [form !== key ? key : TOGGLE[key]];
        }
      } else if (skipped || foreign || seg[i] === 2 || hasAny(w, TR_CHARS) || !hasAny(key, AMBIGUOUS) || hasAny(key, FOREIGN_LETTERS)) {
        /* leave as typed */
      } else if (this.user.has(key)) {
        form = this.user.get(key);
      } else if (seg[i] === 1) {
        /* sentence already has Turkish letters: touch a word only if its plain spelling is not a word at all */
        /* (names are left alone: a capitalised word that looks wrong is usually foreign) */
        if (w.length > 1 && UPPER.indexOf(w[0]) < 0 && !this.ctx.has(key)) {
          if (this.exceptions.has(key)) form = this.exceptions.get(key);
          else if (this.known.has(key)) form = this._pattern(key);
        }
      } else if (w.length === 1 && gluedStem(text, toks, i) === null) {
        /* a single letter stays as typed; a capital initial ("S." may stand for "Ş.") is marked for a look */
        if (INITIALS.indexOf(w) >= 0 && e < ntext && text[e] === '.') {
          form = trLower(w);
          unsure = true;
          level = 2;
          alts = [form === key ? TOGGLE[key] : key];
        }
      } else if (this.ctx.has(key)) {
        var forms = this.ctx.get(key)[0];
        var ch = this._choose(key, features(text, toks, keys, i, i > loOf[i] ? prevForm : null, loOf[i], hiOf[i]));
        form = forms[ch[0]];
        unsure = ch[1] < this.unsureMargin;
        if (ch[1] < this.doubtMargin) level = 2;
        for (var j = 0; j < forms.length; j++) if (j !== ch[0]) alts.push(forms[j]);
      } else if (this.exceptions.has(key)) {
        form = this.exceptions.get(key);
      } else {
        var known = this.known.has(key), spoken = known ? null : this._spoken(key);
        if (spoken !== null && !allUpper(w)) {
          form = spoken;
        } else if (!known && w.length > 1 && allUpper(w)) {
          /* unknown word in capitals: an abbreviation or a code, leave it */
        } else if (!known && ENGLISH_LOOK.test(key)) {
          /* unknown word that looks English: leave it */
        } else {
          form = this._pattern(key);
          if (!known) { unsure = true; if (form !== key) alts = [key]; }
        }
      }
      if (form !== null && form.length === e - s) {
        var nw = recase(w, form);
        if (nw !== w || unsure) words.push({ start: s, end: e, original: w, restored: nw, unsure: unsure, level: unsure ? level : 0, alternatives: alts });
        for (var c = 0; c < nw.length; c++) out[s + c] = nw[c];
        prevForm = form;
      } else {
        prevForm = trLower(w);
      }
    }
    if (!force) words = this._partial(text, out, words);
    if (circumflex) words = this._circumflex(toks, plain, out, words);
    return { text: out.join(''), words: words };
  };
  /* Opt-in: write â î û where careful writers do (hâlâ, kâğıt, askerî); where the plain spelling is also
   * a different word (hala, kar) the circumflex form is only offered as an alternative. */
  Harfiyen.prototype._circumflex = function (toks, plain, out, words) {
    var byStart = new Map(), i, k;
    for (i = 0; i < words.length; i++) byStart.set(words[i].start, words[i]);
    for (var n = 0; n < plain.length; n++) {
      var t = toks[plain[n]], s = t[0], e = t[1], cur = out.slice(s, e).join(''), low = trLower(cur);
      var f = this.circ.get(low), ask = f === undefined ? this.circAsk.get(low) : undefined;
      if (f === undefined && ask === undefined) continue;
      var x = byStart.get(s);
      if (x === undefined) { x = { start: s, end: e, original: t[2], restored: cur, unsure: false, level: 0, alternatives: [] }; byStart.set(s, x); }
      if (f !== undefined) {
        var nw = recase(cur, f);
        for (k = 0; k < nw.length; k++) out[s + k] = nw[k];
        x.restored = nw;
        var had = x.alternatives.indexOf(low) >= 0;
        x.alternatives = x.alternatives.filter(function (a) { return a !== f; }).concat(had ? [] : [low]);
      } else {
        x.unsure = true;
        x.level = Math.max(x.level, 1);
        if (x.alternatives.indexOf(ask) < 0) x.alternatives = x.alternatives.concat([ask]);
      }
    }
    return Array.from(byStart.keys()).sort(function (p, q) { return p - q; }).map(function (p) { return byStart.get(p); });
  };
  /* Text typed on a keyboard that lacks some Turkish letters (a German keyboard has ö ü but no ç ğ ı ş):
   * restore the text as if typed in plain letters, and where that changes a letter whose Turkish twin the
   * writer never typed anywhere, take the change; every letter the writer did type stays as typed. */
  Harfiyen.prototype._partial = function (text, out, words) {
    var folded = mapChars(text, PLAIN);
    if (folded === text) return words;
    var cand = this.analyze(folded).words, want = {}, i, k, x, s, r;
    for (i = 0; i < cand.length; i++) {
      x = cand[i];
      if (x.unsure) continue;
      s = x.start; r = x.restored;
      for (k = 0; k < r.length; k++) if (r[k] !== text[s + k] && text[s + k] === folded[s + k]) want[TOGGLE[FOLD[r[k]]]] = true;
    }
    var missing = {}, any = false;
    for (var c in want) if (!hasAny(text, KEYS_OF[c])) { missing[c] = true; any = true; }
    if (!any) return words;
    var byStart = new Map();
    for (i = 0; i < words.length; i++) byStart.set(words[i].start, words[i]);
    for (i = 0; i < cand.length; i++) {
      x = cand[i]; s = x.start; r = x.restored;
      var e = x.end, free = [], cur = out.slice(s, e).join(''), nw = '';
      for (k = s; k < e; k++) {
        var t = text[k];
        free.push(t === folded[k] && missing[TOGGLE[FOLD[t] !== undefined ? FOLD[t] : t]] === true);
        nw += free[k - s] ? r[k - s] : out[k];
      }
      if (nw === cur) continue;
      for (k = 0; k < nw.length; k++) out[s + k] = nw[k];
      var lowNw = trLower(nw), alts = [];
      for (var a = 0; a < x.alternatives.length; a++) {
        var alt = x.alternatives[a], mm = '';
        for (k = 0; k < e - s; k++) mm += free[k] ? alt[k] : lowNw[k];
        if (mm !== lowNw && alts.indexOf(mm) < 0) alts.push(mm);
      }
      byStart.set(s, { start: s, end: e, original: text.slice(s, e), restored: nw, unsure: x.unsure, level: x.level, alternatives: alts });
    }
    return Array.from(byStart.keys()).sort(function (p, q) { return p - q; }).map(function (p) { return byStart.get(p); });
  };
  Harfiyen.prototype.restore = function (text, force, circumflex) { return this.analyze(text, force, circumflex).text; };

  /* The text of a file of unknown encoding (bytes: Uint8Array): by its byte order mark, else UTF-8, else Turkish Windows (1254). */
  function decodeBytes(bytes) {
    if (bytes[0] === 0xff && bytes[1] === 0xfe) return new TextDecoder('utf-16le').decode(bytes);
    if (bytes[0] === 0xfe && bytes[1] === 0xff) return new TextDecoder('utf-16be').decode(bytes);
    try { return new TextDecoder('utf-8', { fatal: true }).decode(bytes); }
    catch (e) { return new TextDecoder('windows-1254').decode(bytes); }
  }

  Object.assign(Harfiyen.prototype, {
    /* Opt-in, after analyze: what a fast typist leaves out. Puts the separate word de/da apart ("bende geldim" -> "ben de geldim"),
     * joins the suffix ("ev de kaldim" -> "evde"), writes the apostrophe after a name ("Ankarada" -> "Ankara'da").
     * Expects text whose Turkish letters are right. Returns {text, words}; words as in analyze, start and end being positions
     * in the given text, but "restored" can be longer or shorter than the original. Where the sentence does not decide, nothing changes. */
    tidy: function (text) {
      var words = [], toks = tidyTokens(text), i, k, si = 0, skips = skipSpans(text), flags = {}, wt = [], m;
      if (!this.tidyWeights) return { text: text, words: words };
      WORD.lastIndex = 0;
      while ((m = WORD.exec(text)) !== null) wt.push([m.index, m.index + m[0].length, m[0]]);
      var seg = segments(wt, wt.map(function (t) { return keyOf(t[2]); }), sentences(text, wt));
      for (i = 0; i < wt.length; i++) if (seg[i] === 2) flags[wt[i][0]] = true;
      for (i = 0; i < toks.length; i++) {
        var s = toks[i][0], e = toks[i][1], w = toks[i][2], lw = toks[i][3];
        while (si < skips.length && skips[si][1] <= s) si++;
        if (!toks[i][4] || flags[s] || (si < skips.length && skips[si][0] < e) || hasAny(w, APOS) || hasAny(keyOf(w), FOREIGN_LETTERS) ||
          (s > 0 && isAlpha(text[s - 1])) || (e < text.length && isAlpha(text[e])) || this.user.has(keyOf(w))) continue;
        var nx = toks[i + 1], z, r = null, unsure = false, alts = [], end = e;
        if (nx && text.slice(e, nx[0]) === ' ' && TIDY_PARTICLES.indexOf(nx[3]) >= 0 && w.length > 1 && TIDY_PARTICLES.indexOf(lw) < 0 && !/^[-'’]/.test(text.slice(nx[1]))) {
          /* "ev de", "kitap ta" */
          var hard = TIDY_HARD.indexOf(lw[lw.length - 1]) >= 0, odd = nx[3][0] === 't';
          if (odd && !hard) continue;
          z = this._tidyScore(toks, i, lw, 'd' + nx[3][1], i + 2);
          var upper = nx[2] !== nx[3], d = lastVowel(lw), back = d === '-' ? nx[3][1] === 'a' : 'aıou'.indexOf(d) >= 0;
          var suffix = (hard ? 't' : 'd') + (back ? 'a' : 'e'), apart = w + ' ' + (upper ? nx[2].replace('T', 'D') : 'd' + nx[2][1]);
          var glued = w + (this.tidyNames.has(w) ? "'" : '') + (upper ? suffix.toUpperCase() : suffix);
          var strange = UPPER.indexOf(w[0]) >= 0 && !allUpper(w) && !this.tidyNames.has(w) && i > 0 && TIDY_ENDS.indexOf(toks[i - 1][3]) < 0;   /* a name not in the list */
          if (z < -TIDY_JOIN && !strange) {
            if (this.tidyNames.has(w)) { r = text.slice(s, nx[1]); unsure = true; alts = [glued]; }     /* "Selin de orada": a name keeps what was typed */
            else { r = glued; unsure = z > -TIDY_JOIN_SURE; alts = [apart]; }
          }
          else if (odd && z > TIDY_SPLIT) { r = apart; unsure = z < TIDY_SPLIT_SURE; alts = [glued]; }
          end = nx[1];
          i++;
        } else {
          var cut = this._nameCut(w), part = w.length > 2 && TIDY_PARTICLES.indexOf(lw.slice(-2)) >= 0;
          if (part) {
            z = this._tidyScore(toks, i, lw.slice(0, -2), lw.slice(-2), i + 1);
            var sep = w.slice(0, -2) + ' ' + (w[w.length - 2] === 'T' ? 'D' : w[w.length - 2] === 't' ? 'd' : w[w.length - 2]) + w[w.length - 1];
            if (cut === w.length - 2) {
              var ap = w.slice(0, cut) + "'" + w.slice(cut);
              r = z > 0 ? sep : ap; alts = [z > 0 ? ap : sep]; unsure = Math.abs(z) < TIDY_SPLIT_SURE;
            } else if (cut > 0) r = w.slice(0, cut) + "'" + w.slice(cut);
            else if (z > TIDY_SPLIT) { r = sep; unsure = z < TIDY_SPLIT_SURE; alts = [w]; }
            else if (z > TIDY_ASK) { r = w; unsure = true; alts = [sep]; }
          } else if (cut > 0) r = w.slice(0, cut) + "'" + w.slice(cut);
        }
        if (r !== null) words.push({ start: s, end: end, original: text.slice(s, end), restored: r, unsure: unsure, level: unsure ? 1 : 0, alternatives: alts });
      }
      var out = '', pos = 0;
      for (k = 0; k < words.length; k++) { out += text.slice(pos, words[k].start) + words[k].restored; pos = words[k].end; }
      return { text: out + text.slice(pos), words: words };
    },
    /* > 0: the particle "de" (also, too); < 0: the suffix "-de" (in, at) */
    _tidyScore: function (toks, i, stem, d, next) {
      var f = tidyFeatures(toks, i, stem, d, next), w = this.tidyWeights, z = 0;
      for (var j = 0; j < f.length; j++) { var v = w[featHash(f[j]) & (w.length - 1)]; z += v > 127 ? v - 256 : v; }
      return z;
    },
    /* Where the apostrophe of a name belongs ("Ankarada" -> 6), or 0 */
    _nameCut: function (w) {
      var m = /^([A-ZÇĞİÖŞÜ]{2,})([a-zçğıöşü]+)$/.exec(w);
      if (m) return TIDY_SUFFIXES.indexOf(m[2]) >= 0 ? m[1].length : 0;         /* "TBMMnin" */
      if (UPPER.indexOf(w[0]) < 0 || this.tidyNot.has(w)) return 0;
      for (var n = w.length - 1; n >= 2; n--) if (this.tidyNames.has(w.slice(0, n)) && suffixFits(trLower(w.slice(0, n)), w.slice(n))) return n;
      return 0;
    }
  });

  function defaultData() {
    if (root && root.HARFIYEN_DATA) return root.HARFIYEN_DATA;
    if (typeof module !== 'undefined' && module.exports && typeof require === 'function') return require('./harfiyen-data.js');
    return null;
  }
  var shared = null;
  function engine() { if (!shared) shared = new Harfiyen(); return shared; }
  var api = {
    Harfiyen: Harfiyen,
    keyOf: keyOf,
    recase: recase,
    _tidy: { tokens: tidyTokens, features: tidyFeatures, fits: suffixFits, suffixes: TIDY_SUFFIXES, particles: TIDY_PARTICLES, hash: featHash },   /* for tools/train_tidy.js */
    tidy: function (text) { return engine().tidy(text); },
    decodeBytes: decodeBytes,
    repair: function (text) { return engine().repair(text); },
    restore: function (text, force, circumflex) { return engine().restore(text, force, circumflex); },
    analyze: function (text, force, circumflex) { return engine().analyze(text, force, circumflex); }
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.harfiyen = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
