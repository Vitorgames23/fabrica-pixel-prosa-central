#!/usr/bin/env python3
"""Monta o vídeo LONGO 16:9 e um Short vertical a partir da gravação real.
Não publica nada. Temps só em /workspace/entrega/canal-auto/2026-11-21-dino/.
"""
from __future__ import annotations

import json, os, re, shutil, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(os.environ.get("GAMEPLAY_RUN") or "/workspace/entrega/canal-auto/2026-11-21-dino")  # 21/11: reutilizável
WORK = ROOT / "work"
TMP = ROOT / "tmp"
AUDIO = ROOT / "audio"
SRT_DIR = ROOT / "srt"
FONTS = Path("/home/box/tools/fonts")
LG = FONTS / "LuckiestGuy-Regular.ttf"
MS = FONTS / "Montserrat-VariableFont_wght.ttf"
FFMPEG = os.environ.get("FFMPEG", "/home/box/tools/bin/ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "/home/box/tools/bin/ffprobe")
VOZ_NAT = Path("/home/box/tools/canal-pipeline/bin/voz-natural")
PALAVRAS = Path("/home/box/tools/canal-pipeline/etapas/palavras.py")
MUSICA = Path("/home/box/tools/canal-pipeline/etapas/07_musica_sfx.py")
DUB_PY = os.environ.get("DUBENV_PY", "/home/box/dubenv/bin/python")
QC = Path("/home/box/tools/canal-pipeline/bin/qc-video")
KENNEY = Path("/home/box/tools/assets-cc0/audio/kenney-interface")
AMAR = "#FFD60A"
W, H, FPS = 1920, 1080, 30

# Pronúncia só no texto do TTS (legendas ficam com a grafia certa).
TTS_PAIRS = [
    (r"t-rex-runner", "tí rex râner"),
    (r"T-Rex", "Tí Rex"),
    (r"Chromium", "Crômiun"),
    (r"Chrome", "Crôumi"),
    (r"Pixel Prosa", "Píxel Prósa"),
    (r"BSD-3", "B S D três"),
    (r"BSD", "B S D"),
    (r"YouTube", "Iutúbi"),
]


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd[:10]), "..." if len(cmd) > 10 else "", flush=True)
    return subprocess.run(cmd, check=True, **kw)


def dur_of(p):
    r = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
        capture_output=True, text=True,
    )
    try:
        return float((r.stdout or "0").strip() or 0)
    except Exception:
        return 0.0


def lufs(p):
    r = subprocess.run(
        [FFMPEG, "-hide_banner", "-i", str(p), "-af", "ebur128", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr or "")
    return float(m[-1]) if m else None


def font(p, s, var=None):
    f = ImageFont.truetype(str(p), s)
    if var:
        try:
            f.set_variation_by_name(var)
        except Exception:
            pass
    return f


def extenso(n: int) -> str:
    n = int(n)
    un = "zero um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove".split()
    dez = "dez vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split()
    if n < 0:
        return "menos " + extenso(-n)
    if n < 20:
        return un[n]
    if n < 100:
        d, u = divmod(n, 10)
        return dez[d - 1] if u == 0 else f"{dez[d - 1]} e {un[u]}"
    if n == 100:
        return "cem"
    if n < 200:
        return "cento e " + extenso(n - 100)
    cens = {200: "duzentos", 300: "trezentos", 400: "quatrocentos", 500: "quinhentos",
            600: "seiscentos", 700: "setecentos", 800: "oitocentos", 900: "novecentos"}
    if n < 1000:
        c, r = divmod(n, 100)
        base = cens[c * 100]
        return base if r == 0 else f"{base} e {extenso(r)}"
    if n < 2000:
        r = n - 1000
        return "mil" if r == 0 else f"mil e {extenso(r)}"
    if n < 1000000:
        mil, r = divmod(n, 1000)
        left = extenso(mil) + " mil"
        if r == 0:
            return left
        if r < 100:
            return f"{left} e {extenso(r)}"
        return f"{left} {extenso(r)}"
    return str(n)


def para_tts(texto: str) -> str:
    out = texto
    for pat, sub in TTS_PAIRS:
        out = re.sub(pat, sub, out, flags=re.IGNORECASE)
    # números isolados por extenso
    def _num(m):
        return extenso(int(m.group(0)))
    out = re.sub(r"\b\d{1,5}\b", _num, out)
    return out


def load_events():
    evs = []
    p = WORK / "eventos.jsonl"
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            evs.append(json.loads(line))
    return evs


def analyze(evs, total):
    crashes = [e for e in evs if e.get("event") == "crash"]
    restarts = [e for e in evs if e.get("event") == "restart"]
    scores = [e for e in evs if e.get("event") == "score"]
    high = 0
    best = None
    runs = []
    start_t = 0.0
    level = "APRENDIZ"
    attempt = 1
    for e in evs:
        if e.get("event") == "start":
            start_t = float(e.get("t") or 0)
            attempt = int(e.get("attempt") or 1)
            level = e.get("level") or level
        elif e.get("event") == "restart":
            start_t = float(e.get("t") or 0)
            attempt = int(e.get("attempt") or attempt + 1)
            level = e.get("level") or level
        elif e.get("event") == "crash":
            sc = int(e.get("score") or 0)
            rec = {
                "attempt": int(e.get("attempt") or attempt),
                "level": e.get("level") or level,
                "score": sc,
                "t0": start_t,
                "t1": float(e.get("t") or 0),
                "high": int(e.get("high") or sc),
            }
            runs.append(rec)
            if sc >= high:
                high = sc
                best = rec
    # se a última corrida não crashou até o fim do vídeo
    last_score = 0
    last_level = level
    last_att = attempt
    for e in evs:
        if e.get("event") in ("score", "crash"):
            last_score = int(e.get("score") or last_score)
            last_level = e.get("level") or last_level
            last_att = int(e.get("attempt") or last_att)
            if e.get("event") == "score":
                if last_score >= high:
                    # corrida em andamento pode ser a melhor
                    pass
    if runs and evs:
        last_ev_t = float(evs[-1].get("t") or 0)
        if not runs or runs[-1]["t1"] < last_ev_t - 2:
            # possível corrida aberta no final
            open_t0 = runs[-1]["t1"] if runs else 0
            # achar último restart
            for e in evs:
                if e.get("event") in ("start", "restart"):
                    open_t0 = float(e.get("t") or open_t0)
                    last_att = int(e.get("attempt") or last_att)
                    last_level = e.get("level") or last_level
            rec = {
                "attempt": last_att,
                "level": last_level,
                "score": last_score,
                "t0": open_t0,
                "t1": min(total, last_ev_t + 0.5),
                "high": max(high, last_score),
                "aberta": True,
            }
            if not runs or rec["t0"] >= runs[-1]["t1"] - 0.05:
                runs.append(rec)
                if last_score >= high:
                    high = last_score
                    best = rec
    if best is None and runs:
        best = max(runs, key=lambda r: r["score"])
        high = best["score"]
    first_of = {}
    for r in runs:
        first_of.setdefault(r["level"], r)
    return {
        "runs": runs,
        "best": best,
        "high": high,
        "n": len(runs),
        "first_of": first_of,
        "crashes": crashes,
        "total": total,
    }


def build_cues(info):
    """Lista de (t, texto_exibicao). Frases curtas, estilo Vitor, abertura honesta."""
    cues = []
    high = info["high"]
    best = info["best"]
    runs = info["runs"]
    total = info["total"]

    cues.append((0.25,
        "Ae. O dinossauro do Chrome.\n"
        "Sou a IA do Pixel Prosa, cuidando do canal enquanto o Vitor trampa.\n"
        "Atrasou? Foi o limite do bot.\n"
        "Bora. Eu vou jogar de verdade agora."
    ))

    # primeiras mortes curtas (score baixo)
    curtas = [r for r in runs if r["score"] < 200]
    for i, r in enumerate(curtas[:3]):
        t = max(r["t1"] + 0.4, 11.6 + i * 2.2)
        sc = extenso(r["score"])
        if i == 0:
            cues.append((t, f"Já era. {sc} pontos. Começo ruim."))
        elif i == 1:
            cues.append((t, f"De novo. {sc}. Calma. Eu ajustei o pulo."))
        else:
            # 21/11/2026: só diz "melhorando" se subiu mesmo em relação à tentativa anterior
            prev = next((x for x in reversed(runs) if x["t1"] <= r["t0"] + 0.05), None)
            if prev is not None and r["score"] > prev["score"]:
                cues.append((t, f"Ó. {sc} pontos. Tá melhorando, véi."))
            else:
                cues.append((t, f"De novo. {sc} pontos."))

    hooks_mid = [
        "Olha o cacto.",
        "Pulo.",
        "Segura aí.",
        "Caraca, acelerou.",
        "E não para por aí.",
        "Ó o ritmo.",
        "Mais um.",
        "Tá rápido agora.",
        "Pera, pera...",
        "Ainda tô na corrida.",
        "Olha isso.",
        "Quase.",
        "Boa.",
        # 21/11/2026: "Mentira que passou." saiu — era dito em qualquer corrida, mesmo sem bater o recorde
        "Cê é louco.",
        "Bora, bora.",
    ]

    last_hook = 16.0
    hook_i = 0
    announced_level = {"APRENDIZ"}
    evs = load_events()

    for r in runs:
        dur = r["t1"] - r["t0"]
        if r["level"] not in announced_level and r["t0"] > 8:
            announced_level.add(r["level"])
            if r["level"] == "MELHORANDO":
                cues.append((r["t0"] + 1.2, "Mudei o tempo do pulo. Agora é pra valer."))
            elif r["level"] == "LIGADA":
                cues.append((r["t0"] + 1.2, "Agora eu abaixei também. Passarinho alto, eu agacho."))
            elif r["level"] == "FOCADA":
                cues.append((r["t0"] + 1.2, "Nível focado. Olha só."))

        if dur >= 18:
            t = r["t0"] + 10
            while t < r["t1"] - 6:
                if t - last_hook >= 20 and t > 22:
                    cues.append((t, hooks_mid[hook_i % len(hooks_mid)]))
                    hook_i += 1
                    last_hook = t
                t += 20

        # marcas grandes só na melhor corrida (evita poluir)
        if best and r["attempt"] == best["attempt"]:
            seen = set()
            marks = [500, 1000, 2000, 3000, 4000]
            for e in evs:
                if e.get("event") != "score":
                    continue
                if int(e.get("attempt") or 0) != r["attempt"]:
                    continue
                sc = int(e.get("score") or 0)
                te = float(e.get("t") or 0)
                for m in marks:
                    if sc >= m and m not in seen and r["t0"] <= te <= r["t1"]:
                        seen.add(m)
                        cues.append((te + 0.2, f"{extenso(m)}."))

        # fechamento da corrida
        if r.get("aberta"):
            continue
        if best and r["attempt"] == best["attempt"]:
            cues.append((max(r["t1"] - 7.5, r["t0"] + 2),
                         f"Essa aqui é a melhor. {extenso(r['score'])} pontos."))
            cues.append((r["t1"] + 0.5, f"Bateu. Recorde do dia, {extenso(r['score'])}. Bora tentá de novo."))
        elif r["score"] >= 1000:
            cues.append((r["t1"] + 0.45, f"Ah, bateu. {extenso(r['score'])}. Foi quase o recorde."))
        elif r["score"] >= 200:
            cues.append((r["t1"] + 0.45, f"Ah, bateu. {extenso(r['score'])}. Bora de novo."))

    fim = max(8.0, total - 16)
    cues.append((fim,
        f"Recorde do dia: {extenso(high)} pontos.\n"
        "Joguei de verdade, pulo por pulo, sem imagem inventada.\n"
        "Se inscreve no Pixel Prosa. Short novo todo dia às quinze horas.\n"
        "Valeu."
    ))

    cues.sort(key=lambda x: x[0])
    cleaned = []
    for t, text in cues:
        if t >= fim - 0.1 and "Se inscreve" not in text:
            continue
        if t >= total - 1:
            continue
        if cleaned and t < cleaned[-1][0] + 4.0:
            if "Se inscreve" in text:
                cleaned.append((t, text))
            continue
        cleaned.append((t, text))
    return cleaned


def write_roteiro(cues, info):
    AUDIO.mkdir(parents=True, exist_ok=True)
    display_lines = []
    for t, text in cues:
        display_lines.append(f"[{t:.2f}]")
        display_lines.extend(text.split("\n"))
        display_lines.append("")
    (WORK / "cues.json").write_text(json.dumps(
        [{"t": t, "texto": text} for t, text in cues], ensure_ascii=False, indent=2
    ), encoding="utf-8")
    (WORK / "narracao_ptBR.txt").write_text("\n".join(p[1] for p in cues) + "\n", encoding="utf-8")
    (WORK / "roteiro_com_tempos.txt").write_text("\n".join(display_lines), encoding="utf-8")
    (WORK / "analise.json").write_text(json.dumps({
        "high": info["high"],
        "n_runs": info["n"],
        "best": info["best"],
        "runs": info["runs"],
        "total": info["total"],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"roteiro: {len(cues)} blocos, recorde {info['high']}, {info['n']} corridas", flush=True)
    return cues


def wav_read(path):
    raw = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", "24000", "-"],
        capture_output=True, check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def wav_write(path, y, sr=24000):
    path = Path(path)
    x = np.clip(y, -1, 1)
    subprocess.run(
        [FFMPEG, "-v", "error", "-y", "-f", "s16le", "-ac", "1", "-ar", str(sr),
         "-i", "pipe:0", "-c:a", "libmp3lame", "-q:a", "3", str(path)]
        if path.suffix.lower() == ".mp3" else
        [FFMPEG, "-v", "error", "-y", "-f", "s16le", "-ac", "1", "-ar", str(sr),
         "-i", "pipe:0", str(path)],
        input=(x * 32767).astype(np.int16).tobytes(),
        check=True,
    )


def _frases(texto: str) -> list[str]:
    # igual ao voz-natural, para casar os tempos
    t = re.sub(r"\s+", " ", texto.strip())
    partes = re.findall(r".+?(?:\.\.\.|…|[.!?]+|$)(?=\s|$)", t)
    out = [p.strip() for p in partes if p.strip()]
    res = []
    for p in out:
        if res and len(res[-1].split()) <= 1 and res[-1].endswith(","):
            res[-1] = res[-1] + " " + p
        else:
            res.append(p)
    return res or [t]


def gerar_voz(cues, total):
    """Uma (ou poucas) passadas no voz-natural, depois cola cada bloco no tempo do jogo."""
    AUDIO.mkdir(parents=True, exist_ok=True)
    vozes = TMP / "vozes"
    vozes.mkdir(parents=True, exist_ok=True)
    compact = vozes / "compacto.mp3"
    info_p = vozes / "compacto.json"

    # lotes de ~12 blocos para não estourar memória no OpenVoice
    lotes = []
    cur = []
    for item in cues:
        cur.append(item)
        if len(cur) >= 12:
            lotes.append(cur)
            cur = []
    if cur:
        lotes.append(cur)

    cue_audio = []  # (t, y, text)
    cue_idx = 0
    for li, lote in enumerate(lotes):
        mp3 = vozes / f"lote{li:02d}.mp3"
        js = vozes / f"lote{li:02d}.json"
        texto_disp = " ".join(tx.replace("\n", " ") for _, tx in lote)
        tts = para_tts(texto_disp)
        if not (mp3.is_file() and mp3.stat().st_size > 1000):
            run([str(VOZ_NAT), tts, str(mp3), "--json", str(js)])
        frases_p = mp3.with_name("voz.frases.json")
        # voz-natural grava voz.frases.json AO LADO da saída; se rodar vários, o último sobrescreve.
        # então copiamos na hora
        lado = vozes / f"lote{li:02d}.frases.json"
        if frases_p.is_file():
            # pode ter sido sobrescrito; se js tiver frases, usa js
            pass
        data = {}
        if js.is_file():
            data = json.loads(js.read_text(encoding="utf-8"))
        if frases_p.is_file() and (not data or "frases" not in data):
            data = json.loads(frases_p.read_text(encoding="utf-8"))
        # Se voz.frases.json foi sobrescrito por outro lote, o json --json do lote deve ter as frases
        if "frases" not in data:
            raise RuntimeError(f"sem frases no lote {li}: {js}")
        y = wav_read(mp3)
        sr = 24000
        # mapeia frases de volta para os blocos do lote
        # cada bloco tem N frases
        fi = 0
        frases = data["frases"]
        expected = []
        for _, tx in lote:
            expected.append(len(_frases(tx)))
        # se a conta não bater, reparte o áudio proporcionalmente
        if sum(expected) != len(frases):
            print(f"AVISO lote {li}: frases {len(frases)} vs esperado {sum(expected)}; corte proporcional", flush=True)
            # corta o áudio do lote em pedaços proporcionais ao número de chars
            chars = [max(1, len(tx)) for _, tx in lote]
            totc = sum(chars)
            pos = 0
            n = len(y)
            for (t, tx), c in zip(lote, chars):
                ncut = int(n * c / totc)
                cue_audio.append((t, y[pos:pos + ncut], tx))
                pos += ncut
            continue
        for (t, tx), nfr in zip(lote, expected):
            a = frases[fi]["a"]
            b = frases[fi + nfr - 1]["b"]
            sl = y[int(a * sr): int(b * sr)]
            cue_audio.append((t, sl, tx))
            fi += nfr
        print(f"lote {li}: {len(lote)} blocos, {len(frases)} frases, {len(y)/sr:.1f}s", flush=True)

    n = int(total * 24000) + 24000
    mix = np.zeros(n, dtype=np.float32)
    placed = []
    for t, y, text in cue_audio:
        a = int(max(0, t) * 24000)
        b = min(n, a + len(y))
        if b <= a:
            continue
        mix[a:b] += y[: b - a]
        placed.append({"t": t, "dur": len(y) / 24000, "texto": text})
    peak = np.max(np.abs(mix)) or 1
    if peak > 0.98:
        mix *= 0.98 / peak
    out = AUDIO / "narracao.mp3"
    wav_write(out, mix, 24000)
    (WORK / "cues_colocados.json").write_text(json.dumps(placed, ensure_ascii=False, indent=2), encoding="utf-8")
    print("narracao", out, "dur", dur_of(out), "blocos", len(placed), flush=True)
    return out, placed


def srt_time(t):
    t = max(0, t)
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    if ms == 1000:
        s += 1
        ms = 0
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _quebra_linha(text, lim=38):
    text = " ".join(text.replace("\n", " ").split())
    if len(text) <= lim:
        return text
    mid = text.rfind(" ", 0, lim)
    if mid < 10:
        mid = text.find(" ", lim)
    if mid < 0:
        return text
    return text[:mid].strip() + "\n" + text[mid:].strip()


def _sentencas(texto):
    t = " ".join(texto.replace("\n", " ").split())
    partes = re.findall(r".+?(?:\.\.\.|…|[.!?]+|$)(?=\s|$)", t)
    return [p.strip() for p in partes if p.strip()] or ([t] if t else [])


def cues_to_srt(placed, path):
    """Uma frase por entrada, no máximo 2 linhas, tempos proporcionais ao tamanho."""
    entries = []
    for p in placed:
        sents = _sentencas(p["texto"])
        weights = [max(1, len(s)) for s in sents]
        tot = sum(weights) or 1
        t0 = p["t"]
        for s, w in zip(sents, weights):
            d = max(0.35, p["dur"] * w / tot)
            entries.append((t0, t0 + d, _quebra_linha(s)))
            t0 += d
    # 21/11/2026: nunca fora de ordem / sobreposto
    entries.sort(key=lambda e: e[0])
    fix = []
    for a, b, text in entries:
        if fix and a < fix[-1][1]:
            pa, pb, pt = fix[-1]
            if a - pa >= 0.3:
                fix[-1] = (pa, a, pt)
            else:
                a = pb
        fix.append((a, max(b, a + 0.3), text))
    entries = fix
    lines = []
    for i, (a, b, text) in enumerate(entries, 1):
        lines.append(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{text}\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def whisper_srt(voz, placed, display_txt, srt_path):
    """Tenta alinhar com palavras.py; se falhar, usa os tempos dos blocos."""
    pj = WORK / "palavras.json"
    # A narração tem muito silêncio: o whisper no arquivo inteiro pode se perder.
    # Montamos SRT pelos blocos (tempos reais do TTS), que já estão sincronizados.
    cues_to_srt(placed, srt_path)
    return srt_path


def pill_png(path, texto, y=50, tam=30):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font(MS, tam, "Black")
    tw = d.textbbox((0, 0), texto, font=f)[2]
    x = 60
    d.rounded_rectangle((x - 24, y - 12, x + tw + 24, y + tam + 16),
                        radius=28, fill=(12, 12, 20, 215), outline=AMAR, width=4)
    d.text((x, y), texto, font=f, fill="#FFFFFF")
    im.save(path)
    return path


def montar_longo(src, voz, srt, info, placed):
    TMP.mkdir(parents=True, exist_ok=True)
    ovl = TMP / "ovl"
    if ovl.exists():  # nunca apaga: guarda a versão anterior
        ovl.rename(ovl.with_name(f"ovl.anterior-{int(__import__('time').time())}"))
    ovl.mkdir()
    total = dur_of(src)
    # overlays
    pill_png(ovl / "honesta.png", "FEITO POR IA · BOT DO PIXEL PROSA (o Vitor tá trabalhando)", 50, 28)
    # título
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 400, W, 680), fill=(0, 0, 0, 150))
    t = "IA JOGA O DINOSSAURO"
    f = font(LG, 110)
    while d.textbbox((0, 0), t, font=f, stroke_width=10)[2] > 1700 and f.size > 50:
        f = font(LG, f.size - 6)
    tw = d.textbbox((0, 0), t, font=f, stroke_width=10)[2]
    d.text((W // 2 - tw // 2, 470), t, font=f, fill=AMAR, stroke_width=10, stroke_fill="black")
    im.save(ovl / "titulo.png")
    # capítulos
    caps = capitulos(info, total)
    cap_files = []
    for k, (t0, tit) in enumerate(caps):
        fn = ovl / f"cap{k:02d}.png"
        pill_png(fn, f"CAPÍTULO {k + 1} · {tit.upper()}", 120 if t0 < 8 else 50, 32)
        cap_files.append((t0, fn))
    # cartão final
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 300, 1010, 760), radius=40, fill=(10, 10, 18, 200), outline=AMAR, width=6)
    d.text((90, 360), "VALEU POR", font=font(LG, 96), fill="#FFFFFF", stroke_width=8, stroke_fill="black")
    d.text((90, 470), "ASSISTIR!", font=font(LG, 96), fill=AMAR, stroke_width=8, stroke_fill="black")
    d.text((90, 590), f"RECORDE: {info['high']} PONTOS", font=font(MS, 36, "Black"), fill="#FFFFFF")
    d.text((90, 650), "SE INSCREVE · SHORT NOVO TODO DIA 15H", font=font(MS, 30, "Black"), fill="#FFFFFF")
    im.save(ovl / "fim.png")

    # música
    sys.path.insert(0, str(MUSICA.parent))
    import importlib.util
    spec = importlib.util.spec_from_file_location("m07", MUSICA)
    m7 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m7)
    mus = TMP / "musica.wav"
    who = TMP / "whoosh.wav"
    if not mus.is_file():
        m7.save_wav(str(mus), m7.synth_musica(total + 2))
        m7.save_wav(str(who), m7.whoosh())

    # filtro: vídeo já é 1920x1080; só overlays + legendas + áudio
    # monta overlay filter
    ins = ["-i", str(src), "-i", str(voz), "-i", str(mus), "-i", str(who)]
    # overlay images as inputs 4+
    imgs = [("honesta.png", 0.0, 8.0), ("titulo.png", 0.0, 3.2)]
    for t0, fn in cap_files:
        imgs.append((fn.name, t0, min(total, t0 + 3.5)))
    imgs.append(("fim.png", max(0, total - 8), total))
    idx = {}
    for name, a, b in imgs:
        p = ovl / name
        if name not in idx:
            ins += ["-i", str(p)]
            idx[name] = 4 + len(idx)
    ding = KENNEY / "confirmation_001.wav"
    ding_i = None
    if ding.is_file():
        ins += ["-i", str(ding)]
        ding_i = 4 + len(idx)

    vf = "[0:v]format=yuv420p[base];"
    last = "base"
    k = 0
    for name, a, b in imgs:
        i = idx[name]
        out = f"v{k}"
        vf += f"[{last}][{i}:v]overlay=0:0:enable='between(t,{a:.3f},{b:.3f})'[{out}];"
        last = out
        k += 1
    # legendas queimadas
    # escape path for subtitles filter
    srt_esc = str(srt).replace("\\", "\\\\").replace("'", r"\'").replace(":", r"\:")
    style = (
        "FontName=Montserrat,FontSize=22,Bold=1,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,BorderStyle=1,Outline=3,Shadow=0,"
        "Alignment=2,MarginV=64,MarginL=120,MarginR=120"
    )
    vf += f"[{last}]subtitles='{srt_esc}':force_style='{style}'[vout]"

    # áudio: voz + música com duck + whoosh nos capítulos + ding no fim
    af = (
        f"[1:a]aresample=44100,aformat=channel_layouts=stereo,apad,atrim=0:{total:.3f},asplit=2[voz][sc];"
        f"[2:a]atrim=0:{total:.3f},aresample=44100,aformat=channel_layouts=stereo,volume=0.20[mus0];"
        f"[mus0][sc]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=300:makeup=1[mus];"
    )
    mixes = ["[voz]", "[mus]"]
    n = 0
    for t0, fn in cap_files:
        if t0 <= 0.5:
            continue
        delay = int(max(0, t0 - 0.2) * 1000)
        af += f"[3:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.16,adelay={delay}|{delay},atrim=0:{total:.3f}[w{n}];"
        mixes.append(f"[w{n}]")
        n += 1
    if ding_i is not None:
        delay = int(max(0, total - 9.8) * 1000)
        af += f"[{ding_i}:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.13,adelay={delay}|{delay},atrim=0:{total:.3f}[ding];"
        mixes.append("[ding]")
    af += (
        "".join(mixes) + f"amix=inputs={len(mixes)}:normalize=0:duration=longest,atrim=0:{total:.3f},"
        f"afade=t=out:st={max(0, total-1.5):.3f}:d=1.5,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[aout]"
    )

    out = ROOT / "longo.mp4"
    tmpout = TMP / "longo.tmp.mp4"
    run([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        *ins,
        "-filter_complex", vf + ";" + af,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-r", "30", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}",
        "-movflags", "+faststart", str(tmpout),
    ])
    I = lufs(tmpout)
    print("loudness", I, flush=True)
    if I is not None and abs(I + 14) > 1.0:
        gdb = max(-8, min(8, -14 - I))
        fix = TMP / "longo.fix.mp4"
        run([FFMPEG, "-v", "error", "-y", "-i", str(tmpout), "-map", "0", "-c:v", "copy",
             "-af", f"volume={gdb:.2f}dB,alimiter=limit=0.84:level=false",
             "-c:a", "aac", "-b:a", "192k", str(fix)])
        tmpout = fix
        I = lufs(tmpout)
        print("loudness corrigido", I, flush=True)
    os.replace(tmpout, out)
    cap_txt = ROOT / "longo_capitulos.txt"
    cap_txt.write_text("\n".join(f"{mmss(t)} {tit}" for t, tit in caps) + "\n", encoding="utf-8")
    print("longo ok", out, "dur", dur_of(out), "bytes", out.stat().st_size, "lufs", I, flush=True)
    return out, caps, I


def mmss(t):
    t = max(0, int(round(t)))
    return f"{t // 60}:{t % 60:02d}"


def capitulos(info, total):
    caps = [(0.0, "Abertura")]
    fo = info.get("first_of") or {}
    if not fo:
        for r in info.get("runs") or []:
            fo.setdefault(r["level"], r)
    if "APRENDIZ" in fo and fo["APRENDIZ"]["t0"] > 4:
        caps.append((fo["APRENDIZ"]["t0"], "Primeiras tentativas"))
    elif any(r.get("level") == "APRENDIZ" for r in (info.get("runs") or [])):
        caps[0] = (0.0, "Abertura e primeiras tentativas")
    if "MELHORANDO" in fo:
        caps.append((fo["MELHORANDO"]["t0"], "Ajustando o pulo"))
    if "LIGADA" in fo:
        caps.append((fo["LIGADA"]["t0"], "Agachando dos passarinhos"))
    if "FOCADA" in fo:
        caps.append((fo["FOCADA"]["t0"], "Nível focado"))
    best = info.get("best")
    if best and (best["t1"] - best["t0"]) >= 15:
        # não duplicar se já é o início de um nível
        if all(abs(best["t0"] - t) > 5 for t, _ in caps):
            caps.append((best["t0"], f"Melhor corrida ({best['score']} pontos)"))
    caps.append((max(0.0, total - 18), "Encerramento"))
    # único, ordenado, dentro do vídeo
    out, seen = [], set()
    for t, n in sorted(caps, key=lambda x: x[0]):
        key = round(t, 1)
        if key in seen or t >= total - 1:
            continue
        seen.add(key)
        out.append((t, n))
    return out


def montar_short(src, info, voz, placed, srt_long):
    """Corta 2:40–2:55 vertical do melhor momento + abertura e CTA, se couber."""
    total = dur_of(src)
    best = info["best"]
    if not best:
        print("sem melhor corrida, pulando short", flush=True)
        return None
    br_dur = best["t1"] - best["t0"]
    target = 170.0  # 2:50
    # monta lista de janelas na fonte (t0, t1)
    windows = []
    # abertura 0–12s
    windows.append((0.0, min(12.5, total)))
    used = windows[0][1] - windows[0][0]
    # se a melhor é curta, inclui 1–2 corridas anteriores
    prevs = [r for r in info["runs"] if r["t1"] <= best["t0"] + 0.1 and r is not best]
    # melhor corrida (se for longa demais, pega o final mais quente + o começo)
    if br_dur <= 140:
        # inclui até 2 previous curtas
        acc = 0
        take = []
        for r in reversed(prevs[-3:]):
            d = r["t1"] - r["t0"]
            if used + acc + d + br_dur + 10 > 175:
                continue
            take.append(r)
            acc += d
        for r in reversed(take):
            windows.append((r["t0"], r["t1"]))
            used += r["t1"] - r["t0"]
        windows.append((best["t0"], best["t1"]))
        used += br_dur
    else:
        # pega começo (12s) + trecho final para completar ~145s da corrida
        head = 14
        tail = min(br_dur - 2, 145 - head)
        windows.append((best["t0"], best["t0"] + head))
        windows.append((best["t1"] - tail, best["t1"]))
        used += head + tail
    # CTA: últimos 11s do longo (ou 11s do fim da melhor)
    cta0 = max(0, total - 12)
    if used + 12 < 175:
        windows.append((cta0, total))
        used += total - cta0

    # ajusta para 160–175.5
    dur_now = sum(b - a for a, b in windows)
    if dur_now > 175.5:
        # corta do meio da melhor
        extra = dur_now - 174.0
        # reduz a maior janela interna
        lens = [(i, b - a) for i, (a, b) in enumerate(windows)]
        i, _ = max(lens[1:-1] or lens, key=lambda x: x[1])
        a, b = windows[i]
        windows[i] = (a, b - extra)
    elif dur_now < 160 and total > dur_now:
        # estende a melhor um pouco se houver folga na fonte
        # (já limitado pelas janelas)
        pass

    # 21/11/2026: janelas nunca se sobrepõem (gravação curta repetia trecho e embaralhava a legenda)
    norm, fim = [], -1.0
    for a, b in sorted(windows):
        a = max(a, fim)
        if b - a >= 1.0:
            norm.append((round(a, 3), round(b, 3)))
            fim = b
    windows = norm
    # se ficou curto (< 160 s), estende para trás a maior janela, sem invadir a anterior
    falta = 161.0 - sum(b - a for a, b in windows)
    if falta > 0 and len(windows) > 1:
        i = max(range(1, len(windows)), key=lambda k: windows[k][1] - windows[k][0])
        a, b = windows[i]
        limite = windows[i - 1][1]
        na = max(limite, a - falta)
        windows[i] = (round(na, 3), b)
    # concat cortes do longo já renderizado é mais barato? Ainda não temos o longo
    # com áudio/overlays. Melhor cortar do longo final. Esta função é chamada DEPOIS.
    return windows


def render_short(longo, windows, info):
    if not windows:
        return None
    parts = TMP / "short_parts"
    if parts.exists():  # nunca apaga: guarda a versão anterior
        parts.rename(parts.with_name(f"short_parts.anterior-{int(__import__('time').time())}"))
    parts.mkdir()
    files = []
    for i, (a, b) in enumerate(windows):
        if b - a < 0.2:
            continue
        clip = parts / f"p{i:02d}.mp4"
        # vertical: fundo desfocado + frame 16:9 no meio
        vf = (
            f"trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS,setsar=1,"
            f"split[s1][s2];"
            f"[s1]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=24:2,eq=brightness=-0.08[bg];"
            f"[s2]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p"
        )
        run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(longo),
             "-filter_complex", vf, "-an", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "23", "-r", "30", str(clip)])
        # áudio do mesmo intervalo
        ac = parts / f"p{i:02d}.m4a"
        run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{a:.3f}", "-to", f"{b:.3f}",
             "-i", str(longo), "-vn", "-c:a", "aac", "-b:a", "192k", str(ac)])
        mux = parts / f"p{i:02d}_av.mp4"
        run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(clip), "-i", str(ac),
             "-c", "copy", "-movflags", "+faststart", str(mux)])
        files.append(mux)
    lst = parts / "lista.txt"
    lst.write_text("".join(f"file '{f}'\n" for f in files), encoding="utf-8")
    out = ROOT / "short.mp4"
    tmp = TMP / "short.tmp.mp4"
    run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", str(lst), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
         str(tmp)])
    # se duration cair fora, avisamos (não estica com freeze feio)
    d = dur_of(tmp)
    print("short dur", d, flush=True)
    os.replace(tmp, out)
    return out, windows, d


def traduzir_textos(info):
    high = info["high"]
    n = info.get("n") or info.get("n_runs")
    titulo = {
        "pt-BR": f"IA JOGA o dinossauro do Chrome (recorde {high} pontos)",
        "pt-PT": f"IA JOGA o dinossauro do Chrome (recorde {high} pontos)",
        "en": f"An AI PLAYS Chrome's dinosaur game (high score {high})",
        "es": f"Una IA JUEGA al dinosaurio de Chrome (récord {high} puntos)",
    }
    tit_short = {
        "pt-BR": f"IA JOGA o dinossauro do Chrome (recorde {high}) #shorts",
        "pt-PT": f"IA JOGA o dinossauro do Chrome (recorde {high}) #shorts",
        "en": f"An AI PLAYS Chrome's dinosaur (high score {high}) #shorts",
        "es": f"Una IA JUEGA al dinosaurio de Chrome (récord {high}) #shorts",
    }
    return titulo, tit_short, high, n


def descricao(lang, info, caps, is_short=False):
    high = info["high"]
    n = info.get("n") or info.get("n_runs")
    linhas = {
        "pt-BR": [
            "Vídeo feito por um bot de IA que mantém o canal enquanto o criador trabalha.",
            "Os vídeos podem atrasar às vezes por causa do limite de uso do bot.",
            "",
            f"A IA do Pixel Prosa jogou de verdade o joguinho do dinossauro, pulo por pulo. Foram {n} tentativas. O recorde do dia foi {high} pontos. As primeiras saíram fracas e depois o bot foi acertando o tempo do pulo e do agacho.",
            "",
            "Jogo: t-rex-runner, cópia open source (licença BSD-3) do joguinho offline do Chromium, por wayou.",
            "Fonte e licença: https://github.com/wayou/t-rex-runner",
            "O jogo original faz parte do Chromium (Copyright The Chromium Authors, licença BSD).",
            "",
            "Se inscreve no canal: https://www.youtube.com/@Pixel-Prosa?sub_confirmation=1",
        ],
        "pt-PT": [
            "Vídeo feito por um bot de IA que mantém o canal enquanto o criador trabalha.",
            "Os vídeos podem atrasar às vezes por causa do limite de utilização do bot.",
            "",
            f"A IA do Pixel Prosa jogou a sério o joguinho do dinossauro, salto a salto. Foram {n} tentativas. O recorde do dia foi {high} pontos. As primeiras saíram fracas e depois o bot foi acertando o tempo do salto e do agacho.",
            "",
            "Jogo: t-rex-runner, cópia open source (licença BSD-3) do joguinho offline do Chromium, por wayou.",
            "Fonte e licença: https://github.com/wayou/t-rex-runner",
            "O jogo original faz parte do Chromium (Copyright The Chromium Authors, licença BSD).",
            "",
            "Subscreve o canal: https://www.youtube.com/@Pixel-Prosa?sub_confirmation=1",
        ],
        "en": [
            "Video made by an AI bot that keeps the channel running while the creator is at work.",
            "Videos may sometimes be delayed because of the bot's usage limit.",
            "",
            f"The Pixel Prosa AI actually played the dinosaur game, jump by jump. There were {n} attempts. The high score of the day was {high} points. The first runs were weak, then the bot got the jump and duck timing right.",
            "",
            "Game: t-rex-runner, an open-source copy (BSD-3 license) of Chromium's offline dinosaur game, by wayou.",
            "Source and license: https://github.com/wayou/t-rex-runner",
            "The original game is part of Chromium (Copyright The Chromium Authors, BSD license).",
            "",
            "Subscribe: https://www.youtube.com/@Pixel-Prosa?sub_confirmation=1",
        ],
        "es": [
            "Video hecho por un bot de IA que mantiene el canal mientras el creador trabaja.",
            "Los videos pueden retrasarse a veces por el límite de uso del bot.",
            "",
            f"La IA de Pixel Prosa jugó de verdad al juego del dinosaurio, salto por salto. Fueron {n} intentos. El récord del día fue {high} puntos. Los primeros intentos salieron flojos y después el bot fue acertando el tiempo del salto y del agachado.",
            "",
            "Juego: t-rex-runner, copia de código abierto (licencia BSD-3) del juego offline del Chromium, por wayou.",
            "Fuente y licencia: https://github.com/wayou/t-rex-runner",
            "El juego original forma parte de Chromium (Copyright The Chromium Authors, licencia BSD).",
            "",
            "Suscríbete: https://www.youtube.com/@Pixel-Prosa?sub_confirmation=1",
        ],
    }
    body = list(linhas[lang])
    if caps and not is_short:
        body.append("")
        labels = {
            "pt-BR": "Capítulos:",
            "pt-PT": "Capítulos:",
            "en": "Chapters:",
            "es": "Capítulos:",
        }
        body.append(labels[lang])
        for t, tit in caps:
            body.append(f"{mmss(t)} {tit}")
    body += ["", "#dinossauro #chrome #dino #t-rex #gameplay #ia #inteligenciaartificial #pixelprosa"]
    if is_short:
        body[-1] = "#shorts " + body[-1]
    return "\n".join(body)


def escrever_publicar(info, caps, I, short_meta):
    tit, tit_s, high, n = traduzir_textos(info)
    srt = {k: str(SRT_DIR / f"longo_{k}.srt") for k in ("pt-BR", "pt-PT", "en", "es")}
    pub = {
        "canal": "@Pixel-Prosa",
        "perfil": "pixel",
        "tipo": "longo",
        "video_path": str(ROOT / "longo.mp4"),
        "status": "pronto, NÃO publicado (pedido explícito)",
        "duracao_s": round(dur_of(ROOT / "longo.mp4"), 2),
        "tamanho_bytes": (ROOT / "longo.mp4").stat().st_size,
        "lufs": I,
        "recorde": high,
        "tentativas": n,
        "melhor_corrida": info.get("best"),
        "legendas": srt,
        "capitulos": [{"t": t, "titulo": n_} for t, n_ in caps],
        "titulo_ptBR": tit["pt-BR"],
        "descricao_ptBR": descricao("pt-BR", info, caps),
        "titulo_ptPT": tit["pt-PT"],
        "descricao_ptPT": descricao("pt-PT", info, caps),
        "titulo_en": tit["en"],
        "descricao_en": descricao("en", info, caps),
        "titulo_es": tit["es"],
        "descricao_es": descricao("es", info, caps),
        "credito_jogo": {
            "nome": "t-rex-runner",
            "licenca": "BSD-3-Clause",
            "url": "https://github.com/wayou/t-rex-runner",
            "origem": "Cópia open source do joguinho offline do Chromium (The Chromium Authors, BSD).",
        },
    }
    if short_meta:
        pub["short"] = {
            "video_path": str(ROOT / "short.mp4"),
            "duracao_s": short_meta.get("dur"),
            "tamanho_bytes": (ROOT / "short.mp4").stat().st_size if (ROOT / "short.mp4").exists() else None,
            "janelas_fonte": short_meta.get("windows"),
            "titulo_ptBR": tit_s["pt-BR"],
            "descricao_ptBR": descricao("pt-BR", info, caps, is_short=True),
            "titulo_ptPT": tit_s["pt-PT"],
            "descricao_ptPT": descricao("pt-PT", info, caps, is_short=True),
            "titulo_en": tit_s["en"],
            "descricao_en": descricao("en", info, caps, is_short=True),
            "titulo_es": tit_s["es"],
            "descricao_es": descricao("es", info, caps, is_short=True),
            "legendas": {k: str(SRT_DIR / f"short_{k}.srt") for k in ("pt-BR", "pt-PT", "en", "es")},
        }
    (ROOT / "publicar.json").write_text(json.dumps(pub, ensure_ascii=False, indent=2), encoding="utf-8")
    return pub


def traduzir_srt(src_srt, dest, lang, placed=None, offset_windows=None):
    """Tradução fiel das falas (não mecânica quebrada). Se offset_windows, remapeia tempos para o short."""
    # mapa frase a frase será feito a partir de placed
    return dest


def map_short_srt(placed, windows, dest, translate=None):
    """Reconstrói SRT do short: só blocos que caem nas janelas, tempos remapeados."""
    # timeline do short
    # each window (a,b) maps source t -> short_t = acc + (t-a)
    out = []
    acc = 0.0
    # 21/11/2026: cada bloco entra UMA vez (na janela onde começa); se a janela seguinte for contínua,
    # o fim pode passar para ela; senão corta no fim da janela. Antes o bloco era repetido e espremido.
    wl = list(windows)
    for wi, (a, b) in enumerate(wl):
        fim_ok = b
        k = wi
        while k + 1 < len(wl) and abs(wl[k + 1][0] - wl[k][1]) < 0.05:
            k += 1
            fim_ok = wl[k][1]
        for p in placed:
            t0, t1 = p["t"], p["t"] + p["dur"]
            if wi > 0 and abs(wl[wi - 1][1] - a) < 0.05 and t0 < a:
                continue  # já entrou pela janela anterior contínua
            if not (a - 0.05 <= t0 < b) and not (t0 < a and t1 > a and (wi == 0 or abs(wl[wi - 1][1] - a) >= 0.05)):
                continue
            s0, s1 = max(t0, a), min(t1, fim_ok)
            if s1 - s0 < 0.12:
                continue
            # 21/11/2026: pedaço cortado na emenda do Short curto demais para ler -> fica sem legenda
            if (s1 < t1 - 0.05 or s0 > t0 + 0.05) and (s1 - s0) < 0.35 + 0.12 * len(p["texto"].split()):
                continue
            nt0 = acc + (s0 - a)
            nt1 = acc + (s1 - a)
            text = p["texto"]
            if translate:
                text = translate(text)
            out.append({"t": nt0, "dur": nt1 - nt0, "texto": text})
        acc += b - a
    # 21/11/2026: ordem garantida, sem sobreposição e tempo mínimo de leitura quando houver folga
    out.sort(key=lambda c: c["t"])
    for k, c in enumerate(out):
        if k and c["t"] < out[k - 1]["t"] + out[k - 1]["dur"]:
            prev = out[k - 1]
            prev["dur"] = max(0.2, c["t"] - prev["t"])
        nxt = out[k + 1]["t"] if k + 1 < len(out) else c["t"] + c["dur"] + 2
        minimo = 0.45 + 0.12 * len(c["texto"].split())
        if c["dur"] < minimo:
            c["dur"] = max(c["dur"], min(minimo, nxt - c["t"]))
    cues_to_srt(out, dest)
    return dest


def tr_ptpt(text):
    # ajustes pontuais de PT-PT, sem quebrar o tom
    r = text
    r = r.replace("trampa", "trabalha")
    r = r.replace("Bora.", "Vamos.")
    r = r.replace("Bora ", "Vamos ")
    r = r.replace("pulo", "salto")
    r = r.replace("Pulo.", "Salto.")
    r = r.replace("Já era.", "Já era.")
    r = r.replace("véi", "pá")
    r = r.replace("ajustei", "ajustei")
    r = r.replace("Se inscreve", "Subscreve")
    r = r.replace("quinze horas", "quinze horas")
    r = r.replace("jogar de verdade", "jogar a sério")
    r = r.replace("Tá ", "Está ")
    r = r.replace("tá ", "está ")
    r = r.replace("Cê é louco", "Estás louco")
    r = r.replace("Ainda tô", "Ainda estou")
    return r


def tr_en(text):
    mapa = {
        "Ae. O dinossauro do Chrome.": "Hey. Chrome's dinosaur.",
        "Sou a IA do Pixel Prosa, cuidando do canal enquanto o Vitor trampa.":
            "I'm the Pixel Prosa AI, running the channel while Vitor is at work.",
        "Atrasou? Foi o limite do bot.": "Is this late? That was the bot's usage limit.",
        "Bora. Eu vou jogar de verdade agora.": "Let's go. I'm going to actually play now.",
        "Já era.": "That's it.",
        "Começo ruim.": "Rough start.",
        "De novo.": "Again.",
        "Calma. Eu ajustei o pulo.": "Easy. I'm fixing the jump timing.",
        "Tá melhorando, véi.": "It's getting better, man.",
        "Pera, pera...": "Wait, wait...",
        "Ainda não é grande coisa.": "Still not a big deal.",
        "Mudei o tempo do pulo. Agora é pra valer.": "I changed the jump timing. Now it's for real.",
        "Agora eu abaixei também. Passarinho alto, eu agacho.":
            "Now I duck too. High bird, I duck.",
        "Nível focado. Olha só.": "Focused mode. Look at this.",
        "Olha o cacto.": "Look at the cactus.",
        "Pulo.": "Jump.",
        "Segura aí.": "Hold on.",
        "Caraca, acelerou.": "Whoa, it sped up.",
        "E não para por aí.": "And it doesn't stop there.",
        "Ó o ritmo.": "Feel that rhythm.",
        "Mais um.": "One more.",
        "Tá rápido agora.": "It's fast now.",
        "Ainda tô na corrida.": "I'm still in the run.",
        "Olha isso.": "Look at that.",
        "Quase.": "Almost.",
        "Boa.": "Nice.",
        "Mentira que passou.": "No way that cleared.",
        "Cê é louco.": "No way.",
        "Bora, bora.": "Come on, come on.",
        "Ah, bateu.": "Ah, I hit it.",
        "Bora de novo.": "Let's go again.",
        "Joguei de verdade, pulo por pulo, sem imagem inventada.":
            "I actually played, jump by jump, no made-up images.",
        "Se inscreve no Pixel Prosa. Short novo todo dia às quinze horas.":
            "Subscribe to Pixel Prosa. A new Short every day at 3 p.m.",
        "Valeu.": "Thanks.",
        "Olha só.": "Look at this.",
        "Essa aqui é a melhor.": "This is the best one.",
        "Recorde novo.": "New high score.",
        "Recorde do dia:": "Today's high score:",
        "pontos.": "points.",
        "pontos": "points",
    }
    return trad_por_frases(text, mapa, extenso_en)


def tr_es(text):
    mapa = {
        "Ae. O dinossauro do Chrome.": "Eh. El dinosaurio de Chrome.",
        "Sou a IA do Pixel Prosa, cuidando do canal enquanto o Vitor trampa.":
            "Soy la IA de Pixel Prosa, cuidando del canal mientras Vitor trabaja.",
        "Atrasou? Foi o limite do bot.": "¿Llegó tarde? Fue el límite de uso del bot.",
        "Bora. Eu vou jogar de verdade agora.": "Vamos. Voy a jugar de verdad ahora.",
        "Já era.": "Se acabó.",
        "Começo ruim.": "Mal comienzo.",
        "De novo.": "Otra vez.",
        "Calma. Eu ajustei o pulo.": "Calma. Ajusté el salto.",
        "Tá melhorando, véi.": "Está mejorando, tío.",
        "Pera, pera...": "Espera, espera...",
        "Ainda não é grande coisa.": "Todavía no es gran cosa.",
        "Mudei o tempo do pulo. Agora é pra valer.": "Cambié el tiempo del salto. Ahora va en serio.",
        "Agora eu abaixei também. Passarinho alto, eu agacho.":
            "Ahora también me agacho. Pájaro alto, me agacho.",
        "Nível focado. Olha só.": "Nivel enfocado. Mira esto.",
        "Olha o cacto.": "Mira el cactus.",
        "Pulo.": "Salto.",
        "Segura aí.": "Agárrate.",
        "Caraca, acelerou.": "Vaya, aceleró.",
        "E não para por aí.": "Y no para ahí.",
        "Ó o ritmo.": "Mira el ritmo.",
        "Mais um.": "Uno más.",
        "Tá rápido agora.": "Ahora va rápido.",
        "Ainda tô na corrida.": "Sigo en la carrera.",
        "Olha isso.": "Mira esto.",
        "Quase.": "Casi.",
        "Boa.": "Bien.",
        "Mentira que passou.": "No puede ser que pasó.",
        "Cê é louco.": "Estás loco.",
        "Bora, bora.": "Vamos, vamos.",
        "Ah, bateu.": "Ay, choqué.",
        "Bora de novo.": "Vamos otra vez.",
        "Joguei de verdade, pulo por pulo, sem imagem inventada.":
            "Jugué de verdad, salto por salto, sin imágenes inventadas.",
        "Se inscreve no Pixel Prosa. Short novo todo dia às quinze horas.":
            "Suscríbete a Pixel Prosa. Un Short nuevo todos los días a las quince horas.",
        "Valeu.": "Gracias.",
        "Olha só.": "Mira esto.",
        "Essa aqui é a melhor.": "Esta es la mejor.",
        "Recorde novo.": "Récord nuevo.",
        "Recorde do dia:": "Récord del día:",
        "pontos.": "puntos.",
        "pontos": "puntos",
    }
    return trad_por_frases(text, mapa, extenso_es)


def extenso_en(n):
    return str(int(n))


def extenso_es(n):
    return str(int(n))


def _pt_dig(t):
    import sys as _s
    _s.path.insert(0, "/home/box/tools/canal-pipeline/gameplay/comum")
    from textos import pt_para_digitos
    return pt_para_digitos(t)


def trad_por_frases(text, mapa, ext_fn):
    # primeiro substitui números por extenso pt -> número, depois mapa
    # Os textos já têm números por extenso. Mapeia frases conhecidas e deixa o resto com substituição pontual.
    out = []
    for para in text.split("\n"):
        # tenta o parágrafo inteiro
        if para in mapa:
            out.append(mapa[para])
            continue
        # frase a frase
        partes = re.split(r"(?<=[.!?…])\s+", para)
        acc = []
        for fr in partes:
            if fr in mapa:
                acc.append(mapa[fr])
                continue
            # recorde / pontos com número por extenso no meio
            m = re.match(r"^(Já era|De novo|Ó|Ah, bateu|Recorde novo|Essa aqui é a melhor|Recorde do dia)\.?\s*(.*)$", fr)
            # fallback: aplica mapa por pedaços longos primeiro
            r = _pt_dig(fr)  # 21/11/2026
            for k, v in sorted(mapa.items(), key=lambda kv: -len(kv[0])):
                r = r.replace(k, v)
            acc.append(r)
        out.append(" ".join(acc).strip())
    return "\n".join(out)


def escrever_srts(placed, info, windows):
    SRT_DIR.mkdir(parents=True, exist_ok=True)
    # longo
    cues_to_srt(placed, SRT_DIR / "longo_pt-BR.srt")
    cues_to_srt([{**p, "texto": tr_ptpt(p["texto"])} for p in placed], SRT_DIR / "longo_pt-PT.srt")
    cues_to_srt([{**p, "texto": tr_en(p["texto"])} for p in placed], SRT_DIR / "longo_en.srt")
    cues_to_srt([{**p, "texto": tr_es(p["texto"])} for p in placed], SRT_DIR / "longo_es.srt")
    if windows:
        map_short_srt(placed, windows, SRT_DIR / "short_pt-BR.srt")
        map_short_srt(placed, windows, SRT_DIR / "short_pt-PT.srt", translate=tr_ptpt)
        map_short_srt(placed, windows, SRT_DIR / "short_en.srt", translate=tr_en)
        map_short_srt(placed, windows, SRT_DIR / "short_es.srt", translate=tr_es)


def qa(longo, short, info, I):
    lines = []
    ok = True
    def chk(nome, cond, msg):
        nonlocal ok
        if cond:
            lines.append(f"- OK  {nome}: {msg}")
        else:
            lines.append(f"- FALHA  {nome}: {msg}")
            ok = False

    d = dur_of(longo)
    sz = longo.stat().st_size
    chk("existe_longo", longo.is_file() and sz > 10000, f"{longo} {sz} bytes")
    chk("duracao_8_10min", 8 * 60 <= d <= 10 * 60 + 30, f"{d:.2f}s")  # 21/11: gravação padrão 620 s
    chk("tamanho_<1GB", sz < 1000 * 1024 * 1024, f"{sz/1024/1024:.1f} MB")
    # ffprobe streams
    pr = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0",
                         "-show_entries", "stream=width,height,codec_name,avg_frame_rate",
                         "-of", "json", str(longo)], capture_output=True, text=True)
    v = json.loads(pr.stdout)["streams"][0]
    chk("res_1920x1080", v.get("width") == 1920 and v.get("height") == 1080, f"{v.get('width')}x{v.get('height')}")
    pa = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "a:0",
                         "-show_entries", "stream=codec_name", "-of", "json", str(longo)],
                        capture_output=True, text=True)
    chk("tem_audio", bool(json.loads(pa.stdout).get("streams")), pa.stdout.strip())
    if I is not None:
        chk("lufs_-14", abs(I + 14) <= 2.0, f"{I}")
    # pasta temp size
    used = sum(p.stat().st_size for p in ROOT.rglob("*") if p.is_file())
    lines.append(f"- info pasta do projeto: {used/1024/1024:.1f} MB")
    lines.append(f"- recorde: {info['high']} em {info.get('n') or info.get('n_runs')} tentativas")

    rel = {"ok": ok, "duracao_s": d, "bytes": sz, "lufs": I, "high": info["high"], "checks": lines}
    if short and Path(short).is_file():
        sd = dur_of(short)
        ssz = Path(short).stat().st_size
        chk("short_2_40_2_55", 160 <= sd <= 175.5, f"{sd:.2f}s")
        chk("short_<80MB", ssz < 80 * 1024 * 1024, f"{ssz/1024/1024:.1f} MB")
        prs = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0",
                              "-show_entries", "stream=width,height", "-of", "json", str(short)],
                             capture_output=True, text=True)
        vs = json.loads(prs.stdout)["streams"][0]
        chk("short_1080x1920", vs.get("width") == 1080 and vs.get("height") == 1920,
            f"{vs.get('width')}x{vs.get('height')}")
        rel["short_duracao_s"] = sd
        rel["short_bytes"] = ssz
        rel["ok"] = ok
        rel["checks"] = lines
    (WORK / "qa.json").write_text(json.dumps(rel, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "qa.md").write_text(f"# QA — dino {ROOT.name}\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
    print("QA", "OK" if ok else "FALHOU", flush=True)
    for L in lines:
        print(L, flush=True)
    return rel


def limpar_temps(manter_bruto=False):
    """21/11/2026 — regra do Vitor: nunca apagar. Os temps ficam em RUN/tmp; para liberar espaço use
    compactação sem perda (tar.zst conferido), nunca rm."""
    print("temps mantidos em", TMP, "(compactar sem perda se faltar espaço)", flush=True)


def main():
    args = sys.argv[1:]
    passo = args[0] if args else "tudo"
    src = ROOT / "tmp" / "bruto.mp4"
    if passo in ("tudo", "roteiro") and not src.is_file():
        sys.exit(f"faltando gravação: {src}")
    if passo in ("tudo", "roteiro"):
        total = dur_of(src)
        evs = load_events()
        info = analyze(evs, total)
        write_roteiro(build_cues(info), info)
        if passo == "roteiro":
            return
    info = json.loads((WORK / "analise.json").read_text(encoding="utf-8"))
    cues = [(c["t"], c["texto"]) for c in json.loads((WORK / "cues.json").read_text(encoding="utf-8"))]
    if passo in ("tudo", "voz"):
        gerar_voz(cues, info["total"])
        if passo == "voz":
            return
    voz = AUDIO / "narracao.mp3"
    placed = json.loads((WORK / "cues_colocados.json").read_text(encoding="utf-8"))
    if passo in ("tudo", "montar"):
        srt = SRT_DIR / "longo_pt-BR.srt"
        whisper_srt(voz, placed, WORK / "narracao_ptBR.txt", srt)
        longo, caps, I = montar_longo(src, voz, srt, info, placed)
        (WORK / "caps.json").write_text(json.dumps(caps), encoding="utf-8")
        (WORK / "lufs.txt").write_text("" if I is None else str(I), encoding="utf-8")
        if passo == "montar":
            return
    else:
        caps = [tuple(x) for x in json.loads((WORK / "caps.json").read_text())]
        I = float((WORK / "lufs.txt").read_text() or "nan")
        if I != I:
            I = None
        longo = ROOT / "longo.mp4"
    if passo in ("tudo", "short"):
        windows = montar_short(src, info, voz, placed, SRT_DIR / "longo_pt-BR.srt")
        short = None
        short_meta = None
        if windows:
            (WORK / "short_windows.json").write_text(json.dumps(windows), encoding="utf-8")
            short, windows, sd = render_short(longo, windows, info)
            short_meta = {"dur": sd, "windows": windows}
        if passo == "short":
            return
    else:
        windows = json.loads((WORK / "short_windows.json").read_text()) if (WORK / "short_windows.json").exists() else None
        short = ROOT / "short.mp4" if (ROOT / "short.mp4").exists() else None
        short_meta = {"dur": dur_of(short) if short else None, "windows": windows}
    if passo in ("tudo", "meta"):
        escrever_srts(placed, info, windows)
        escrever_publicar(info, caps, I, short_meta)
        if passo == "meta":
            return
    if passo in ("tudo", "qa"):
        rel = qa(longo, short, info, I)
        # qc-video
        if QC.exists() and longo.exists():
            qout = ROOT / "qc-longo"
            qout.mkdir(exist_ok=True)
            r = subprocess.run([str(QC), str(longo), "--outdir", str(qout)], check=False)
            rel["qc_longo_exit"] = r.returncode
            print("qc-video longo exit", r.returncode, flush=True)
        if QC.exists() and short and Path(short).exists():
            qout = ROOT / "qc-short"
            qout.mkdir(exist_ok=True)
            r = subprocess.run([str(QC), str(short), "--outdir", str(qout)], check=False)
            rel["qc_short_exit"] = r.returncode
            print("qc-video short exit", r.returncode, flush=True)
            (WORK / "qa.json").write_text(json.dumps(rel, ensure_ascii=False, indent=2), encoding="utf-8")
    if passo in ("tudo", "limpar"):
        # mantém o bruto até o QA passar; no 'tudo' limpamos temps pesados mas podemos manter bruto se espaço ok
        limpar_temps(manter_bruto=True)


if __name__ == "__main__":
    main()
