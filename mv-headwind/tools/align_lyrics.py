"""Time every lyric character to the moment it is sung.

The vocal stem (tools/transcribe.py separates it) is cut into note onsets (spectral flux of the log
spectrum, which catches consonants and pitch changes), every line is split into morae from its
reading, and a small dynamic programme picks one onset per mora so that the spacing follows the
mora lengths (long vowels ー and っ hold the previous note). The result is written to
lyric_timing.json: for each line of timeline.LYRICS, one time (s) per non-space character.

    pip install pykakasi numpy
    python3 align_lyrics.py <vocals.wav>
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'lyric_timing.json')
SR, HOP, NFFT = 16000, 160, 1024          # 10 ms frames
SMALL = set('ゃゅょぁぃぅぇぉゎャュョァィゥェォヮ')
HOLD = set('ーっッ')
# pykakasi misreads in these lyrics
READ_FIX = {'並べて': 'ならべて', '滲': 'にじ', '煌': 'きら', '重ね': 'かさね', '日': 'ひ'}


def hira(s):
    return ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in s)


def is_kana(c):
    return '぀' <= c <= 'ヿ'


def morae(reading):
    """Split kana into morae: [(text, hold)] where hold marks ー / っ (no new note)."""
    out = []
    for c in reading:
        if c in SMALL and out:
            out[-1] = (out[-1][0] + c, out[-1][1])
        else:
            out.append((c, c in HOLD))
    return out


def char_morae(text):
    """For each non-space character of text: list of morae [(kana, hold)]."""
    import pykakasi
    kk = pykakasi.kakasi()
    res = []
    for tok in kk.convert(text):
        orig, rd = tok['orig'], hira(READ_FIX.get(tok['orig'], tok['hira']))
        orig = ''.join(c for c in orig if c.strip() and c != '　')
        if not orig:
            continue
        # walk orig: kana characters match the reading one to one, kanji runs take what lies between
        i, pos, runs = 0, 0, []
        while i < len(orig):
            if is_kana(orig[i]):
                runs.append(('k', orig[i]))
                i += 1
            else:
                j = i
                while j < len(orig) and not is_kana(orig[j]):
                    j += 1
                runs.append(('K', orig[i:j]))
                i = j
        for r, (kind, s) in enumerate(runs):
            if kind == 'k':
                h = hira(s)
                if rd[pos:pos + 1] == h or (s == 'ー' and rd[pos:pos + 1] == 'ー'):
                    pos += 1
                res.append((s, morae(h)))
            else:
                # reading of the kanji run: up to the next kana run's text
                nxt = next((hira(t) for k2, t in runs[r + 1:] if k2 == 'k'), None)
                end = rd.find(nxt, pos + 1) if nxt else len(rd)
                if end < 0:
                    end = len(rd)
                mr = morae(rd[pos:end])
                pos = end
                n = len(s)
                for q, ch in enumerate(s):
                    a, b = round(q * len(mr) / n), round((q + 1) * len(mr) / n)
                    res.append((ch, mr[a:b] or [('?', False)]))
    return res


def features(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.float32)
    n = 1 + (len(v) - NFFT) // HOP
    idx = np.arange(NFFT)[None, :] + HOP * np.arange(n)[:, None]
    win = np.hanning(NFFT).astype(np.float32)
    spec = np.abs(np.fft.rfft(v[idx] * win, axis=1))[:, 4:300]       # ~60 Hz .. 4.7 kHz
    ls = np.log1p(spec * 30)
    flux = np.maximum(0, np.diff(ls, axis=0, prepend=ls[:1])).sum(1)
    flux = np.convolve(flux, [0.25, 0.5, 0.25], 'same')
    rms = 20 * np.log10(np.sqrt((v[idx] ** 2).mean(1)) + 1e-7)
    rms = np.convolve(rms, np.ones(5) / 5, 'same')
    return flux, rms


def peaks(x, lo, hi, gap=6):
    seg = x[lo:hi]
    if len(seg) < 3:
        return []
    thr = np.percentile(seg, 55)
    cand = [i for i in range(1, len(seg) - 1) if seg[i] >= seg[i - 1] and seg[i] > seg[i + 1] and seg[i] > thr]
    cand.sort(key=lambda i: -seg[i])
    keep = []
    for i in cand:
        if all(abs(i - j) >= gap for j in keep):
            keep.append(i)
    return sorted(lo + i for i in keep)


def align(units, t0, t1, flux, rms, floor=0):
    """units: list of weights (morae length) of the onset morae. Returns one frame index per unit."""
    lo, hi = max(0, int((t0 - 0.35) * 100), floor), min(len(flux), int((t1 + 0.2) * 100))
    voiced = rms > max(rms[lo:hi].max() - 32, -45)
    # candidates: flux peaks + every start of voicing
    starts = [i for i in range(lo + 1, hi) if voiced[i] and not voiced[i - 1]]
    C = sorted(set(peaks(flux, lo, hi) + starts))
    C = [c for c in C if voiced[min(len(voiced) - 1, c + 3)]]
    if len(C) < len(units):
        return None
    fmax = max(flux[c] for c in C) + 1e-6
    S = [flux[c] / fmax + (0.6 if c in starts else 0) for c in C]
    cv = np.concatenate([[0], np.cumsum(voiced[lo:hi])])     # voiced frames up to index

    def vgap(a, b):
        return max(1.0, cv[b - lo] - cv[a - lo])
    total = cv[-1]
    first_v = next((i for i in range(lo, hi) if voiced[i]), lo)
    N, M = len(units), len(C)
    best = None
    for f in np.linspace(0.55, 1.45, 10):
        m = f * total / sum(units)
        dp = np.full((N, M), -1e9)
        bk = np.zeros((N, M), int)
        for j in range(M):
            dp[0, j] = S[j] - 2.5 * abs(C[j] - first_v) / 30.0
        for k in range(1, N):
            for j in range(k, M):
                best_v, best_i = -1e9, 0
                for i in range(k - 1, j):
                    if dp[k - 1, i] < -1e8:
                        continue
                    g = vgap(C[i], C[j])
                    e = units[k - 1] * m
                    v = dp[k - 1, i] - 1.6 * math.log(g / e) ** 2
                    if v > best_v:
                        best_v, best_i = v, i
                dp[k, j] = best_v + S[j]
                bk[k, j] = best_i
        # the last mora should hold roughly its length before the voicing ends
        last_v = max(i for i in range(lo, hi) if voiced[i])
        tail = [dp[N - 1, j] - 0.8 * abs(math.log(max(1.0, cv[last_v - lo] - cv[C[j] - lo]) / (units[-1] * m * 1.6))) for j in range(M)]
        j = int(np.argmax(tail))
        sc = tail[j]
        if best is None or sc > best[0]:
            path = [j]
            for k in range(N - 1, 0, -1):
                j = bk[k, j]
                path.append(j)
            best = (sc, [C[i] for i in path[::-1]])
    return best[1]


def main():
    sys.path.insert(0, HERE)
    from timeline import LYRICS
    flux, rms = features(sys.argv[1])
    out, floor = [], 0
    for li, L in enumerate(LYRICS):
        a, b, text = L[0], L[1], L[2]
        cm = char_morae(text)
        units, owner = [], []          # onset morae: weight, character index
        for ci, (ch, mr) in enumerate(cm):
            for q, (mo, hold) in enumerate(mr):
                if hold and units:
                    units[-1] += 1
                else:
                    units.append(1)
                    owner.append(ci)
        fr = align(units, a, b, flux, rms, floor)
        times = []
        if fr is None:
            n = len(cm)
            times = [round(a + (b - a) * 0.85 * i / n, 3) for i in range(n)]
        else:
            first = {}
            for u, ci in enumerate(owner):
                first.setdefault(ci, fr[u] / 100.0)
            last = a
            for ci in range(len(cm)):
                last = first.get(ci, last)
                times.append(round(last, 3))
        out.append(times)
        floor = int(times[-1] * 100) + 12   # the next line starts after this one's last note
        print(f'{li:2d} {a:6.2f}-{b:6.2f} ' + ' '.join(f'{ch}{t:.2f}' for (ch, _), t in zip(cm, times)))
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
