#!/usr/bin/env python3
"""Builds the recorded-voice mp3s in audio/ and src/js/audio-manifest.js.
Source recordings: https://github.com/hugolpz/audio-cmn (CC-BY-SA 4.0; voices of Chen Wang and Yue Tan, via Shtooka / SWAC).
usage: node tools/list_texts.js > texts.json; python3 tools/build_audio.py texts.json /path/to/audio-cmn
Each phrase is made by joining the word / character / syllable recordings, trimming silence, levelling the volume."""
import sys, os, json, hashlib, subprocess, re
import numpy as np
SR = 24000
texts = json.load(open(sys.argv[1])); root = os.path.join(sys.argv[2], '24k-abr')
words = {f[4:-4]: os.path.join(root, 'hsk', f) for f in os.listdir(os.path.join(root, 'hsk'))}
syl = {f[4:-4]: os.path.join(root, 'syllabs', f) for f in os.listdir(os.path.join(root, 'syllabs'))}
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio')
os.makedirs(OUT, exist_ok=True)
TONE = {'ā':'a1','á':'a2','ǎ':'a3','à':'a4','ē':'e1','é':'e2','ě':'e3','è':'e4','ī':'i1','í':'i2','ǐ':'i3','ì':'i4',
        'ō':'o1','ó':'o2','ǒ':'o3','ò':'o4','ū':'u1','ú':'u2','ǔ':'u3','ù':'u4','ǖ':'v1','ǘ':'v2','ǚ':'v3','ǜ':'v4'}
def py_to_syl(p):
    p = p.lower().replace('ü', 'v'); tone = ''; out = ''
    for c in p:
        if c in TONE: out += TONE[c][0]; tone = TONE[c][1]
        else: out += c
    return out + (tone or '1'), bool(tone)
def decode(path):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.float32).copy()
    if a.size == 0: return a
    pk = np.abs(a).max()
    idx = np.where(np.abs(a) > pk * 0.02)[0]
    if idx.size: a = a[max(0, idx[0] - 240): idx[-1] + 480]
    return a * (0.85 / max(pk, 1e-6))
def pieces(key, py):
    """Returns list of file paths covering key, preferring long recorded words."""
    chars = list(key); n = len(chars)
    if key in words: return [words[key]]
    best = [None] * (n + 1); best[0] = (0, [])
    for i in range(n):
        if best[i] is None: continue
        for j in range(i + 1, n + 1):
            w = ''.join(chars[i:j])
            if w in words:
                cost = best[i][0] + 1
                if best[j] is None or cost < best[j][0]: best[j] = (cost, best[i][1] + [words[w]])
        # syllable fallback for a single character with known pinyin
        if py:
            s, _ = py_to_syl(py[i])
            if s in syl: cost = best[i][0] + 1.5
            else: continue
            if best[i + 1] is None or cost < best[i + 1][0]: best[i + 1] = (cost, best[i][1] + [syl[s]])
    return best[n][1] if best[n] else None
def encode(a, dest):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', '32k', dest],
                       input=a.astype(np.float32).tobytes(), capture_output=True)
    if p.returncode: raise SystemExit(p.stderr.decode())
EXTRA = {'波':'bō','佛':'fó','讷':'nè','基':'jī','欺':'qī','希':'xī','资':'zī','乌':'wū'}  # single characters with no word recording
manifest = {}; missing = []
for t in texts:
    ps = pieces(t['key'], t['py'] or ([EXTRA[t['key']]] if t['key'] in EXTRA else None))
    if not ps: missing.append(t['key']); continue
    gap = np.zeros(int(SR * 0.05), dtype=np.float32); parts = []
    for k, p in enumerate(ps):
        parts.append(decode(p))
        if k < len(ps) - 1: parts.append(gap)
    a = np.concatenate(parts)
    pk = np.abs(a).max(); a = a * (0.85 / pk) if pk else a
    name = hashlib.sha1(t['key'].encode()).hexdigest()[:10] + '.mp3'
    encode(a, os.path.join(OUT, name)); manifest[t['key']] = name
open(os.path.join(os.path.dirname(OUT), 'src/js/audio-manifest.js'), 'w').write(
    '/* Recorded-voice files in audio/ (see tools/build_audio.py). Key = text without punctuation. */\nMD.AUDIO = ' + json.dumps(manifest, ensure_ascii=False, separators=(',', ':')) + ';\n')
print(len(manifest), 'built;', len(missing), 'missing:', ''.join(missing))
