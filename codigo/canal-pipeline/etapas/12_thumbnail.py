#!/home/box/canalenv/bin/python3
"""THUMBNAIL: thumb 1280x720 + capa vertical 1080x1920 em <run>/thumb/.
SEM_ARTE_IA: só frame oficial do trailer ou do próprio Short + texto. Sem gerar-imagem.
"""
from __future__ import annotations
import json, os, re, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont, ImageOps

WORKDIR = Path(os.environ.get("WORKDIR", ".")).resolve()
RUN = WORKDIR.parent if WORKDIR.name == "_trabalho" else WORKDIR
OUT = RUN / "thumb"
FONTS = Path(os.environ.get("CANAL_FONTS", "/home/box/tools/fonts"))
FFMPEG = os.environ.get("FFMPEG", "/home/box/tools/bin/ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "/home/box/tools/bin/ffprobe")
GERAR = "/home/box/tools/canal-pipeline/bin/gerar-imagem"
AMARELO, BRANCO, PRETO = (255, 214, 10), (255, 255, 255), (8, 8, 14)

def jload(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return {}

rot = jload(WORKDIR / "roteiro.json")
pub = jload(RUN / "publicar.json")
titulo = rot.get("titulo") or pub.get("titulo_ptBR") or "Teoria gamer"
jogo = (pub.get("trailer") or {}).get("jogo") or rot.get("jogo") or ""

def limpa(t):
    t = re.sub(r"#\w+", "", t)
    t = re.sub(r"\(.*?\)", "", t)
    t = "".join(ch for ch in t if ch.isalnum() or ch in " !?.,'-:" or ch.isspace())
    return re.sub(r"\s+", " ", t).strip()

texto = rot.get("thumb_texto") or limpa(titulo)
destaque = {w for w in re.findall(r"\w+", limpa(titulo)) if len(w) > 2 and w.isupper()}
texto = texto.upper()

def prompt_ia():
    if rot.get("thumb_prompt"):
        return rot["thumb_prompt"]
    for c in rot.get("cenas") or []:
        if c.get("kind") == "img" and c.get("prompt"):
            return c["prompt"]
    base = f"{jogo} " if jogo else ""
    return f"dramatic {base}video game scene, mysterious glowing light, epic cinematic, vivid colors, no text, no logo"

def video():
    for p in (WORKDIR / "short_pt-BR.mp4", RUN / "short.mp4", WORKDIR / "short.mp4"):
        if p.is_file():
            return p
    return None

def frames(v: Path, tmp: Path):
    """extrai alguns frames e devolve o mais nítido/colorido."""
    try:
        dur = float(subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(v)],
                                   capture_output=True, text=True, timeout=30).stdout.strip() or 0)
    except Exception:
        dur = 0
    best, best_s = None, -1
    for k, frac in enumerate((0.12, 0.3, 0.45, 0.62, 0.8)):
        f = tmp / f"f{k}.png"
        subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", f"{dur*frac:.2f}", "-i", str(v), "-frames:v", "1", str(f)],
                       capture_output=True, timeout=60)
        if not f.is_file():
            continue
        im = Image.open(f).convert("RGB")
        small = im.resize((108, 192))
        hsv = small.convert("HSV")
        sat = sum(p[1] for p in hsv.getdata()) / (108 * 192)
        edges = small.convert("L").filter(ImageFilter.FIND_EDGES)
        sharp = sum(edges.getdata()) / (108 * 192)
        score = sat + 2 * sharp
        if score > best_s:
            best, best_s = im, score
    return best

def ia(prompt, dest: Path, w, h, gw, gh, seed):
    try:
        r = subprocess.run([GERAR, prompt, str(dest), "--largura", str(w), "--altura", str(h),
                            "--gen-largura", str(gw), "--gen-altura", str(gh), "--seed", str(seed)],
                           timeout=240, capture_output=True, text=True)
        print(r.stdout[-400:], flush=True)
        if r.returncode == 0 and dest.is_file():
            return Image.open(dest).convert("RGB")
        print("gerar-imagem falhou:", r.stderr[-500:], file=sys.stderr)
    except Exception as e:
        print("gerar-imagem erro:", e, file=sys.stderr)
    return None

def fonte(nome, tam):
    return ImageFont.truetype(str(FONTS / nome), tam)

def quebra(texto, fnt_nome, larg_max, linhas_max, tam_max, tam_min, draw, alt_max=10**6):
    palavras = texto.split()
    for tam in range(tam_max, tam_min - 1, -4):
        f = fonte(fnt_nome, tam)
        linhas, atual = [], ""
        for w in palavras:
            t = (atual + " " + w).strip()
            if draw.textlength(t, font=f) <= larg_max:
                atual = t
            else:
                if atual:
                    linhas.append(atual)
                atual = w
        if atual:
            linhas.append(atual)
        asc, desc = f.getmetrics()
        if len(linhas) <= linhas_max and len(linhas) * (asc + desc) * 1.02 <= alt_max and all(draw.textlength(l, font=f) <= larg_max for l in linhas):
            return f, linhas
    return fonte(fnt_nome, tam_min), linhas[:linhas_max]

def texto_grande(img, texto, caixa, linhas_max, tam_max, tam_min, centro=False):
    x0, y0, x1, y1 = caixa
    d = ImageDraw.Draw(img)
    f, linhas = quebra(texto, "LuckiestGuy-Regular.ttf", x1 - x0, linhas_max, tam_max, tam_min, d, y1 - y0)
    asc, desc = f.getmetrics()
    lh = int((asc + desc) * 1.02)
    total = lh * len(linhas)
    y = y0 + max(0, ((y1 - y0) - total) // 2)
    sw = max(4, f.size // 11)
    for li in linhas:
        lw = d.textlength(li, font=f)
        x = x0 + ((x1 - x0) - lw) / 2 if centro else x0
        for w in li.split(" "):
            cor = AMARELO if any(w.strip("!?.,:").startswith(h) for h in destaque) else BRANCO
            # sombra
            d.text((x + sw, y + sw), w, font=f, fill=(0, 0, 0), stroke_width=sw, stroke_fill=(0, 0, 0))
            d.text((x, y), w, font=f, fill=cor, stroke_width=sw, stroke_fill=PRETO)
            x += d.textlength(w + " ", font=f)
        y += lh
    return img

def cartao(frame, w, h, borda=10, ang=0):
    fr = ImageOps.fit(frame, (w, h), Image.LANCZOS)
    fr = ImageEnhance.Contrast(ImageEnhance.Color(fr).enhance(1.25)).enhance(1.1)
    c = Image.new("RGBA", (w + 2 * borda, h + 2 * borda), (*AMARELO, 255))
    c.paste(fr, (borda, borda))
    if ang:
        c = c.rotate(ang, expand=True, resample=Image.BICUBIC)
    return c

def selo(img, xy, tam):
    d = ImageDraw.Draw(img)
    f = fonte("BebasNeue-Regular.ttf", tam)
    t = os.environ.get("CANAL_CTA_NOME") or "PIXEL PROSA"  # 15/11: nome do canal pelo perfil
    tw = d.textlength(t, font=f)
    x, y = xy
    d.rectangle((x - 12, y - 6, x + tw + 12, y + tam + 4), fill=(20, 20, 30))
    d.rectangle((x - 12, y - 6, x - 4, y + tam + 4), fill=AMARELO)
    d.text((x + 2, y), t, font=f, fill=BRANCO)

def escurece(img, lado="esq"):
    w, h = img.size
    g = Image.new("L", (w, 1))
    for x in range(w):
        t = x / w
        a = int(210 * (1 - t) ** 1.3) if lado == "esq" else 0
        g.putpixel((x, 0), a)
    g = g.resize((w, h))
    preto = Image.new("RGB", (w, h), (0, 0, 0))
    return Image.composite(preto, img, g)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="thumb.", dir="/tmp"))
    v = video()
    frame = frames(v, tmp) if v else None
    print("vídeo:", v, "| frame:", bool(frame), "| texto:", texto, flush=True)
    prompt = ""  # SEM_ARTE_IA: nunca gera imagem
    print("thumbnail só com frame oficial/short (sem IA)", flush=True)
    # prefere frame do trailer oficial (sem legendas queimadas)
    tr = None
    cands = []
    if (WORKDIR / "trailer").is_dir():
        t1 = WORKDIR / "trailer" / "trailer.mp4"
        if t1.is_file():
            cands.append(t1)
        cands.extend(sorted((WORKDIR / "trailer").glob("*.mp4")))
    for cand in cands:
        if cand.is_file():
            tr = cand
            break
    if tr is not None:
        oficial = frames(tr, tmp)
        if oficial is not None:
            frame = oficial

    # --- 1280x720
    bg = None
    if bg is None:
        bg = (frame or Image.new("RGB", (1080, 1920), (20, 30, 60)))
        bg = ImageOps.fit(bg, (1280, 720)).filter(ImageFilter.GaussianBlur(14))
    bg = ImageEnhance.Color(bg).enhance(1.3)
    th = escurece(bg.convert("RGB"))
    if frame is not None:
        c = cartao(frame, 330, 586, 10, -4)
        th.paste(c, (1280 - c.width - 36, (720 - c.height) // 2), c)
        larg_txt = (40, 60, 1280 - c.width - 60, 650)
    else:
        larg_txt = (40, 60, 1240, 650)
    texto_grande(th, texto, larg_txt, 4, 132, 56)
    selo(th, (52, 22), 34)
    th.save(OUT / "thumb_1280x720.png")
    th.convert("RGB").save(OUT / "thumb_1280x720.jpg", quality=90)

    # --- 1080x1920 (capa do Short)
    bgv = None
    if bgv is None:
        bgv = ImageOps.fit(bg, (1080, 1920)).filter(ImageFilter.GaussianBlur(10))
    cv = ImageEnhance.Brightness(ImageEnhance.Color(bgv.convert("RGB")).enhance(1.3)).enhance(0.62)
    if frame is not None:
        c = cartao(frame.crop((0, frame.height // 6, frame.width, frame.height * 5 // 6)), 760, 900, 14, 3)
        cv.paste(c, ((1080 - c.width) // 2, 900), c)
    texto_grande(cv, texto, (60, 170, 1020, 800), 5, 160, 70, centro=True)
    selo(cv, (430, 90), 48)
    cv.save(OUT / "capa_1080x1920.png")
    cv.convert("RGB").save(OUT / "capa_1080x1920.jpg", quality=90)

    info = {"texto": texto, "prompt_ia": "", "fonte": "oficial", "sem_arte_ia": True, "video": str(v) if v else None,
            "arquivos": sorted(str(p) for p in OUT.glob("*_1*x*.jpg"))}
    (OUT / "thumb.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    for p in OUT.glob("ia_*.png"):  # intermediários (disco apertado)
        p.unlink()
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()
    print("thumbnail ok", OUT)

if __name__ == "__main__":
    main()
