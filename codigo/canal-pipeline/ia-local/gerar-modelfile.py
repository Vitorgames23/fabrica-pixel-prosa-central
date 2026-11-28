#!/usr/bin/env python3
"""Gera o Modelfile do modelo local 'pixel-prosa': SYSTEM = MANUAL.md + 2 roteiros publicados (few-shot).
Os aprendizados (conhecimento/aprendizados.md) NÃO entram no Modelfile: o bin/ia-local injeta a versão atual a cada chamada.
Uso: gerar-modelfile.py [--base qwen2.5:3b] > Modelfile ; depois: ollama create pixel-prosa -f Modelfile
Sem segredos: só regras públicas do canal e roteiros já publicados."""
import sys
from pathlib import Path

K = Path(__file__).resolve().parent / "conhecimento"
base = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else "qwen2.5:3b"


def ler(p):
    return (K / p).read_text(encoding="utf-8").strip()


system = (Path(__file__).resolve().parent / "MANUAL.md").read_text(encoding="utf-8").strip()
ex = [
    ("Roteiro Pixel Prosa, teoria curta (formato antigo de ~50 s): Minecraft, drop de inverno, cavernas de gelo, tudo faz som, bloco com rosto na Cidade Ancestral.",
     ler("exemplos/pixel_2026-11-14_minecraft.txt")),
    ("Roteiro Pixel Prosa completo (2:50, ~390 palavras): Clash Royale temporada Rei contra Rei. Fatos: Gigante Evoluído fica com Fúria a 50% de vida e deixa poças de Fúria; Espelho Evoluído copia a última carta já evoluída; Crown Series na Arena 17 com 6.000 troféus; Deck Wizard; desafio Quick Wit dia 16. Teoria: Rei do espelho.",
     ler("exemplos/pixel_2026-11-15_clash.txt")),
]
q = lambda s: s.replace('"""', "'''")
out = [f"FROM {base}",
       "PARAMETER num_ctx 8192", "PARAMETER temperature 0.75", "PARAMETER top_p 0.9",
       "PARAMETER repeat_penalty 1.08", "PARAMETER num_predict 1400",
       f'SYSTEM """{q(system)}"""']
for u, a in ex:
    out.append(f'MESSAGE user """{q(u)}"""')
    out.append(f'MESSAGE assistant """{q(a)}"""')
print("\n".join(out))
