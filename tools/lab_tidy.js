/* Measure the tidy step on the DEV sets: node tools/lab_tidy.js <workdir> <sentences.json: {set: [sentence]}> [show]
 * "hasty" = the same sentence without Turkish letters, with every de/da glued to the word before it and no apostrophes;
 * it goes through restore and tidy. Scored per place: particle de/da, suffix -de/-da, apostrophe. */
'use strict';
const fs = require('fs'), path = require('path');
const H = require(path.join(__dirname, '..', 'js', 'harfiyen.js')), h = new H.Harfiyen();
const sets = JSON.parse(fs.readFileSync(process.argv[3], 'utf8')), show = +process.argv[4] || 0;
const ASC = { 'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u', 'Ç': 'C', 'Ğ': 'G', 'İ': 'I', 'Ö': 'O', 'Ş': 'S', 'Ü': 'U' };
const asc = s => s.replace(/[çğıöşüÇĞİÖŞÜ]/g, c => ASC[c]);
const glue = s => s.replace(/([A-Za-zçğıöşüÇĞİÖŞÜ]{2,}) (d[ea])(?![A-Za-zçğıöşüÇĞİÖŞÜ'’])/g, '$1$2').replace(/([A-Za-zçğıöşüÇĞİÖŞÜ])['’](?=[a-zçğıöşü])/g, '$1');
const apart = s => s.replace(/([a-zçğıöşü]{2,})([dt][ea])(?![A-Za-zçğıöşüÇĞİÖŞÜ'’])/g, '$1 $2');
for (const name in sets) {
  const S = sets[name]; let words = 0, touched = 0, marked = 0, asked = 0; const bad = [], st = { de: [0, 0, 0], ap: [0, 0] }, all = [0, 0, 0];
  for (const s0 of S) {
    const s = s0.replace(/’/g, "'");
    words += (s.match(/[A-Za-zçğıöşüÇĞİÖŞÜ]+/g) || []).length;
    const r = h.tidy(s); const ch = r.words.filter(x => x.restored !== x.original); touched += ch.length; marked += ch.filter(x => x.unsure).length; asked += r.words.length - ch.length;
    for (const x of ch) bad.push(x.original + ' => ' + x.restored + (x.unsure ? '?' : '') + '   [' + s.slice(Math.max(0, x.start - 30), x.end + 30) + ']');
    const q = glue(s); if (q === s) continue;
    const restored = h.restore(asc(q)), t = h.tidy(restored).text;
    all[0]++; if (restored === s) all[1]++; if (t === s) all[2]++;
    const c = (x, re) => (x.match(re) || []).length, DE = / d[ea](?![A-Za-zçğıöşüÇĞİÖŞÜ'’])/g, AP = /[A-Za-zçğıöşüÇĞİÖŞÜ]'[a-zçğıöşü]/g;
    const d0 = c(s, DE), d1 = c(t, DE); st.de[0] += d0; st.de[1] += Math.min(d0, d1); st.de[2] += Math.max(0, d1 - d0);
    const a0 = c(s, AP), a1 = c(t, AP); st.ap[0] += a0; st.ap[1] += Math.min(a0, a1);
  }
  console.log('== ' + name + ': correct text ' + words + ' words, changed ' + touched + ' (' + marked + ' marked), left but marked ' + asked + ', unmarked ' + (100 * (touched - marked) / words).toFixed(3) + '%');
  console.log('   hasty text: particle de/da found ' + (100 * st.de[1] / st.de[0]).toFixed(1) + '% of ' + st.de[0] + ' (too many ' + st.de[2] + ')  apostrophes ' + (100 * st.ap[1] / st.ap[0]).toFixed(1) + '% of ' + st.ap[0] +
    '  whole sentence right ' + (100 * all[1] / all[0]).toFixed(1) + '% -> ' + (100 * all[2] / all[0]).toFixed(1) + '% of ' + all[0]);
  if (show) console.log('   ' + bad.filter((_, i) => i % Math.max(1, Math.floor(bad.length / show)) === 0).join('\n   '));
}
