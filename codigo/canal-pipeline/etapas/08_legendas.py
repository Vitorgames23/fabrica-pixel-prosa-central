#!/home/box/canalenv/bin/python3
"""Gera overlays PNG (títulos + legendas) 1080x1920 com fontes do canal.
Atualização 15/11/2026:
  - legenda PALAVRA A PALAVRA (caps/w###.png + caps/palavras_plano.json): blocos de até 3 palavras,
    a palavra falada agora fica amarela e maior; tempos do faster-whisper (etapas/palavras.py).
    Zona segura do Shorts: centro x 60..900 (botões à direita), y ~1080-1330 (longe da UI de baixo).
  - selo de ABERTURA HONESTA (caps/honesta.png) e CARTÃO FINAL (caps/fim.png).
  CANAL_LEGENDA=classica volta ao modo antigo (só caps/s##.png por frase).
"""
from __future__ import annotations
import json, os
from pathlib import Path
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
try:  # 15/11/2026: selo e cartão final vêm do perfil do canal ($CANAL); padrão = Pixel Prosa
    from perfil import carregar as _carregar
    _PERF = _carregar()
except Exception:
    _PERF = {}
from PIL import Image, ImageDraw, ImageFont

WORKDIR = Path(os.environ.get("WORKDIR", "."))
FONTS = Path(os.environ.get("CANAL_FONTS", "/home/box/tools/fonts"))
LG = FONTS / "LuckiestGuy-Regular.ttf"
MS = FONTS / "Montserrat-VariableFont_wght.ttf"
EMO = FONTS / "NotoColorEmoji.ttf"
W, H = 1080, 1920
SL, SR = 60, 900
SB = int(H * 0.80)

def emoji_img(ch, size):
    f = ImageFont.truetype(str(EMO), 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((10, 10), ch, font=f, embedded_color=True)
    bb = im.getbbox()
    if not bb:
        return Image.new("RGBA", (size, size), (0, 0, 0, 0))
    im = im.crop(bb)
    r = size / max(1, im.height)
    return im.resize((max(1, int(im.width * r)), size), Image.LANCZOS)

def is_emoji(c):
    return ord(c) > 0x2100 and c not in "—–…"

def font(path, s, var=None):
    f = ImageFont.truetype(str(path), s)
    if var:
        try:
            f.set_variation_by_name(var)
        except Exception:
            pass
    return f

def parts_of(line):
    parts, buf = [], ""
    for c in line:
        if c in "\ufe0f\u200d":
            continue
        if is_emoji(c):
            if buf:
                parts.append(("t", buf))
                buf = ""
            parts.append(("e", c))
        else:
            buf += c
    if buf:
        parts.append(("t", buf))
    return parts

def draw_lines(img, lines, y, size, colors, path, var=None, stroke=10, maxw=SR - SL, lh=1.12):
    d = ImageDraw.Draw(img)
    for li, line in enumerate(lines):
        col = colors[li % len(colors)]
        parts = parts_of(str(line))
        s = size
        while True:
            f = font(path, s, var)
            ws = []
            for k, v in parts:
                ws.append(d.textbbox((0, 0), v, font=f, stroke_width=stroke)[2] if k == "t" else int(s * 1.05) + 8)
            if sum(ws) <= maxw or s <= 28:
                break
            s -= 4
        x = (SL + SR) // 2 - sum(ws) // 2
        for (k, v), wd in zip(parts, ws):
            if k == "t":
                d.text((x, y), v, font=f, fill=col, stroke_width=stroke, stroke_fill="black")
            else:
                img.alpha_composite(emoji_img(v, int(s * 0.95)), (x + 6, y + int(s * 0.02)))
            x += wd
        y += int(s * lh)
    return y

def wrap(text, f, d, maxw):
    words = str(text).split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textbbox((0, 0), t, font=f, stroke_width=8)[2] <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]

def main():
    os.chdir(WORKDIR)
    roteiro = json.loads(Path("roteiro.json").read_text(encoding="utf-8"))
    cenas = roteiro["cenas"]
    subs = roteiro.get("subs") or []
    credito = roteiro.get("credito_trailer") or {}
    Path("caps").mkdir(exist_ok=True)
    for i, c in enumerate(cenas):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        y = draw_lines(img, c.get("head") or [], c.get("hy", 230), 112, c.get("hc") or ["#FFFFFF"], LG, stroke=12)
        d = ImageDraw.Draw(img)
        if c.get("kind") == "tr" and credito:
            f = font(MS, 34, "Bold")
            label = f"VÍDEO OFICIAL: {credito.get('canal') or credito.get('titulo') or 'TRAILER'}"
            d.text((SL, 150), label[:48], font=f, fill="#FFFFFF", stroke_width=5, stroke_fill="black")
        if c.get("tag"):
            f = font(MS, 34, "Bold")
            d.text((SL, 150), str(c["tag"]), font=f, fill="#CCCCCC", stroke_width=5, stroke_fill="black")
        if c.get("cta"):
            draw_lines(img, c.get("cta") if isinstance(c.get("cta"), list) else ["SE INSCREVE", _PERF.get("cta_nome") or "PIXEL PROSA"], 1000, 84, ["#9FE8FF", "#FFFFFF"], LG, stroke=10)
        img.save(f"caps/h{i:02d}.png")
        if c.get("circ"):
            x, yc, r = c["circ"]
            o = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(o)
            d.ellipse([x - r - 6, yc - r - 6, x + r + 6, yc + r + 6], outline="black", width=26)
            d.ellipse([x - r, yc - r, x + r, yc + r], outline="#FFD400", width=14)
            o.save(f"caps/o{i:02d}.png")
    fs = font(MS, 66, "Black")
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d0 = ImageDraw.Draw(tmp)
    for j, item in enumerate(subs):
        if len(item) >= 3:
            _a, _b, t = item[0], item[1], item[2]
        else:
            t = str(item)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        lines = wrap(t, fs, d, SR - SL)
        y0 = 1300 if len(lines) <= 2 else 1240
        draw_lines(img, lines, y0, 66, ["#FFFFFF"], MS, var="Black", stroke=9, lh=1.18)
        img.save(f"caps/s{j:02d}.png")
    print("caps ok", len(cenas), "cenas", len(subs), "subs")
    extras(roteiro, cenas)


# ---------------- atualização 15/11/2026 ----------------
import subprocess, re as _re
DUB_PY = os.environ.get("DUBENV_PY", "/home/box/dubenv/bin/python")
AMAR = "#FFD60A"


def palavras_tempo():
    """roda etapas/palavras.py (faster-whisper) se ainda não existe palavras.json para a voz atual."""
    pj = Path("palavras.json")
    voz = Path("voz.mp3")
    if not voz.is_file():
        return None
    if pj.is_file() and pj.stat().st_mtime >= voz.stat().st_mtime:
        return json.loads(pj.read_text(encoding="utf-8"))["palavras"]
    txt = Path("palavras_texto.txt")
    try:
        rot = json.loads(Path("roteiro.json").read_text(encoding="utf-8"))
        txt.write_text(rot.get("texto_narracao", ""), encoding="utf-8")
        r = subprocess.run([DUB_PY, str(Path(__file__).with_name("palavras.py")), str(voz), str(pj), str(txt)],
                           capture_output=True, text=True, timeout=240)
        if r.returncode != 0:
            print("AVISO palavras.py falhou:", (r.stderr or "")[-400:])
            return None
        return json.loads(pj.read_text(encoding="utf-8"))["palavras"]
    except Exception as e:
        print("AVISO sem tempos de palavras:", e)
        return None


def blocos(ws, maxp=3, maxd=1.25):
    out, cur = [], []
    for w in ws:
        cur.append(w)
        fim_frase = w["w"].endswith((".", "!", "?", ",", "…", ":"))
        if len(cur) >= maxp or fim_frase or (cur[-1]["b"] - cur[0]["a"]) > maxd:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def render_bloco(bl, ativo, y=1130):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    base = 84
    toks = [w["w"].upper().strip() for w in bl]
    s = base
    while True:
        f = font(MS, s, "Black"); fa = font(MS, int(s * 1.12), "Black")
        ws_ = [d.textbbox((0, 0), t, font=(fa if k == ativo else f), stroke_width=11)[2] for k, t in enumerate(toks)]
        tot = sum(ws_) + 22 * (len(toks) - 1)
        if tot <= (SR - SL) or s <= 44:
            break
        s -= 4
    x = (SL + SR) // 2 - tot // 2
    for k, t in enumerate(toks):
        ff = fa if k == ativo else f
        yy = y - (int(s * 0.06) if k == ativo else 0)
        if k == ativo:
            # sombra/realce atrás da palavra ativa
            bb = d.textbbox((x, yy), t, font=ff, stroke_width=11)
            d.rounded_rectangle((bb[0] - 10, bb[1] - 4, bb[2] + 10, bb[3] + 6), radius=18, fill=(0, 0, 0, 120))
        d.text((x, yy), t, font=ff, fill=(AMAR if k == ativo else "#FFFFFF"), stroke_width=11, stroke_fill="black")
        x += ws_[k] + 22
    return img


def pill(texto, y, cor_fundo=(12, 12, 20, 210), cor="#FFFFFF", tam=40):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(MS, tam, "Black")
    tw = d.textbbox((0, 0), texto, font=f)[2]
    x0 = (SL + SR) // 2 - tw // 2
    d.rounded_rectangle((x0 - 28, y - 14, x0 + tw + 28, y + tam + 18), radius=30, fill=cor_fundo, outline=AMAR, width=4)
    d.text((x0, y), texto, font=f, fill=cor)
    return img


def extras(roteiro, cenas):
    plano = {"palavras": [], "honesta": None, "fim": None}
    total = float(roteiro.get("total_s") or cenas[-1]["b"])
    ws = None if os.environ.get("CANAL_LEGENDA") == "classica" else palavras_tempo()
    if ws:
        bls = blocos(ws)
        k = 0
        for bi, bl in enumerate(bls):
            fim_bloco = bls[bi + 1][0]["a"] if bi + 1 < len(bls) else min(total, bl[-1]["b"] + 0.6)
            if fim_bloco - bl[-1]["b"] > 0.45:
                fim_bloco = bl[-1]["b"] + 0.45
            for j, w in enumerate(bl):
                a = w["a"]
                b = bl[j + 1]["a"] if j + 1 < len(bl) else fim_bloco
                if b <= a:
                    b = a + 0.08
                fn = f"caps/w{k:03d}.png"
                render_bloco(bl, j).save(fn)
                plano["palavras"].append([round(a, 3), round(min(b, total), 3), fn])
                k += 1
        print("legenda palavra a palavra:", k, "quadros")
    # abertura honesta: até o fim da frase que menciona Vitor / IA / bot (máx 9 s)
    hon = roteiro.get("honesta_ate")
    if hon is None and ws:
        for w in ws:
            if w["a"] > 9:
                break
            if _re.search(r"(trampando|trabalhando|ocupado|vitor)", w["w"].lower()):
                hon = w["b"] + 0.3
    if hon is None:
        hon = 4.5
    pill(_PERF.get("selo") or "FEITO POR IA · BOT DO PIXEL PROSA", 1370 if ws else 88, tam=36).save("caps/honesta.png")
    plano["honesta"] = [0.0, round(float(hon), 2), "caps/honesta.png"]
    # cartão final nos últimos 2.2 s (se a última cena já não tem CTA)
    if not cenas[-1].get("cta"):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_lines(im, ["SE INSCREVE", _PERF.get("cta_nome") or "PIXEL PROSA"], 760, 96, [AMAR, "#FFFFFF"], LG, stroke=12)
        im.alpha_composite(pill(_PERF.get("cta_frequencia") or "SHORT NOVO TODO DIA 15H", 1000, tam=38))
        im.save("caps/fim.png")
        plano["fim"] = [round(max(0, total - 2.2), 2), round(total, 2), "caps/fim.png"]
    Path("caps/palavras_plano.json").write_text(json.dumps(plano, ensure_ascii=False, indent=1), encoding="utf-8")

if __name__ == "__main__":
    main()
