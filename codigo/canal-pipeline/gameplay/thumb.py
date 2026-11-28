#!/home/box/canalenv/bin/python3
"""Thumb 1280x720 (+ capa 1080x1920) do gameplay: frame REAL do vídeo + texto. Sem arte de IA.
Uso: thumb.py RUN   (lê RUN/longo.mp4 ou RUN/short.mp4 e RUN/work/analise.json; grava RUN/thumb/)"""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FF = "/home/box/tools/bin/ffmpeg"
LG = "/home/box/tools/fonts/LuckiestGuy-Regular.ttf"
run = Path(sys.argv[1]).resolve()
an = json.loads((run / "work/analise.json").read_text(encoding="utf-8"))
best = an.get("best") or {}
src = run / "longo.mp4" if (run / "longo.mp4").is_file() else run / "short.mp4"
t0b, t1b = float(best.get("t0") or 0), float(best.get("t1") or 20)
total = float(an.get("total") or t1b)
t = max(1.0, min(t0b + 0.7 * (t1b - t0b), total - 20.0))  # meio quente da melhor corrida, longe do cartão final
out = run / "thumb"; out.mkdir(exist_ok=True)
fr = out / "frame.png"
subprocess.run([FF, "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(src), "-frames:v", "1", str(fr)], check=True)
nome = sys.argv[2] if len(sys.argv) > 2 else "o dinossauro"
high = an.get("high") or 0


def texto(img, linhas, tam, y0):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(LG, tam)
    y = y0
    for ln, cor in linhas:
        w = d.textlength(ln, font=f)
        x = (img.width - w) / 2
        d.text((x, y), ln, font=f, fill=cor, stroke_width=max(4, tam // 10), stroke_fill="black")
        y += int(tam * 1.1)


im = Image.open(fr).convert("RGB")
th = im.resize((1280, 720))
texto(th, [("IA JOGA", "#FFFFFF"), (f"RECORDE {high}", "#FFD60A")], 110, 420)
th.save(out / "thumb_1280x720.jpg", quality=92)
cap = im.resize((3413, 1920)).crop((1166, 0, 2246, 1920)) if im.width >= im.height else im.resize((1080, 1920))
bg = im.resize((1080, 1920)).filter(ImageFilter.GaussianBlur(30))
fg = im.resize((1080, int(1080 * im.height / im.width)))
bg.paste(fg, (0, (1920 - fg.height) // 2))
texto(bg, [("IA JOGA", "#FFFFFF"), (f"RECORDE {high}", "#FFD60A")], 120, 1280)
bg.save(out / "capa_1080x1920.jpg", quality=92)
fr.rename(out / "frame_fonte.png")
print("thumb ok", out)
