/* Lists every text the game can speak, with pinyin when known. Output: JSON on stdout.
 * Used by tools/build_audio.py to build the recorded-voice files.  usage: node tools/list_texts.js */
'use strict';
require('../src/js/data.js'); require('../src/js/phrases.js'); require('../src/js/phrases2.js'); require('../src/js/hanzi-data.js');
var MD = globalThis.MD, out = {};
function strip(t) { return t.replace(/[，。？！、…\s]/g, ''); }
function add(text, py) {
  var key = strip(text);
  if (!key) { return; }
  var syl = py ? py.split(' ').filter(Boolean) : null;
  if (syl && syl.length !== Array.from(key).length) { syl = null; }
  if (!out[key] || (!out[key].py && syl)) { out[key] = { text: text, key: key, py: syl }; }
}
MD.PHRASES.forEach(function (p) { add(p.hz, p.py); });
MD.CONVOS.forEach(function (d) { d.turns.forEach(function (t) { add(t.say.hz, t.say.py); t.replies.forEach(function (r) { add(r.hz, r.py); }); }); });
MD.BUILD.forEach(function (b) { add(b.words.map(function (w) { return w.hz; }).join(''), b.words.map(function (w) { return w.py; }).join(' ')); });
MD.PICKS.forEach(function (d) { d.options.forEach(function (o) { add(o.hz, o.py); }); });
MD.GRAMMAR.forEach(function (g) { g.rows.forEach(function (r) { add(r.hz, r.py); }); });
MD.MANNERS.forEach(function (m) { add(m.hz, m.py); });
Object.keys(MD.ALTS).forEach(function (k) { add(MD.ALTS[k].hz, MD.ALTS[k].py); });
MD.INITIALS.forEach(function (x) { add(x.say, null); add(x.word.hz, x.word.py); });
MD.FINALS.forEach(function (x) { add(x.word.hz, x.word.py); });
MD.TONE_SETS.forEach(function (s) { s.items.forEach(function (i) { add(i.ch, i.py); }); });
MD.CHARS.forEach(function (c) { add(c.ch, c.py); });
add('不是', 'bú shì'); add('一遍', 'yí biàn'); add('妈妈', 'mā ma');
Object.keys(MD.HZ).forEach(function (c) { add(c, MD.LEX[c] || null); });
console.log(JSON.stringify(Object.keys(out).map(function (k) { return out[k]; })));
