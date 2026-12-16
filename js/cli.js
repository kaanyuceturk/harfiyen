#!/usr/bin/env node
/* Command line: harfiyen [--force] [--mark] [--circumflex] [--repair] [--tidy] [--words FILE] [text ...]   (reads standard input when no text is given) */
'use strict';
var fs = require('fs');
var harfiyen = require('./harfiyen.js');
var args = process.argv.slice(2), force = false, mark = false, circ = false, repair = false, tidy = false, wordsFile = null, text = [];
for (var i = 0; i < args.length; i++) {
  if (args[i] === '--force') force = true;
  else if (args[i] === '--mark') mark = true;
  else if (args[i] === '--circumflex') circ = true;
  else if (args[i] === '--repair') repair = true;   // letters garbled by a wrong code page; input may be UTF-8, UTF-16 or Turkish Windows
  else if (args[i] === '--tidy') tidy = true;       // de/da apart or joined, apostrophe after names
  else if (args[i] === '--words') wordsFile = args[++i];
  else if (args[i] === '-h' || args[i] === '--help') { console.log('harfiyen [--force] [--mark] [--circumflex] [--repair] [--tidy] [--words FILE] [text ...]'); process.exit(0); }
  else text.push(args[i]);
}
var h = new harfiyen.Harfiyen();
if (wordsFile) h.addWords(fs.readFileSync(wordsFile, 'utf8').split('\n'));
function run(t) {
  if (repair) t = h.repair(t).text;
  var r = h.analyze(t, force, circ), out = r.text;
  if (mark) for (var j = r.words.length - 1; j >= 0; j--) if (r.words[j].unsure) out = out.slice(0, r.words[j].end) + '?' + out.slice(r.words[j].end);
  return tidy ? h.tidy(out).text : out;
}
if (text.length) console.log(run(text.join(' ')));
else process.stdout.write(run(repair ? harfiyen.decodeBytes(fs.readFileSync(0)) : fs.readFileSync(0, 'utf8')));
