#!/home/box/canalenv/bin/python3
"""LONGO 16:9 (1920x1080) — modelo para vídeos longos de gameplay (ex.: desafio 2048).
Atualização 15/11/2026. Não publica nada.

O que faz:
  - gameplay encaixado em 1920x1080 com fundo desfocado (qualquer resolução de gravação);
  - selo de ABERTURA HONESTA (FEITO POR IA · BOT DO PIXEL PROSA) + cartão de título nos primeiros s;
  - legenda PALAVRA A PALAVRA da narração (faster-whisper; zona segura: faixa y 860–980);
  - faixa de CAPÍTULO no canto (com whoosh) a cada capítulo + capitulos.txt para a descrição;
  - CARTÃO FINAL nos últimos 10 s (lado esquerdo; o lado direito fica livre para a tela final do YouTube);
  - áudio: narração + som do jogo baixo + trilha original (síntese da etapa musica) com ducking
    por sidechain; loudness -14 LUFS conferido e corrigido.

Uso:
  canal-longo --video gravacao.mkv --saida longo.mp4 [--voz narracao.mp3] [--texto narracao.txt]
              [--titulo "IA zerou o 2048"] [--capitulos "0:Abertura,45:Estratégia do canto,300:Vitória"]
              [--inicio 0] [--max-s 0] [--acelerar 1.0] [--voz-em 0.5] [--sem-audio-jogo] [--preset veryfast]
"""
from __future__ import annotations
import argparse, importlib.util, json, os, re, shutil, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FFMPEG = os.environ.get("FFMPEG", "/home/box/tools/bin/ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "/home/box/tools/bin/ffprobe")
DUB_PY = os.environ.get("DUBENV_PY", "/home/box/dubenv/bin/python")
FONTS = Path(os.environ.get("CANAL_FONTS", "/home/box/tools/fonts"))
LG = FONTS / "LuckiestGuy-Regular.ttf"
MS = FONTS / "Montserrat-VariableFont_wght.ttf"
KENNEY = Path(os.environ.get("ASSETS_CC0_AUDIO", "/home/box/tools/assets-cc0/audio")) / "kenney-interface"
W, H, FPS = 1920, 1080, 30
AMAR = "#FFD60A"


def run(c, **kw):
    print("+", " ".join(map(str, c[:6])), "...", flush=True)
    return subprocess.run(c, check=True, **kw)


def font(p, s, var=None):
    f = ImageFont.truetype(str(p), s)
    if var:
        try:
            f.set_variation_by_name(var)
        except Exception:
            pass
    return f


def dur_of(p):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def tem_audio(p):
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def lufs(p):
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(p), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr or "")
    return float(m[-1]) if m else None


def mod07():
    spec = importlib.util.spec_from_file_location("m07", ROOT / "07_musica_sfx.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def pill(img, texto, x, y, tam=34, borda=AMAR, centro=False):
    d = ImageDraw.Draw(img)
    f = font(MS, tam, "Black")
    tw = d.textbbox((0, 0), texto, font=f)[2]
    if centro:
        x = x - tw // 2
    d.rounded_rectangle((x - 24, y - 12, x + tw + 24, y + tam + 16), radius=28, fill=(12, 12, 20, 215), outline=borda, width=4)
    d.text((x, y), texto, font=f, fill="#FFFFFF")


def bloco_img(bl, ativo, y=880):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    toks = [w["w"].upper() for w in bl]
    s = 66
    while True:
        f = font(MS, s, "Black"); fa = font(MS, int(s * 1.12), "Black")
        ws = [d.textbbox((0, 0), t, font=(fa if k == ativo else f), stroke_width=9)[2] for k, t in enumerate(toks)]
        tot = sum(ws) + 18 * (len(toks) - 1)
        if tot <= 1500 or s <= 36:
            break
        s -= 4
    x = W // 2 - tot // 2
    for k, t in enumerate(toks):
        ff = fa if k == ativo else f
        yy = y - (int(s * 0.06) if k == ativo else 0)
        if k == ativo:
            bb = d.textbbox((x, yy), t, font=ff, stroke_width=9)
            d.rounded_rectangle((bb[0] - 8, bb[1] - 4, bb[2] + 8, bb[3] + 6), radius=14, fill=(0, 0, 0, 120))
        d.text((x, yy), t, font=ff, fill=(AMAR if k == ativo else "#FFFFFF"), stroke_width=9, stroke_fill="black")
        x += ws[k] + 18
    return img


def blocos(ws, maxp=4, maxd=1.6):
    out, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) >= maxp or w["w"].endswith((".", "!", "?", ",", "…", ":")) or (cur[-1]["b"] - cur[0]["a"]) > maxd:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def parse_caps(s, total):
    caps = []
    if not s:
        return caps
    if Path(s).is_file():
        d = json.loads(Path(s).read_text(encoding="utf-8"))
        caps = [(float(c["t"]), str(c["titulo"])) for c in d]
    else:
        for part in s.split(","):
            if ":" in part:
                t, tit = part.split(":", 1)
                caps.append((float(t), tit.strip()))
    return sorted([c for c in caps if c[0] < total])


def mmss(t):
    t = int(t); return f"{t // 60}:{t % 60:02d}"


def main(a=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--video", required=True); ap.add_argument("--saida", required=True)
    ap.add_argument("--voz"); ap.add_argument("--texto"); ap.add_argument("--titulo", default="")
    ap.add_argument("--capitulos", default=""); ap.add_argument("--inicio", type=float, default=0.0)
    ap.add_argument("--max-s", type=float, default=0.0); ap.add_argument("--acelerar", type=float, default=1.0)
    ap.add_argument("--voz-em", type=float, default=0.5); ap.add_argument("--sem-audio-jogo", action="store_true")
    ap.add_argument("--preset", default="veryfast"); ap.add_argument("--crf", default="21")
    ap.add_argument("--honesta-s", type=float, default=6.0)
    g = ap.parse_args(a)
    src = Path(g.video).resolve(); out = Path(g.saida).resolve()
    for k in ("voz", "texto"):
        if getattr(g, k):
            setattr(g, k, str(Path(getattr(g, k)).resolve()))
    if g.capitulos and Path(g.capitulos).is_file():
        g.capitulos = str(Path(g.capitulos).resolve())
    tmp = out.parent / (out.stem + "_longo_tmp"); tmp.mkdir(parents=True, exist_ok=True)
    os.chdir(tmp)
    sd = dur_of(src) - g.inicio
    if g.max_s > 0:
        sd = min(sd, g.max_s * g.acelerar)
    total = round(sd / g.acelerar, 3)
    vd = dur_of(g.voz) if g.voz else 0
    if vd + g.voz_em > total:
        print(f"AVISO: narração ({vd:.1f}s) passa do vídeo ({total:.1f}s); o fim será cortado")
    print(f"total {total:.1f}s (fonte {sd:.1f}s, acelerar {g.acelerar}x)")

    # 1) base 1920x1080 com fundo desfocado
    vf = (f"[0:v]trim=start={g.inicio}:duration={sd},setpts=(PTS-STARTPTS)/{g.acelerar},fps={FPS},split[a][b];"
          f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,eq=brightness=-0.12[bg];"
          f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
          f"[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p[v]")
    if not Path("base.mp4").is_file():
        run([FFMPEG, "-v", "error", "-y", "-i", str(src), "-filter_complex", vf, "-map", "[v]", "-an",
             "-c:v", "libx264", "-preset", g.preset, "-crf", "18", "base.tmp.mp4"])
        os.replace("base.tmp.mp4", "base.mp4")

    # 2) overlays
    Path("ovl").mkdir(exist_ok=True)
    els = []
    caps = parse_caps(g.capitulos, total)
    # abertura honesta + título
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pill(im, "FEITO POR IA · BOT DO PIXEL PROSA (o Vitor tá trabalhando)", 60, 50, tam=30)
    im.save("ovl_honesta.png"); els.append((0.0, min(total, g.honesta_s), "ovl_honesta.png"))
    if g.titulo:
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 380, W, 700), fill=(0, 0, 0, 150))
        f = font(LG, 110)
        t = g.titulo.upper()
        while d.textbbox((0, 0), t, font=f, stroke_width=10)[2] > 1700 and f.size > 50:
            f = font(LG, f.size - 6)
        tw = d.textbbox((0, 0), t, font=f, stroke_width=10)[2]
        d.text((W // 2 - tw // 2, 470), t, font=f, fill=AMAR, stroke_width=10, stroke_fill="black")
        im.save("ovl_titulo.png"); els.append((0.0, min(total, 3.0), "ovl_titulo.png"))
    # capítulos
    for k, (t, tit) in enumerate(caps):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        pill(im, f"CAPÍTULO {k + 1} · {tit.upper()}", 60, 120 if t < g.honesta_s else 50, tam=34)
        fn = f"ovl_cap{k:02d}.png"; im.save(fn); els.append((t, min(total, t + 3.5), fn))
    # cartão final (lado esquerdo; direita livre para a tela final do YouTube)
    fim_a = max(0.0, total - 10.0)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 300, 1010, 760), radius=40, fill=(10, 10, 18, 200), outline=AMAR, width=6)
    d.text((90, 360), "VALEU POR", font=font(LG, 96), fill="#FFFFFF", stroke_width=8, stroke_fill="black")
    d.text((90, 470), "ASSISTIR!", font=font(LG, 96), fill=AMAR, stroke_width=8, stroke_fill="black")
    d.text((90, 610), "SE INSCREVE · SHORT NOVO TODO DIA 15H", font=font(MS, 34, "Black"), fill="#FFFFFF")
    im.save("ovl_fim.png"); els.append((fim_a, total, "ovl_fim.png"))
    # legenda palavra a palavra
    if g.voz:
        pj = Path("palavras.json")
        if not pj.is_file():
            cmd = [DUB_PY, str(ROOT / "palavras.py"), str(Path(g.voz).resolve()), str(pj)]
            if g.texto:
                cmd.append(str(Path(g.texto).resolve()))
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
            if r.returncode != 0:
                print("AVISO palavras.py:", (r.stderr or "")[-300:])
        if pj.is_file():
            ws = json.loads(pj.read_text(encoding="utf-8"))["palavras"]
            for w in ws:
                w["a"] += g.voz_em; w["b"] += g.voz_em
            bls = blocos(ws); n = 0
            for bi, bl in enumerate(bls):
                fim_b = bls[bi + 1][0]["a"] if bi + 1 < len(bls) else bl[-1]["b"] + 0.6
                fim_b = min(fim_b, bl[-1]["b"] + 0.5)
                for j, w in enumerate(bl):
                    a0 = w["a"]; b0 = bl[j + 1]["a"] if j + 1 < len(bl) else fim_b
                    if a0 >= total:
                        continue
                    fn = f"ovl/w{n:04d}.png"; bloco_img(bl, j).save(fn)
                    els.append((a0, min(total, max(b0, a0 + 0.08)), fn)); n += 1
            print("legenda palavra a palavra:", n)
    bp = sorted(set([0.0, total] + [round(e[0], 3) for e in els] + [round(min(e[1], total), 3) for e in els]))
    lst = []
    cache = {}
    for k in range(len(bp) - 1):
        t0, t1 = bp[k], bp[k + 1]
        if t1 - t0 < 0.001:
            continue
        m = (t0 + t1) / 2
        ativos = tuple(p for (a0, b0, p) in els if a0 <= m < b0)
        if ativos not in cache:
            im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            for p in ativos:
                im.alpha_composite(Image.open(p).convert("RGBA"))
            fn = f"ovl/c{len(cache):04d}.png"; im.save(fn); cache[ativos] = fn
        lst.append((cache[ativos], t1 - t0))
    with open("ovl/lista.txt", "w") as f:
        for fn, dd in lst:
            f.write(f"file '{os.path.basename(fn)}'\nduration {dd:.4f}\n")
        f.write(f"file '{os.path.basename(lst[-1][0])}'\n")

    # 3) áudio
    m7 = mod07()
    if not Path("musica.wav").is_file():
        m7.save_wav("musica.wav", m7.synth_musica(total + 2))
        m7.save_wav("whoosh.wav", m7.whoosh())
    ding = KENNEY / "confirmation_001.wav"
    inp = ["-i", "base.mp4", "-f", "concat", "-safe", "0", "-i", "ovl/lista.txt", "-i", "musica.wav"]
    n = 3
    afc = [f"[2:a]atrim=0:{total},volume=0.22[mus0]"]
    mixes = []
    sc = None
    if g.voz:
        inp += ["-i", str(Path(g.voz).resolve())]
        d0 = int(g.voz_em * 1000)
        afc.append(f"[{n}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={d0}|{d0},apad,atrim=0:{total},asplit=2[voz][sc]")
        mixes.append("[voz]"); sc = "[sc]"; n += 1
    if not g.sem_audio_jogo and tem_audio(src):
        inp += ["-i", str(src)]
        jv = "0.25" if g.voz else "0.8"
        afc.append(f"[{n}:a]atrim=start={g.inicio}:duration={sd},asetpts=PTS-STARTPTS,"
                   + (f"atempo={g.acelerar}," if 0.5 <= g.acelerar <= 2.0 and g.acelerar != 1.0 else "")
                   + f"aresample=44100,aformat=channel_layouts=stereo,volume={jv}[jogo]")
        mixes.append("[jogo]"); n += 1
    if sc:
        afc.append(f"[mus0]{sc}sidechaincompress=threshold=0.02:ratio=8:attack=15:release=300:makeup=1[mus]")
    else:
        afc.append("[mus0]anull[mus]")
    mixes.append("[mus]")
    sfx = [("whoosh.wav", max(0, t - 0.2), -16) for t, _ in caps if t > 0.5] + ([(str(ding), fim_a + 0.1, -18)] if ding.is_file() else [])
    for k, (fn, t, db) in enumerate(sfx):
        inp += ["-i", fn]
        afc.append(f"[{n}:a]aresample=44100,aformat=channel_layouts=stereo,volume={db}dB,adelay={int(t*1000)}|{int(t*1000)}[x{k}]")
        mixes.append(f"[x{k}]"); n += 1
    afc.append("".join(mixes) + f"amix=inputs={len(mixes)}:normalize=0:duration=longest,atrim=0:{total},"
               f"afade=t=out:st={max(0, total - 1.5)}:d=1.5,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[aout]")
    fc = [f"[1:v]fps={FPS},format=rgba[ov]", "[0:v][ov]overlay=0:0:eof_action=repeat:shortest=0,format=yuv420p[vout]"] + afc
    tmpout = out.with_suffix(".tmp.mp4")
    run([FFMPEG, "-v", "error", "-y"] + inp + ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
         "-c:v", "libx264", "-preset", g.preset, "-crf", g.crf, "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "192k", "-t", str(total), "-movflags", "+faststart", str(tmpout)])
    I = lufs(tmpout)
    print("loudness integrado:", I)
    if I is not None and abs(I + 14) > 1.0:
        gdb = max(-8, min(8, -14 - I)); fix = out.with_suffix(".fix.mp4")
        run([FFMPEG, "-v", "error", "-y", "-i", str(tmpout), "-map", "0", "-c:v", "copy", "-af",
             f"volume={gdb:.2f}dB,alimiter=limit=0.84:level=false", "-c:a", "aac", "-b:a", "192k", str(fix)])
        os.replace(fix, tmpout); I = lufs(tmpout)
    os.replace(tmpout, out)
    if caps:
        (out.parent / (out.stem + "_capitulos.txt")).write_text(
            "\n".join(f"{mmss(t)} {tit}" for t, tit in ([(0.0, caps[0][1])] + caps[1:] if caps[0][0] > 0 else caps)) + "\n", encoding="utf-8")
    rel = {"saida": str(out), "duracao_s": round(dur_of(out), 2), "lufs": I, "capitulos": len(caps), "overlays": len(cache)}
    (out.parent / (out.stem + "_longo.json")).write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
    if not os.environ.get("LONGO_MANTER_TMP"):
        shutil.rmtree(tmp, ignore_errors=True)
    print("longo ok", json.dumps(rel, ensure_ascii=False))


if __name__ == "__main__":
    main()
