/* JavaScript side of the shared examples.  Run: node tests/test_vectors.js */
'use strict';
var fs = require('fs'), path = require('path'), assert = require('assert');
var root = path.dirname(__dirname);
var harfiyen = require(path.join(root, 'js', 'harfiyen.js'));
var vec = JSON.parse(fs.readFileSync(path.join(root, 'spec', 'vectors.json'), 'utf8')).vectors;
assert.ok(vec.length > 20);
var base = new harfiyen.Harfiyen();
vec.forEach(function (v) {
  var h = base;
  if (v.words) { h = new harfiyen.Harfiyen(); h.addWords(v.words); }
  var t = h.restore(v.repair ? h.repair(v.in).text : v.in, !!v.force, !!v.circumflex);
  assert.strictEqual(v.tidy ? h.tidy(t).text : t, v.out, v.in);
});
var t = "Su kitabi bana ver, cunku 2024'un sonu geldi.";
var r = base.analyze(t);
assert.strictEqual(r.text.length, t.length);
r.words.forEach(function (w) {
  assert.strictEqual(t.slice(w.start, w.end), w.original);
  assert.strictEqual(r.text.slice(w.start, w.end), w.restored);
  assert.strictEqual(harfiyen.keyOf(w.restored), harfiyen.keyOf(w.original));
});
var r2 = base.analyze('Dedem gecen yil oldu.');
assert.ok(r2.words.some(function (w) { return w.unsure && [w.restored].concat(w.alternatives).indexOf('oldu') >= 0; }));
assert.strictEqual(harfiyen.decodeBytes(new Uint8Array(Buffer.from('Işık', 'utf8'))), 'Işık');
assert.strictEqual(harfiyen.decodeBytes(new Uint8Array([0x49, 0xfe, 0xfd, 0x6b])), 'Işık');          // Turkish Windows
assert.strictEqual(harfiyen.decodeBytes(new Uint8Array([0xff, 0xfe, 0x31, 0x01])), 'ı');             // UTF-16
console.log('ok: ' + vec.length + ' vectors');
