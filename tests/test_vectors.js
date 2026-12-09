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
  assert.strictEqual(h.restore(v.in, !!v.force, !!v.circumflex), v.out, v.in);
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
console.log('ok: ' + vec.length + ' vectors');
