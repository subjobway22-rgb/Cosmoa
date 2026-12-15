"""Draft lyric timings for timeline.LYRICS straight from the song (no lyric sheet needed).

    python3 transcribe.py SONG.mp3 WORK_DIR

1. vocal stem   : UVR MDX-Net "Voc_FT" (ONNX) -> WORK_DIR/vocals.wav
2. phrases      : vocal energy above -36 dB, gaps < 0.18 s closed, long phrases split at the deepest dip
3. recognition  : Whisper large-v3-turbo (int8, sherpa-onnx), language ja, one phrase at a time
Prints "start-end  text" per phrase. Whisper mishears sung lyrics now and then and makes up text over
instrumental parts, so check by ear and then copy the lines into timeline.LYRICS by hand.

Needs: pip install numpy onnxruntime sherpa-onnx; ffmpeg on PATH. Models (put them in WORK_DIR):
  UVR-MDX-NET-Voc_FT.onnx  from https://github.com/TRvlvr/model_repo/releases (tag all_public_uvr_models)
  sherpa-onnx-whisper-turbo/ from https://github.com/k2-fsa/sherpa-onnx/releases (tag asr-models)
"""
import json
import os
import subprocess
import sys

import numpy as np

SR, NFFT, HOP, DF, DT = 44100, 7680, 1024, 3072, 256      # Voc_FT model parameters


def pcm(path, sr, ch):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', str(ch), '-ar', str(sr), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def separate(song, model, out):
    import onnxruntime as ort
    x = pcm(song, SR, 2).reshape(-1, 2).T.copy()
    win = np.hanning(NFFT + 1)[:-1].astype(np.float32)
    chunk = HOP * (DT - 1)
    trim = NFFT // 2
    gen = chunk - 2 * trim
    n = x.shape[1]
    xp = np.concatenate([np.zeros((2, trim), np.float32), x, np.zeros((2, gen - n % gen + trim), np.float32)], 1)
    sess = ort.InferenceSession(model, providers=['CPUExecutionProvider'])

    def stft(a):                    # (2, chunk) -> (4, DF, DT), like torch.stft(center=True)
        a = np.pad(a, ((0, 0), (NFFT // 2, NFFT // 2)), mode='reflect')
        idx = np.arange(DT)[:, None] * HOP + np.arange(NFFT)[None, :]
        sp = np.fft.rfft(a[:, idx] * win, axis=2)[:, :, :DF].transpose(0, 2, 1)
        return np.stack([sp.real[0], sp.imag[0], sp.real[1], sp.imag[1]]).astype(np.float32)

    def istft(s):                   # (4, DF, DT) -> (2, chunk)
        o = np.zeros((2, chunk + NFFT), np.float32)
        ws = np.zeros(chunk + NFFT, np.float32)
        for c in range(2):
            sp = np.zeros((NFFT // 2 + 1, DT), np.complex64)
            sp[:DF] = s[2 * c] + 1j * s[2 * c + 1]
            fr = np.fft.irfft(sp.T, n=NFFT, axis=1) * win
            for t in range(DT):
                o[c, t * HOP:t * HOP + NFFT] += fr[t]
                if c == 0:
                    ws[t * HOP:t * HOP + NFFT] += win ** 2
        return (o / np.maximum(ws, 1e-8))[:, NFFT // 2:NFFT // 2 + chunk]

    res = np.zeros((2, xp.shape[1]), np.float32)
    for i in range(0, xp.shape[1] - chunk + 1, gen):
        wav = istft(sess.run(None, {'input': stft(xp[:, i:i + chunk])[None]})[0][0])
        res[:, i + trim:i + trim + gen] = wav[:, trim:trim + gen]
    voc = res[:, trim:trim + n] * 1.021
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', out],
                   input=voc.T.astype(np.float32).tobytes(), check=True)


def phrases(vocals, db=-36):
    v = pcm(vocals, 16000, 1)
    hop = 320                                                   # 20 ms
    n = len(v) // hop
    e = 20 * np.log10(np.sqrt((v[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-7)
    e = np.convolve(e, np.ones(5) / 5, 'same')
    on = e > db
    segs, i = [], 0
    while i < n:
        if on[i]:
            j = i
            while j < n and on[j]:
                j += 1
            segs.append([i, j])
            i = j
        else:
            i += 1
    merged = []
    for a, b in segs:
        if merged and a - merged[-1][1] < 9:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    out = []
    stack = [(a * 0.02, b * 0.02) for a, b in merged if b - a >= 8]
    while stack:
        a, b = stack.pop(0)
        if b - a > 7.5:                                         # split long phrases at the deepest dip
            i0, i1 = int((a + 1.5) / 0.02), int((b - 1.5) / 0.02)
            c = (i0 + int(np.argmin(e[i0:i1]))) * 0.02
            stack[:0] = [(a, c), (c, b)]
        else:
            out.append((round(a, 2), round(b, 2)))
    return out


def recognise(vocals, segs, model_dir):
    import sherpa_onnx
    m = model_dir
    rec = sherpa_onnx.OfflineRecognizer.from_whisper(
        encoder=f'{m}/turbo-encoder.int8.onnx', decoder=f'{m}/turbo-decoder.int8.onnx',
        tokens=f'{m}/turbo-tokens.txt', language='ja', task='transcribe', num_threads=os.cpu_count() or 4)
    x = pcm(vocals, 16000, 1)
    for a, b in segs:
        st = rec.create_stream()
        st.accept_waveform(16000, x[int(a * 16000):int(b * 16000)])
        rec.decode_stream(st)
        yield a, b, st.result.text


def main():
    song, work = sys.argv[1], sys.argv[2]
    vocals = os.path.join(work, 'vocals.wav')
    if not os.path.exists(vocals):
        separate(song, os.path.join(work, 'UVR-MDX-NET-Voc_FT.onnx'), vocals)
    segs = phrases(vocals)
    json.dump(segs, open(os.path.join(work, 'phrases.json'), 'w'))
    for a, b, text in recognise(vocals, segs, os.path.join(work, 'sherpa-onnx-whisper-turbo')):
        print(f'{a:7.2f}-{b:7.2f}  {text}', flush=True)


if __name__ == '__main__':
    main()
