#!/usr/bin/env python3
"""SRT sincronizado com o ÁUDIO FINAL (21/11/2026).

Usa palavras.json (faster-whisper sobre a voz.mp3 final) para dar a cada fala
o tempo real em que ela é dita. Falas longas são quebradas em cues de até
~10 palavras / ~6 s. Sem palavras.json válido, cai para roteiro["subs"].
Também traz `checar_srt()` usado pelo QC final (fabrica-checar-fatos final).
Só biblioteca padrão.
"""
from __future__ import annotations
import json
import re
import unicodedata
from pathlib import Path


def _tok(s: str) -> list[str]:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", s)


def ts(s: float) -> str:
    s = max(0.0, float(s))
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    sec = s % 60
    return f"{h:02d}:{m:02d}:{sec:06.3f}".replace(".", ",")


def parse_ts(t: str) -> float:
    h, m, rest = t.strip().split(":")
    s, ms = rest.replace(".", ",").split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def ler_srt(path: Path) -> list[tuple[float, float, str]]:
    out = []
    txt = Path(path).read_text(encoding="utf-8", errors="replace")
    for bloco in re.split(r"\n\s*\n", txt.strip()):
        ls = [l for l in bloco.splitlines() if l.strip()]
        ix = next((k for k, l in enumerate(ls) if "-->" in l), -1)
        if ix < 0:
            continue
        a, b = ls[ix].split("-->")
        try:
            out.append((parse_ts(a), parse_ts(b), " ".join(ls[ix + 1:]).strip()))
        except Exception:
            continue
    return out


def palavras_validas(work: Path) -> list[dict] | None:
    pj, voz = work / "palavras.json", work / "voz.mp3"
    if not pj.is_file():
        return None
    if voz.is_file() and pj.stat().st_mtime + 1 < voz.stat().st_mtime:
        return None  # palavras de uma voz antiga
    try:
        ws = json.loads(pj.read_text(encoding="utf-8")).get("palavras") or []
    except Exception:
        return None
    return ws or None


def alinhar_falas(falas: list[str], ws: list[dict]) -> list[tuple[float, float, list[dict]]] | None:
    """Casa as palavras do whisper com as falas na ordem (contagem de tokens,
    com ressincronia por palavra igual). Retorna [(ini, fim, palavras_da_fala)]."""
    wt = [(w, _tok(w.get("w", ""))) for w in ws]
    flat = []  # (token, idx_palavra)
    for i, (_w, toks) in enumerate(wt):
        for t in toks:
            flat.append((t, i))
    if not flat:
        return None
    pos = 0
    res = []
    for f in falas:
        ft = _tok(f)
        if not ft:
            continue
        # tenta achar o 1º token da fala perto da posição atual (ressincroniza)
        busca = flat[pos:pos + 12]
        off = next((k for k, (t, _i) in enumerate(busca) if t == ft[0]), 0)
        ini = min(pos + off, len(flat) - 1)
        fim = min(ini + len(ft), len(flat)) - 1
        if fim < ini:
            fim = ini
        i0, i1 = flat[ini][1], flat[fim][1]
        res.append((float(ws[i0]["a"]), float(ws[i1]["b"]), ws[i0:i1 + 1]))
        pos = fim + 1
        if pos >= len(flat):
            pos = len(flat) - 1
    return res


def _quebrar(texto: str, a: float, b: float, pal: list[dict], max_p=10, max_d=6.0):
    palavras = texto.split()
    if len(palavras) <= max_p and (b - a) <= max_d:
        return [(a, b, texto)]
    n = max(2, -(-len(palavras) // max_p), int(-(-(b - a) // max_d)))
    tam = -(-len(palavras) // n)
    pedacos = [" ".join(palavras[k:k + tam]) for k in range(0, len(palavras), tam)]
    out, acc = [], 0
    total = max(1, len(palavras))
    for p in pedacos:
        k0 = acc
        acc += len(p.split())
        if pal and len(pal) >= 2:
            j0 = min(len(pal) - 1, int(k0 * len(pal) / total))
            j1 = min(len(pal) - 1, max(j0, int(acc * len(pal) / total) - 1))
            out.append((float(pal[j0]["a"]), float(pal[j1]["b"]), p))
        else:
            out.append((a + (b - a) * k0 / total, a + (b - a) * acc / total, p))
    return out


def cues(work: Path, falas: list[str], subs_fallback=None, traducoes: dict | None = None):
    """{lang: [(a,b,texto)]} — pt-BR sempre; traduções só se tiverem 1 texto por fala."""
    ws = palavras_validas(work)
    al = alinhar_falas(falas, ws) if ws else None
    out = {}
    if al and len(al) == len([f for f in falas if _tok(f)]):
        falas_ok = [f for f in falas if _tok(f)]
        pt = []
        for (a, b, pal), f in zip(al, falas_ok):
            pt += _quebrar(f, a, b, pal)
        out["pt-BR"] = pt
        for lang, seq in (traducoes or {}).items():
            if seq and len(seq) == len(falas_ok):
                out[lang] = [(a, b, str(t)) for (a, b, _p), t in zip(al, seq) if str(t).strip()]
        out["_fonte"] = "palavras.json (áudio final)"
        return out
    subs = subs_fallback or []
    if subs:
        out["pt-BR"] = [(s[0], s[1], s[2]) for s in subs if isinstance(s, (list, tuple)) and len(s) > 2]
        for lang, seq in (traducoes or {}).items():
            if seq and len(seq) == len(subs):
                out[lang] = [(s[0], s[1], str(t)) for s, t in zip(subs, seq) if str(t).strip()]
    out["_fonte"] = "roteiro.subs (sem palavras.json — conferir sincronia)"
    return out


def escrever(path: Path, lista):
    linhas = []
    for i, (a, b, t) in enumerate(lista, 1):
        if b <= a:
            b = a + 0.4
        linhas += [str(i), f"{ts(a)} --> {ts(b)}", t, ""]
    Path(path).write_text("\n".join(linhas), encoding="utf-8")


def checar_srt(srt: Path, work: Path | None = None, dur_video: float | None = None) -> list[str]:
    """Problemas de sincronia/forma. Lista vazia = ok."""
    probs = []
    cs = ler_srt(srt)
    if not cs:
        return [f"{Path(srt).name}: vazio ou ilegível"]
    rapidas = [c for c in cs if (c[1] - c[0]) < 0.35 and len(c[2].split()) >= 3]
    longas = [c for c in cs if (c[1] - c[0]) > 9.0]
    if rapidas:
        probs.append(f"{len(rapidas)} cue(s) rápidas demais p/ ler (ex.: '{rapidas[0][2][:50]}')")
    if longas:
        probs.append(f"{len(longas)} cue(s) com mais de 9 s (ex.: '{longas[0][2][:50]}')")
    for k in range(1, len(cs)):
        if cs[k][0] + 0.05 < cs[k - 1][0]:
            probs.append("cues fora de ordem")
            break
    if dur_video and cs[-1][1] > dur_video + 1.0:
        probs.append(f"última cue termina em {cs[-1][1]:.1f}s, vídeo tem {dur_video:.1f}s")
    if work is not None:
        ws = palavras_validas(work)
        if ws:
            # cada cue deve começar perto de uma palavra que contenha seu 1º token
            ruins = 0
            for a, b, t in cs:
                tk = _tok(t)
                if not tk:
                    continue
                perto = [w for w in ws if abs(float(w["a"]) - a) <= 1.2]
                if perto and not any(tk[0] in _tok(w.get("w", "")) for w in perto):
                    ruins += 1
            if ruins > max(2, len(cs) // 6):
                probs.append(f"{ruins}/{len(cs)} cue(s) não batem com o áudio final (palavras.json)")
    return probs
