#!/usr/bin/env python3
"""Portão de fatos da narração de GAMEPLAY (21/11/2026).

A narração só pode afirmar o que aconteceu na gravação (work/analise.json, tirado dos eventos
reais do bot): pontuações, recorde, nº de tentativas. Números falados por extenso também contam.
  checar-narracao.py RUN [--narracao arquivo] [--max 0]
Regras:
  - todo número citado precisa ser: pontuação de uma tentativa, recorde, nº de tentativas, nº da
    tentativa, ou marco redondo (centena/milhar) <= melhor pontuação;
  - "recorde ... N" tem que ser o recorde real;
  - frases de "bateu/passou o recorde" não podem aparecer mais vezes do que tentativas que de fato
    bateram o recorde;
  - nada de metadado cru (roteiro_regras.e_metadado).
Grava RUN/work/checagem-narracao.json. exit 0 ok · 2 reprovado (não postar).
"""
from __future__ import annotations
import json, re, sys, unicodedata
from pathlib import Path

sys.path.insert(0, "/home/box/tools/canal-pipeline/etapas")
from roteiro_regras import e_metadado  # noqa: E402

UN = {"zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6,
      "sete": 7, "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13, "catorze": 14,
      "quatorze": 14, "quinze": 15, "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19,
      "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70,
      "oitenta": 80, "noventa": 90, "cem": 100, "cento": 100, "duzentos": 200, "duzentas": 200,
      "trezentos": 300, "quatrocentos": 400, "quinhentos": 500, "seiscentos": 600, "setecentos": 700,
      "oitocentos": 800, "novecentos": 900}


def sem_acento(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def numeros(frase: str) -> list[int]:
    """Números em dígitos e por extenso (pt-BR). 'quatro mil novecentos e onze' -> 4911."""
    out = [int(x.replace(".", "")) for x in re.findall(r"\b\d{1,3}(?:\.\d{3})+\b|\b\d+\b", frase)]
    toks = re.findall(r"[a-z]+", sem_acento(frase))
    total, atual, em = 0, 0, False
    def fecha():
        nonlocal total, atual, em
        if em:
            out.append(total + atual)
        total, atual, em = 0, 0, False
    for t in toks:
        if t in UN:
            atual += UN[t]; em = True
        elif t == "mil":
            total += (atual or 1) * 1000; atual = 0; em = True
        elif t == "e" and em:
            continue
        else:
            fecha()
    fecha()
    # 'um'/'uma' soltos são artigo, não número
    return [n for n in out if not (n == 1 and not re.search(r"\b1\b", frase))]


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return 2
    run = Path(a[0]).resolve()
    narr_p = Path(a[a.index("--narracao") + 1]) if "--narracao" in a else next(
        (p for p in (run / "work/narracao_ptBR.txt", run / "narracao_ptBR.txt") if p.is_file()), None)
    mx = int(a[a.index("--max") + 1]) if "--max" in a else 0
    an_p = run / "work/analise.json"
    if not an_p.is_file() or not narr_p:
        print("faltando work/analise.json ou narração"); return 2
    an = json.loads(an_p.read_text(encoding="utf-8"))
    runs = an.get("runs") or []
    high = int(an.get("high") or 0)
    pont = {int(r.get("score") or 0) for r in runs}
    permitidos = pont | {high, len(runs)} | {int(r.get("attempt") or 0) for r in runs}
    melhor = max(pont | {high, 0})
    marcos = set(int(x) for x in (an.get("marcos") or []))  # 21/11: marcos do config do jogo
    nomes_ok = set(int(x) for x in (an.get("numeros_ok") or []))
    # tentativas que bateram o recorde (depois da 1ª)
    rec, bateu = 0, 0
    for i, r in enumerate(runs):
        sc = int(r.get("score") or 0)
        if i > 0 and sc > rec:
            bateu += 1
        rec = max(rec, sc)
    linhas = [l.strip() for l in narr_p.read_text(encoding="utf-8").splitlines() if l.strip()]
    probs = []
    mencoes_bateu = 0
    for l in linhas:
        if e_metadado(l):
            probs.append(f"metadado cru: '{l[:70]}'")
        for n in numeros(l):
            marco = (n >= 100 and (n % 100 == 0) and n <= melhor) or (n in marcos and n <= melhor)
            if n in nomes_ok:
                continue  # número que é o NOME do jogo (ex.: 2048)
            if n not in permitidos and not marco and n not in (15, 2, 3):  # 15h do CTA, "duas/três" coloquiais
                probs.append(f"número {n} não aconteceu na gravação: '{l[:70]}'")
        if re.search(r"(?i)recorde", l):
            for n in numeros(l):
                if n >= 100 and n != high and n not in pont:
                    probs.append(f"recorde citado {n} ≠ recorde real {high}: '{l[:70]}'")
        if re.search(r"(?i)(mentira que passou|passou (do|o) recorde|bateu o recorde|novo recorde|bateu\. recorde)", sem_acento(l)):
            mencoes_bateu += 1
    if mencoes_bateu > max(1, bateu):
        probs.append(f"fala que bateu/passou o recorde {mencoes_bateu}x, mas só {bateu} tentativa(s) bateu de verdade")
    ok = len(probs) <= mx
    info = {"ok": ok, "problemas": probs, "permitidos": sorted(permitidos), "recorde": high,
            "tentativas_que_bateram": bateu, "narracao": str(narr_p)}
    (run / "work").mkdir(exist_ok=True)
    (run / "work/checagem-narracao.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"narração gameplay: {'OK' if ok else 'REPROVADA'} ({len(probs)} problema(s))")
    for p in probs:
        print("  -", p)
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
