#!/home/box/canalenv/bin/python3
"""Dublagens edge-tts (pt-PT, en, es) e mix com a trilha. Não publica no YouTube.
Atualização grande 15/11/2026 (em 15/11 a etapa levou 1042 s: linha a linha, 1 processo por frase,
timeout de 120 s numa frase travada derrubou a 1ª tentativa):
  - TODAS as frases das 3 línguas vão num lote só (_tts_lote.py no dubenv), em paralelo
    (CANAL_DUB_PARALELO, padrão 6), timeout 35 s por frase e 4 tentativas cada;
  - cache por hash (voz+texto): dub/cache/<sha>.mp3 — retomar não regera, e tradução editada não
    reaproveita áudio velho (antes o cache era pelo número da linha);
  - se o lote deixar alguma frase falhando, cai no modo antigo (1 por vez) só para essas;
  - mix m4a/mp3 das 3 línguas em paralelo (6 ffmpeg) e gravação atômica (.tmp -> final).
  CANAL_DUB_PARALELO=1 volta ao comportamento sequencial."""
from __future__ import annotations
import hashlib, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import soundfile as sf

WORKDIR = Path(os.environ.get("WORKDIR", "."))
DUB_PY = os.environ.get("DUBENV_PY", "/home/box/dubenv/bin/python")
FFMPEG = os.environ.get("FFMPEG", "/home/box/tools/bin/ffmpeg")
VOZ = {
    "pt-PT": "pt-PT-DuarteNeural",
    "en": "en-US-BrianNeural",
    "es": "es-MX-JorgeNeural",
}
SR = 44100
PARALELO = max(1, int(os.environ.get("CANAL_DUB_PARALELO", "6")))
LOTE = Path(__file__).with_name("_tts_lote.py")


def cache_path(text, voice):
    h = hashlib.sha1(f"{voice}|{text}".encode("utf-8")).hexdigest()[:16]
    return Path("dub/cache") / f"{h}.mp3"


def tts_lote(tarefas):
    """sintetiza em paralelo; devolve lista de destinos que falharam."""
    falt = [t for t in tarefas if not (Path(t["dest"]).is_file() and Path(t["dest"]).stat().st_size > 500)]
    if not falt:
        print(f"tts: {len(tarefas)} frases já no cache", flush=True)
        return []
    if PARALELO <= 1 or not LOTE.is_file():
        return [t["dest"] for t in falt]
    Path("dub").mkdir(exist_ok=True)
    tj = Path("dub/_tarefas.json")
    tj.write_text(json.dumps(falt, ensure_ascii=False), encoding="utf-8")
    t0 = time.time()
    try:
        r = subprocess.run([DUB_PY, str(LOTE), str(tj), "--paralelo", str(PARALELO), "--timeout", "35",
                            "--tentativas", "4"], capture_output=True, text=True,
                           timeout=60 + 40 * len(falt) // PARALELO + 150)
        last = (r.stdout or "").strip().splitlines()[-1:] or ["{}"]
        try:
            res = json.loads(last[0])
        except Exception:
            res = {}
        print(f"tts lote: {len(falt)} frases em {time.time()-t0:.0f}s, paralelo={PARALELO}, "
              f"falhas={len(res.get('falhas', []))} {(r.stderr or '')[-200:].strip()}", flush=True)
    except subprocess.TimeoutExpired:
        print("tts lote estourou o tempo — completando 1 a 1", flush=True)
    return [t["dest"] for t in falt if not (Path(t["dest"]).is_file() and Path(t["dest"]).stat().st_size > 500)]

def tts(text, voice, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    script = (
        "import asyncio, edge_tts, sys\n"
        "async def m():\n"
        "    c=edge_tts.Communicate(sys.argv[1], sys.argv[2])\n"
        "    await c.save(sys.argv[3])\n"
        "asyncio.run(m())\n"
    )
    r = subprocess.run([DUB_PY, "-c", script, text, voice, str(dest)], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise SystemExit("edge-tts falhou: " + (r.stderr or r.stdout)[-400:])

def load(path):
    raw = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
        capture_output=True, check=True,
    ).stdout
    return np.frombuffer(raw, np.float32)

def tempo(x, f):
    # atalho simples: resampling (muda tom levemente; ok p/ encaixe curto)
    if abs(f - 1) < 0.02:
        return x
    n = max(1, int(len(x) / f))
    idx = np.linspace(0, len(x) - 1, n)
    return np.interp(idx, np.arange(len(x)), x).astype(np.float32)

def _tem_audio_original(cenas):
    return any(c.get("kind") == "tr" and c.get("audio_original") for c in cenas)


def mix(voice, out, codec, cenas, total):
    inp = ["-i", voice, "-i", "musica.wav"]
    n = 2
    sfx = []
    tr = next((Path(p) for p in ("trailer/trailer.mp4", "trailer/icecaves.mp4", "seg/base.mp4") if Path(p).is_file()), None)
    usar_tr = _tem_audio_original(cenas) and tr is not None
    if usar_tr:
        inp += ["-i", str(tr)]
        tri = n
        n += 1
        c0 = next((c for c in cenas if c.get("kind") == "tr" and c.get("audio_original")), {})
        src = float(c0.get("src") or 0)
        play = float(c0.get("play") or total)
        delay = max(0, int(float(c0.get("a") or 0) * 1000))
    if not (usar_tr and len(cenas) == 1):
        for c in cenas[1:]:
            sfx.append(("whoosh.wav", max(0, c["a"] - 0.18), -16))
    for c in cenas:
        if c.get("circ"):
            sfx.append(("ding.wav", c["a"] + float(c.get("play", 0)), -18))
    if usar_tr:
        afc = [
            f"[0:a]aresample=44100,aformat=channel_layouts=stereo,apad,atrim=0:{total},asplit=2[voz][sc]",
            f"[{tri}:a]atrim=start={src}:duration={play},asetpts=PTS-STARTPTS,adelay={delay}|{delay},"
            f"apad,aformat=channel_layouts=stereo,aresample=44100,atrim=0:{total},volume=0.85[tr0]",
            "[tr0][sc]sidechaincompress=threshold=0.025:ratio=10:attack=8:release=280:makeup=1.15[trd]",
        ]
        labs = ["[voz]", "[trd]"]
    else:
        afc = [
            f"[0:a]aresample=44100,aformat=channel_layouts=stereo,apad,atrim=0:{total},asplit=2[voz][sc]",
            f"[1:a]atrim=0:{total},volume=0.30[mus0]",
            "[mus0][sc]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=300:makeup=1[mus]",
        ]
        labs = ["[voz]", "[mus]"]
    for k, (fn, t, db) in enumerate(sfx):
        inp += ["-i", fn]
        afc.append(f"[{n}:a]volume={db}dB,adelay={int(t*1000)}|{int(t*1000)}[x{k}]")
        labs.append(f"[x{k}]")
        n += 1
    afc.append("".join(labs) + f"amix=inputs={len(labs)}:normalize=0:duration=first,atrim=0:{total},afade=t=out:st={max(0,total-0.8)}:d=0.8,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]")
    c = ["-c:a", "aac", "-b:a", "160k"] if codec == "m4a" else ["-c:a", "libmp3lame", "-b:a", "192k"]
    subprocess.run(
        [FFMPEG, "-v", "error", "-y"] + inp + ["-filter_complex", ";".join(afc), "-map", "[a]", "-t", str(total)] + c
        + ["-f", "ipod" if codec == "m4a" else "mp3", out + ".tmp"],
        check=True,
    )
    os.replace(out + ".tmp", out)

def main():
    os.chdir(WORKDIR)
    roteiro = json.loads(Path("roteiro.json").read_text(encoding="utf-8"))
    cenas = roteiro["cenas"]
    total = float(roteiro.get("total_s") or cenas[-1]["b"])
    trad = roteiro.get("traducoes") or {}
    starts = [c["a"] for c in cenas]
    # 15/11/2026: se as traduções seguem as falas (subs) e não as cenas, ancora nas falas
    subs = roteiro.get("subs") or []
    _n = len(next(iter(trad.values()), []) or [])
    if subs and len(subs) == _n and len(subs) != len(cenas):
        starts = [float(s[0]) for s in subs]
        print("dublagem ancorada nas falas (subs):", len(starts))
    Path("dub/cache").mkdir(parents=True, exist_ok=True)
    rel = {}
    # 1) todas as frases de todas as línguas num lote paralelo (cache por hash)
    tarefas = []
    for lang, voice in VOZ.items():
        for txt in trad.get(lang) or []:
            tarefas.append({"text": str(txt), "voice": voice, "dest": str(cache_path(str(txt), voice))})
    vistos = set()
    tarefas = [t for t in tarefas if not (t["dest"] in vistos or vistos.add(t["dest"]))]
    faltando = set(tts_lote(tarefas))
    # 2) o que sobrou: modo antigo, 1 por vez, 3 tentativas
    for t in tarefas:
        if t["dest"] not in faltando:
            continue
        for tent in range(3):
            try:
                tts(t["text"], t["voice"], t["dest"] + ".tmp")
                os.replace(t["dest"] + ".tmp", t["dest"])
                break
            except (SystemExit, subprocess.TimeoutExpired) as e:
                print(f"edge-tts {t['voice']} tentativa {tent+1} falhou: {str(e)[:200]}", flush=True)
                Path(t["dest"] + ".tmp").unlink(missing_ok=True)
                if tent == 2:
                    raise SystemExit(f"edge-tts falhou de vez: {t['text'][:60]!r}")
                time.sleep(3 * (tent + 1))
    # 3) encaixe na linha do tempo, por língua
    mixes = []
    for lang, voice in VOZ.items():
        lines = trad.get(lang)
        if not lines:
            print("sem tradução", lang, "— pulando")
            continue
        out = np.zeros(int(total * SR), np.float32)
        info = []
        for i, txt in enumerate(lines):
            a = starts[i] if i < len(starts) else total - 1
            x = load(cache_path(str(txt), voice))
            slot = (starts[i + 1] if i + 1 < len(starts) else total - 0.3) - a - 0.12
            f = 1.0
            if slot > 0.15 and len(x) / SR > slot:
                f = min(1.30, (len(x) / SR) / slot)
                x = tempo(x, f)
            s = int(a * SR)
            e = min(len(out), s + len(x))
            out[s:e] += x[: e - s]
            info.append(dict(i=i, start=a, dur=round(len(x) / SR, 2), slot=round(slot, 2), tempo=round(f, 3)))
        wav = f"dub/voz_{lang}.wav"
        sf.write(wav, out, SR)
        rel[lang] = info
        for ext in ("m4a", "mp3"):
            mixes.append((wav, f"dub_{lang}.{ext}", ext))
    # 4) mix das línguas em paralelo
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=min(6, max(1, len(mixes)))) as ex:
        list(ex.map(lambda m: mix(m[0], m[1], m[2], cenas, total), mixes))
    for lang in rel:
        print(lang, "ok")
    print(f"mix: {len(mixes)} arquivos em {time.time()-t0:.0f}s", flush=True)
    Path("dub/relatorio.json").write_text(json.dumps(rel, indent=2, ensure_ascii=False), encoding="utf-8")
    print("dublagens ok")

if __name__ == "__main__":
    main()
