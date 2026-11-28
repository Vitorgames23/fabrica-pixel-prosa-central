#!/home/box/canalenv/bin/python3
"""Monta o Short 1080x1920: trailer (mudo) + imagens + overlays + voz + música + sfx.
Atualização 15/11/2026: zoom-punch + flash curto em cada corte (CANAL_PUNCH=0 desliga),
legenda palavra a palavra (caps/palavras_plano.json), selo de abertura honesta, cartão final,
ducking da trilha mais firme, checagem de loudness (-14 LUFS ±1, corrige com ganho) e
saída atômica (grava .tmp.mp4 e só renomeia no fim).
Atualização grande 15/11/2026: CONTROLE DE TAMANHO automático pelo perfil do canal ($CANAL):
  maxrate = (alvo_MB*8/duração) - áudio, limitado a 3400k; se mesmo assim passar do máximo do perfil,
  refaz SÓ o vídeo em 2 passadas no bitrate exato do alvo (áudio copiado). Nunca mais reprova por tamanho.
  CANAL_TAM_MB_ALVO / CANAL_TAM_MB_MAX sobrescrevem; padrão pixel = alvo 70 MB, máx 80 MB.
Atualização 28/11/2026 (Vitor, 'Tudo original'): se o perfil tiver regras_imagem.mostrar_inteiro
(anime/mangá), o material oficial entra INTEIRO, sem recorte nem zoom (contain sobre fundo
desfocado do próprio quadro). Anime: trailer/PV oficial com áudio original duckado sob a narração.
Mangá: capas/artes/prévias oficiais inteiras. Pixel não muda (clipes curtos, mudo, zoom/recorte)."""
from __future__ import annotations
import json, os, re, subprocess
from pathlib import Path
from PIL import Image
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from perfil import carregar as _perfil

WORKDIR = Path(os.environ.get("WORKDIR", "."))
FFMPEG = os.environ.get("FFMPEG", "/home/box/tools/bin/ffmpeg")
FPS = 30
TR_CANDIDATES = ["trailer/trailer.mp4", "trailer/icecaves.mp4"]

PUNCH = os.environ.get("CANAL_PUNCH", "1") != "0"


def run(c):
    subprocess.run(c, check=True)


def punch(i):
    """termo extra de zoom nos primeiros ~6 frames de cada corte (menos o 1º)."""
    return "+0.09*max(0,1-on/6)" if (PUNCH and i > 0) else ""


def flash(i):
    return ",fade=t=in:st=0:d=0.10:color=white" if (PUNCH and i > 0) else ""


def regras_img(perf):
    return perf.get("regras_imagem") or {}


def mostrar_inteiro(perf, cena=None):
    r = regras_img(perf)
    if cena is not None:
        if cena.get("fit") == "contain" or cena.get("zoom") == 0 or cena.get("z") in ("none", "0"):
            return True
        if cena.get("fit") == "crop":
            return False
    return bool(r.get("mostrar_inteiro") or r.get("sem_recorte") or r.get("sem_zoom"))


def usa_audio_original(perf, cenas):
    r = regras_img(perf)
    if r.get("sem_audio_original", True) and not r.get("audio_original_duck"):
        # still honor an explicit per-scene flag
        return any(c.get("audio_original") for c in cenas)
    return any(c.get("kind") == "tr" and c.get("audio_original", not r.get("sem_audio_original", True)) for c in cenas)


def vf_contain_blur(extra_in="", extra_out=""):
    """Quadro oficial inteiro (sem recorte/zoom) no maior tamanho que cabe em 1080x1920,
    sobre fundo desfocado do mesmo quadro (evita barra preta e não corta a imagem)."""
    return (
        f"{extra_in}setsar=1,fps={FPS},split=2[bg][fg];"
        "[bg]scale=1080:1920:force_original_aspect_ratio=increase:flags=fast_bilinear,"
        "crop=1080:1920,scale=180:320,gblur=sigma=8,scale=1080:1920:flags=bilinear,eq=brightness=-0.05[b];"
        "[fg]scale=1080:1920:force_original_aspect_ratio=decrease:flags=lanczos[f];"
        f"[b][f]overlay=(W-w)/2:(H-h)/2{extra_out},format=yuv420p[v]"
    )


def lufs(path):
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr or "")
    return float(m[-1]) if m else None

def taxa_video_k(total, alvo_mb, audio_k=160, teto_k=3400, piso_k=900):
    """bitrate de vídeo (kbit/s) para caber em alvo_mb com folga de 4% para o contêiner."""
    k = (alvo_mb * 8 * 1024 * 1024 * 0.96 / max(1.0, total)) / 1000 - audio_k
    return int(max(piso_k, min(teto_k, k)))


def encolher(src, total, alvo_mb):
    """2 passadas no bitrate exato (só vídeo), áudio copiado. Usado só se passar do máximo."""
    vk = taxa_video_k(total, alvo_mb * 0.95, teto_k=100000, piso_k=300)
    log = "short_pt-BR.2pass"
    enc = ["-c:v", "libx264", "-preset", "medium", "-b:v", f"{vk}k", "-maxrate", f"{int(vk * 1.5)}k",
           "-bufsize", f"{vk * 2}k", "-profile:v", "high", "-pix_fmt", "yuv420p", "-passlogfile", log]
    run([FFMPEG, "-v", "error", "-y", "-i", src, "-map", "0:v"] + enc + ["-pass", "1", "-an", "-f", "null", "/dev/null"])
    run([FFMPEG, "-v", "error", "-y", "-i", src, "-map", "0:v", "-map", "0:a?"] + enc
        + ["-pass", "2", "-c:a", "copy", "-movflags", "+faststart", "short_pt-BR.small.mp4"])
    for f in Path(".").glob(log + "*"):
        f.unlink(missing_ok=True)
    if Path("short_pt-BR.small.mp4").stat().st_size < Path(src).stat().st_size:
        os.replace("short_pt-BR.small.mp4", src)
    else:
        Path("short_pt-BR.small.mp4").unlink()
    return vk


def main():
    os.chdir(WORKDIR)
    perf = _perfil()
    alvo_mb, max_mb = float(perf["tamanho_mb_alvo"]), float(perf["tamanho_mb_max"])
    roteiro = json.loads(Path("roteiro.json").read_text(encoding="utf-8"))
    cenas = roteiro["cenas"]
    subs = roteiro.get("subs") or []
    total = float(roteiro.get("total_s") or cenas[-1]["b"])
    tr = next((p for p in TR_CANDIDATES if Path(p).is_file()), None)
    Path("seg").mkdir(exist_ok=True)
    inteiro = mostrar_inteiro(perf)
    com_audio_tr = usa_audio_original(perf, cenas)
    for i, c in enumerate(cenas):
        out = f"seg/{i:02d}.mp4"
        if Path(out).exists() and os.environ.get("REUSE"):
            continue
        dur = c["b"] - c["a"]
        nfr = max(1, round(c["b"] * FPS) - round(c["a"] * FPS))
        cena_inteira = mostrar_inteiro(perf, c)
        if c.get("kind") == "tr":
            if not tr:
                raise SystemExit("cena de trailer sem arquivo em trailer/trailer.mp4")
            play = float(c.get("play", dur if cena_inteira else min(1.8, dur)))
            play = max(0.05, min(play, dur if dur > 0 else play))
            frz = max(0, dur - play)
            keep_a = com_audio_tr and c.get("audio_original", True)
            if cena_inteira:
                fc = (
                    f"[0:v]trim=start={c.get('src', 0)}:duration={play},setpts=PTS-STARTPTS,"
                    + vf_contain_blur(extra_out=f",tpad=stop_mode=clone:stop_duration={frz+0.2}")
                )
                if keep_a:
                    fc += (
                        f";[0:a]atrim=start={c.get('src', 0)}:duration={play},asetpts=PTS-STARTPTS,"
                        "apad,aformat=channel_layouts=stereo,aresample=44100[a]"
                    )
                    cmd = [FFMPEG, "-v", "error", "-y", "-i", tr, "-filter_complex", fc,
                           "-map", "[v]", "-map", "[a]", "-frames:v", str(nfr),
                           "-c:v", "libx264", "-preset", "fast", "-crf", "16",
                           "-c:a", "aac", "-ac", "2", "-ar", "44100", "-shortest", out]
                else:
                    cmd = [FFMPEG, "-v", "error", "-y", "-i", tr, "-filter_complex", fc,
                           "-map", "[v]", "-frames:v", str(nfr),
                           "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "16", out]
                run(cmd)
            else:
                w = 608
                x = int(float(c.get("cx", 0.5)) * 1920 - w / 2)
                x = max(0, min(1920 - w, x))
                vf = (
                    f"trim=start={c['src']}:duration={play},setpts=PTS-STARTPTS,fps={FPS},"
                    f"crop={w}:1080:{x}:0,scale=1080:1920:flags=lanczos,eq=saturation=1.15:contrast=1.06,"
                    f"tpad=stop_mode=clone:stop_duration={frz+0.2},"
                    f"zoompan=z='min(1+0.0022*on,1.25){punch(i)}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps={FPS},"
                    f"vignette=PI/5{flash(i)},format=yuv420p"
                )
                run([FFMPEG, "-v", "error", "-y", "-i", tr, "-vf", vf, "-frames:v", str(nfr), "-an",
                     "-c:v", "libx264", "-preset", "fast", "-crf", "16", out])
        else:
            png = c.get("png") or f"oficial/f_{i:02d}.png"
            # 21/11/2026: SÓ imagem oficial/real. Nunca monta arte gerada por IA (ia/g_*.png).
            # Exceção: cartão próprio (grafico/), que não é arte de IA.
            proprio = png.startswith("grafico/") or c.get("fonte") == "grafico_proprio"
            if not proprio and (png.startswith("ia/") or "/ia/" in png or not Path(png).is_file()):
                raise SystemExit(f"FALHA: cena {i} sem imagem oficial ({png}) — recuso usar arte de IA; rode a etapa arte")
            if not Path(png).is_file():
                raise SystemExit(f"FALHA: cena {i} sem arquivo de imagem ({png})")
            if cena_inteira or (inteiro and not proprio):
                fc = vf_contain_blur(extra_in="[0:v]", extra_out="")
                run([FFMPEG, "-v", "error", "-y", "-loop", "1", "-i", png, "-filter_complex", fc,
                     "-map", "[v]", "-frames:v", str(nfr), "-an", "-c:v", "libx264", "-preset", "fast",
                     "-crf", "16", out])
            else:
                z = ("1.0+0.0016*on" if c.get("z") == "in" else "1.18-0.0016*on") + punch(i)
                vf = (f"scale=2160:3840:flags=lanczos,zoompan=z='{z}':d={nfr}:"
                      f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps={FPS}{flash(i)},format=yuv420p")
                run([FFMPEG, "-v", "error", "-y", "-loop", "1", "-i", png, "-vf", vf, "-frames:v", str(nfr),
                     "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "16", out])
        print("seg", i, nfr, "contain" if cena_inteira else "crop/zoom", flush=True)
    Path("seg/lista.txt").write_text("".join(f"file '{i:02d}.mp4'\n" for i in range(len(cenas))))
    run([FFMPEG, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "seg/lista.txt", "-c", "copy", "seg/base.mp4"])

    els = []
    for i, c in enumerate(cenas):
        els.append((c["a"], c["b"], f"caps/h{i:02d}.png"))
        if c.get("circ"):
            els.append((c["a"] + float(c.get("play", 0)), c["b"], f"caps/o{i:02d}.png"))
    plano = {}
    try:
        plano = json.loads(Path("caps/palavras_plano.json").read_text(encoding="utf-8"))
    except Exception:
        pass
    if plano.get("palavras"):
        for a, b, p in plano["palavras"]:
            els.append((a, b, p))
        print("legenda palavra a palavra:", len(plano["palavras"]))
    else:
        for j, item in enumerate(subs):
            a, b = (item[0], item[1]) if len(item) >= 2 else (0, total)
            els.append((a, b, f"caps/s{j:02d}.png"))
    for k in ("honesta", "fim"):
        if plano.get(k):
            els.append(tuple(plano[k]))
    bp = sorted(set([0.0, total] + [round(e[0], 3) for e in els] + [round(min(e[1], total), 3) for e in els]))
    Path("ovl").mkdir(exist_ok=True)
    lst = []
    for k in range(len(bp) - 1):
        t0, t1 = bp[k], bp[k + 1]
        m = (t0 + t1) / 2
        im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
        for (a, b, p) in els:
            if a <= m < b and Path(p).is_file():
                im.alpha_composite(Image.open(p).convert("RGBA"))
        fn = f"ovl/{k:03d}.png"
        im.save(fn)
        lst.append((fn, t1 - t0))
    with open("ovl/lista.txt", "w") as f:
        for fn, d in lst:
            f.write(f"file '{os.path.basename(fn)}'\nduration {d:.4f}\n")
        if lst:
            f.write(f"file '{os.path.basename(lst[-1][0])}'\n")

    inp = ["-i", "seg/base.mp4", "-f", "concat", "-safe", "0", "-i", "ovl/lista.txt"]
    n = 2
    fc = ["[1:v]fps=%d,format=rgba[ov]" % FPS,
          "[0:v][ov]overlay=0:0:eof_action=repeat:shortest=0,format=yuv420p[vout]"]
    inp += ["-i", "voz.mp3"]; vi = n; n += 1
    inp += ["-i", "musica.wav"]; mi = n; n += 1
    sf = []
    if not (inteiro and len(cenas) == 1):
        for c in cenas[1:]:
            sf.append(("whoosh.wav", max(0, c["a"] - 0.18), -16))
    for c in cenas:
        if c.get("circ"):
            sf.append(("ding.wav", c["a"] + float(c.get("play", 0)), -18))
    # 28/11: anime (audio_original) — áudio do trailer/PV entra e é duckado sob a voz;
    # nos intervalos da narração ele sobe (o trecho oficial toca mais "cheio"). Sem trilha por cima.
    # O áudio vem do arquivo oficial (não do concat dos segmentos), para não depender do mapeamento do clipe.
    if com_audio_tr and tr:
        c0 = next((c for c in cenas if c.get("kind") == "tr" and c.get("audio_original", True)), cenas[0])
        inp += ["-i", tr]
        tri = n
        n += 1
        delay = max(0, int(float(c0.get("a") or 0) * 1000))
        src = float(c0.get("src") or 0)
        play = float(c0.get("play") or total)
        afc = [
            f"[{vi}:a]aresample=44100,aformat=channel_layouts=stereo,apad,atrim=0:{total},volume=1.0,asplit=2[voz][sc]",
            f"[{tri}:a]atrim=start={src}:duration={play},asetpts=PTS-STARTPTS,adelay={delay}|{delay},"
            f"apad,aformat=channel_layouts=stereo,aresample=44100,atrim=0:{total},volume=0.85[tr0]",
            "[tr0][sc]sidechaincompress=threshold=0.025:ratio=10:attack=8:release=280:makeup=1.15[trd]",
        ]
        labs = ["[voz]", "[trd]"]
    else:
        afc = [
            f"[{vi}:a]aresample=44100,aformat=channel_layouts=stereo,apad,atrim=0:{total},volume=1.0,asplit=2[voz][sc]",
            f"[{mi}:a]atrim=0:{total},volume=0.30[mus0]",
            "[mus0][sc]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=300:makeup=1[mus]",
        ]
        labs = ["[voz]", "[mus]"]
    if plano.get("fim"):
        sf.append(("ding.wav", float(plano["fim"][0]) + 0.1, -20))
    for k, (fn, t, db) in enumerate(sf):
        inp += ["-i", fn]
        afc.append(f"[{n}:a]volume={db}dB,adelay={int(t*1000)}|{int(t*1000)}[x{k}]")
        labs.append(f"[x{k}]")
        n += 1
    afc.append("".join(labs) + f"amix=inputs={len(labs)}:normalize=0:duration=first,atrim=0:{total},afade=t=out:st={max(0,total-0.8)}:d=0.8,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[aout]")
    fc += afc
    vk = taxa_video_k(total, alvo_mb)
    print(f"tamanho: alvo {alvo_mb:.0f} MB / máx {max_mb:.0f} MB -> maxrate {vk}k para {total:.1f}s", flush=True)
    cmd = [FFMPEG, "-v", "error", "-y"] + inp + [
        "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-profile:v", "high",
        "-pix_fmt", "yuv420p", "-r", str(FPS), "-maxrate", f"{vk}k", "-bufsize", f"{vk*2}k",
        "-c:a", "aac", "-b:a", "160k", "-t", str(total), "-movflags", "+faststart",
        "short_pt-BR.tmp.mp4",
    ]
    run(cmd)
    # loudness: alvo -14 LUFS (YouTube). Se fugir mais de 1 LU, corrige com ganho (vídeo copiado).
    I = lufs("short_pt-BR.tmp.mp4")
    print("loudness integrado:", I, "LUFS")
    if I is not None and abs(I + 14) > 1.0:
        g = max(-8.0, min(8.0, -14 - I))
        run([FFMPEG, "-v", "error", "-y", "-i", "short_pt-BR.tmp.mp4", "-map", "0", "-c:v", "copy",
             "-af", f"volume={g:.2f}dB,alimiter=limit=0.84:level=false", "-c:a", "aac", "-b:a", "160k",
             "-movflags", "+faststart", "short_pt-BR.fix.mp4"])
        os.replace("short_pt-BR.fix.mp4", "short_pt-BR.tmp.mp4")
        print("ganho de loudness aplicado:", round(g, 2), "dB ->", lufs("short_pt-BR.tmp.mp4"))
    mb = Path("short_pt-BR.tmp.mp4").stat().st_size / 1048576
    if mb > max_mb:
        print(f"tamanho {mb:.1f} MB > máx {max_mb:.0f} MB — refazendo o vídeo em 2 passadas", flush=True)
        k2 = encolher("short_pt-BR.tmp.mp4", total, alvo_mb)
        mb = Path("short_pt-BR.tmp.mp4").stat().st_size / 1048576
        print(f"2 passadas a {k2}k -> {mb:.1f} MB", flush=True)
    os.replace("short_pt-BR.tmp.mp4", "short_pt-BR.mp4")
    print(f"montar ok short_pt-BR.mp4 ({mb:.1f} MB)")

if __name__ == "__main__":
    main()
