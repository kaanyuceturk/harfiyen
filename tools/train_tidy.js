/* Train the opt-in tidy step (de/da written apart or not, apostrophe after names).
 *   python3 -I tools/tidy_data.py prep <workdir>      held-out list and Tatoeba sentences for this script
 *   node --max-old-space-size=12000 tools/train_tidy.js <workdir>   -> <workdir>/model/tidy.json
 *   python3 -I tools/tidy_data.py add <workdir>       puts it into both shipped data files
 * de/da: one logistic regression over hashed features, from edited text: "X de" = particle, "Xde" / "X'de" = suffix. It uses
 * tidyTokens / tidyFeatures of js/harfiyen.js. Names: words that are followed by an apostrophe in most of their suffixed uses. */
'use strict';
const fs = require('fs'), path = require('path'), rl = require('readline');
const W = process.argv[2], BITS = +process.argv[3] || 17, EPOCHS = 3, SCALE = 16, EVERYDAY = 3, NAME_MIN = 10, NAME_RATE = 0.8;
const T = require(path.join(__dirname, '..', 'js', 'harfiyen.js'))._tidy;
const CORPORA = ['tur_news_2020_1M', 'tur_news_2023_1M', 'tur-tr_web_2019_1M', 'tur_wikipedia_2021_1M'];
/* offices and firms take no apostrophe (TDK), though newspapers often write one */
const OFFICE = /(Bankası|Üniversitesi|Belediyesi|Mahkemesi|Bakanlığı|Müdürlüğü|Meclisi|Vakfı|Konfederasyonu|Federasyonu|Kurulu|Kurumu|Derneği|Başkanlığı|Partisi|Birliği|Dairesi|Enstitüsü|Fakültesi|Senato|Lisesi|Hastanesi|Bakanlık|Belediye|Meclis|Kızılay|Meteoroloji|Emniyet|Mahkeme|Üniversite)$/;
const D = 1 << BITS, w = new Float32Array(D), g2 = new Float32Array(D).fill(1e-6), X = [], Y = [];
const count = { name: new Map(), pair: new Map(), cap: new Map(), low: new Map() };
const inc = (m, k) => m.set(k, (m.get(k) || 0) + 1);

function learn(text) {
  const t = T.tokens(text);
  for (let i = 0; i < t.length; i++) {
    if (!t[i][4]) continue;
    const raw = t[i][2], l = t[i][3], q = raw.search(/['’]/), cap = raw[0] !== l[0];
    if (q > 0) { if (cap && raw.slice(q + 1) === l.slice(q + 1)) { inc(count.name, raw.slice(0, q)); inc(count.pair, raw.slice(0, q) + "'" + raw.slice(q + 1)); } }
    else inc(cap ? count.cap : count.low, raw);
    const n = t[i + 1];
    let f = null, y = 0;
    if (q < 0 && n && (n[2] === 'de' || n[2] === 'da') && T.particles.indexOf(l) < 0) { f = T.features(t, i, l, n[2], i + 2); y = 1; }
    else if (q > 0 && T.particles.indexOf(l.slice(q + 1)) >= 0) f = T.features(t, i, l.slice(0, q), l.slice(q + 1), i + 1);
    else if (q < 0 && l.length >= 3 && T.particles.indexOf(l.slice(-2)) >= 0) f = T.features(t, i, l.slice(0, -2), l.slice(-2), i + 1);
    if (f) { X.push(Uint32Array.from(f, s => T.hash(s) & (D - 1))); Y.push(y); }
  }
}
function pack(words) {            /* front-coded, as in build_data.py */
  let prev = '';
  return words.slice().sort((a, b) => a < b ? -1 : 1).map(v => { let n = 0; while (n < prev.length && n < v.length && prev[n] === v[n]) n++; prev = v; return String.fromCharCode(48 + n) + v.slice(n); }).join('\n');
}
function names() {
  const lower = s => T.tokens(s)[0] ? T.tokens(s)[0][3] : s, get = (m, k) => m.get(k) || 0, list = new Set(), not = new Set();
  for (const [n, c] of count.name) {
    if (c < NAME_MIN || n.length < 2 || OFFICE.test(n)) continue;
    let ap = 0, joined = 0;
    for (const s of T.suffixes) if (T.fits(lower(n), s)) { ap += get(count.pair, n + "'" + s); if (s.length > 1) joined += get(count.cap, n + s); }
    if (ap >= NAME_MIN && ap / (ap + joined) >= NAME_RATE) list.add(n);
  }
  const splits = v => T.suffixes.filter(s => v.endsWith(s) && v.length - s.length >= 2 && list.has(v.slice(0, -s.length)) && T.fits(lower(v.slice(0, -s.length)), s));
  const up = v => (v[0] === 'i' ? 'İ' : v[0] === 'ı' ? 'I' : v[0].toUpperCase()) + v.slice(1);
  for (const [v, n] of [...count.cap, ...[...count.low].map(([a, b]) => [up(a), b])]) {
    if (not.has(v) || v.length < 3) continue;
    const total = get(count.cap, v) + get(count.low, lower(v));
    for (const s of splits(v)) if (total > 0.5 * get(count.pair, v.slice(0, -s.length) + "'" + s) + 1) { not.add(v); break; }
  }
  for (const n of list) if (splits(n).length) not.add(n);      /* "Selin" is a name itself, not Sel'in */
  return { list: [...list], not: [...not] };
}
(async () => {
  const inp = JSON.parse(fs.readFileSync(W + '/model/tidy_in.json', 'utf8')), held = new Set(inp.held), seen = new Set();
  const key = s => T.hash(s.toLowerCase().replace(/[^a-zçğıöşü]/g, ''));
  for (let k = 0; k < EVERYDAY; k++) inp.train.forEach(learn);      /* conversational sentences are scarce */
  for (const c of CORPORA) {
    for await (const line of rl.createInterface({ input: fs.createReadStream(path.join(W, 'data_leipzig', c, c, c + '-sentences.txt')) })) {
      const s = line.slice(line.indexOf('\t') + 1), h = key(s);
      if (seen.has(h) || held.has(h)) continue;
      seen.add(h); learn(s);
    }
  }
  const N = X.length, order = Uint32Array.from({ length: N }, (_, i) => i);
  let seed = 7;
  const rnd = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
  for (let ep = 0; ep < EPOCHS; ep++) {
    let loss = 0;
    for (let i = N - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)), q = order[i]; order[i] = order[j]; order[j] = q; }
    for (let q = 0; q < N; q++) {
      const a = X[order[q]], y = Y[order[q]];
      let z = 0;
      for (const k of a) z += w[k];
      const p = 1 / (1 + Math.exp(-z)), g = p - y;
      loss -= Math.log(Math.max(1e-9, y ? p : 1 - p));
      for (const k of a) { const gg = g + 1e-6 * w[k]; g2[k] += gg * gg; w[k] -= 0.15 * gg / Math.sqrt(g2[k]); }
    }
    console.log('epoch', ep, 'examples', N, 'loss', (loss / N).toFixed(4));
  }
  const nm = names(), bytes = Buffer.from(Int8Array.from(w, x => Math.max(-127, Math.min(127, Math.round(SCALE * x)))).buffer);
  const out = { w: bytes.toString('base64'), names: pack(nm.list), not: pack(nm.not) };
  fs.writeFileSync(W + '/model/tidy.json', JSON.stringify(out));
  console.log('names', nm.list.length, 'exceptions', nm.not.length, 'bytes', JSON.stringify(out).length);
})();
