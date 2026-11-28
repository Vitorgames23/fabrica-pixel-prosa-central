#!/home/box/canalenv/bin/python3
"""Trilha e SFX originais (síntese) + opcionalmente um ding CC0 da biblioteca Kenney."""
from __future__ import annotations
import json, os, shutil, wave
from pathlib import Path
import numpy as np

WORKDIR = Path(os.environ.get("WORKDIR", "."))
KENNEY = Path(os.environ.get("ASSETS_CC0_AUDIO", "/home/box/tools/assets-cc0/audio")) / "kenney-interface"
SR = 44100

def save_wav(path, x, sr=SR):
    x = np.asarray(x)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    m = np.max(np.abs(x)) or 1
    x = x / m * 0.8
    path = Path(path)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

def hz(m):
    return 440 * 2 ** ((m - 69) / 12)

def synth_musica(dur, mood="misterio"):
    n = int(SR * dur)
    out = np.zeros((n, 2))
    rng = np.random.default_rng(7)
    bpm = 100
    beat = 60 / bpm

    def add(sig, t0, pan=0.0):
        i = int(t0 * SR)
        if i >= n:
            return
        j = min(n, i + len(sig))
        s = sig[: j - i]
        out[i:j, 0] += s * (1 - pan)
        out[i:j, 1] += s * (1 + pan)

    def bell(f, dur_, vol):
        nn = int(dur_ * SR)
        t = np.arange(nn) / SR
        w = (
            np.sin(2 * np.pi * f * t)
            + 0.45 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6)
            + 0.25 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 10)
        )
        return w * np.exp(-t * 3.2) * vol

    def pad(fs, dur_, vol):
        nn = int(dur_ * SR)
        t = np.arange(nn) / SR
        w = np.zeros(nn)
        for f in fs:
            for d in (-0.15, 0.0, 0.15):
                w += np.sin(2 * np.pi * (f + d) * t + rng.uniform(0, 6))
        e = np.minimum(1, t / 0.8) * np.minimum(1, (dur_ - t) / 0.8)
        return w / max(1, len(fs)) / 3 * e * vol

    def kick():
        nn = int(0.3 * SR)
        t = np.arange(nn) / SR
        f = 45 + 90 * np.exp(-t * 25)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * 0.8

    def hat(v=0.10):
        nn = int(0.04 * SR)
        t = np.arange(nn) / SR
        x = np.diff(np.concatenate([[0], rng.uniform(-1, 1, nn)]))
        return x * np.exp(-t * 90) * v

    def snap():
        nn = int(0.15 * SR)
        t = np.arange(nn) / SR
        return (rng.uniform(-1, 1, nn) * 0.6 + np.sin(2 * np.pi * 220 * t) * 0.2) * np.exp(-t * 28) * 0.35

    def bass(f, dur_, vol=0.35):
        nn = int(dur_ * SR)
        t = np.arange(nn) / SR
        w = np.tanh(2 * np.sin(2 * np.pi * f * t)) * np.minimum(1, t / 0.01) * np.exp(-t * 1.5)
        return w * vol

    prog = [(57, [69, 72, 76]), (53, [65, 69, 72]), (48, [67, 72, 76]), (55, [67, 71, 74])]
    arp = [0, 1, 2, 1, 2, 1, 0, 2]
    bar = 4 * beat
    t = 0.0
    k = 0
    while t < dur - 0.01:
        root, ch = prog[k % 4]
        add(pad([hz(m) for m in ch], bar + 0.6, 0.22), t)
        add(bass(hz(root - 12), bar * 0.95), t)
        for s in range(8):
            m = ch[arp[s]] + 12
            add(bell(hz(m), 1.2, 0.10), t + s * beat / 2, pan=(-0.35 if s % 2 else 0.35))
        if k >= 1:
            for b in range(4):
                if b in (0, 2) or (b == 3 and k % 2):
                    add(kick(), t + b * beat)
                if b in (1, 3):
                    add(snap(), t + b * beat)
                for h in range(2):
                    add(hat(), t + b * beat + h * beat / 2, pan=0.25)
        t += bar
        k += 1
    for i in range(40):
        add(bell(hz(rng.choice([88, 91, 93, 96])), 0.8, 0.03), rng.uniform(0, max(0.1, dur - 1)), pan=rng.uniform(-0.6, 0.6))
    fi = int(0.5 * SR)
    out[:fi] *= np.linspace(0.3, 1, fi)[:, None]
    fo = int(min(1.5, dur / 4) * SR)
    out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return out

def whoosh():
    rng = np.random.default_rng(5)
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    x = rng.uniform(-1, 1, n)
    y = np.zeros(n)
    a = 0
    for i in range(n):
        c = 0.02 + 0.25 * np.sin(np.pi * t[i] / 0.45)
        a = a + c * (x[i] - a)
        y[i] = a
    return y * np.sin(np.pi * t / 0.45) ** 2

def ding():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1318 * t) + 0.5 * np.sin(2 * np.pi * 1975 * t)) * np.exp(-t * 5)

def main():
    os.chdir(WORKDIR)
    roteiro = json.loads(Path("roteiro.json").read_text(encoding="utf-8"))
    dur = float(roteiro.get("total_s") or (roteiro["cenas"][-1]["b"] if roteiro.get("cenas") else 50))
    dur = max(dur, 16) + 4
    save_wav("musica.wav", synth_musica(dur))
    save_wav("whoosh.wav", whoosh())
    # ding: prefere CC0 Kenney se existir; senão sintético
    src = KENNEY / "confirmation_001.wav"
    if src.is_file():
        shutil.copy(src, "ding.wav")
        print("ding CC0 Kenney")
    else:
        save_wav("ding.wav", ding())
        print("ding sintético")
    print("musica/sfx ok", dur)

if __name__ == "__main__":
    main()
