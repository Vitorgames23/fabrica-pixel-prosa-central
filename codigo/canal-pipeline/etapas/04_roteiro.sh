#!/usr/bin/env bash
set -euo pipefail
source /home/box/tools/canal-pipeline/lib.sh
cd "$WORKDIR"
# 15/11/2026: IA=local -> a IA local (Ollama) escreve o roteiro.json (Tinta sem o Grok Bot)
if [[ ! -f roteiro.json && "${IA:-}" == "local" ]]; then
  log "IA local: escrevendo roteiro.json (pode levar alguns minutos na CPU)..."
  "$PYTHON" "$CANAL_ROOT/etapas/04b_ia_local.py" roteiro || { err "IA local não conseguiu escrever o roteiro"; exit 2; }
fi
if [[ ! -f roteiro.json ]]; then
  err "roteiro.json não existe neste diretório."
  err "A rotina (ou você) precisa escrever o roteiro no estilo do canal:"
  err "  frases curtas, gírias (mano, cara, véi, olha, pô, bora), começar com Ae/Olha só."
  err "Modelo: $CANAL_ROOT/templates/roteiro.exemplo.json"
  err "Úteis: pesquisa.json, briefing.md, trailer/cenas.json"
  exit 2
fi
"$PYTHON" - << 'PY'
import json, sys
from pathlib import Path
d=json.loads(Path("roteiro.json").read_text(encoding="utf-8"))
need=["titulo","texto_narracao","cenas"]
miss=[k for k in need if not d.get(k)]
if miss:
    print("roteiro.json incompleto, faltando:", ", ".join(miss), file=sys.stderr)
    sys.exit(2)
if len(d["texto_narracao"].split()) < 20:
    print("texto_narracao muito curto", file=sys.stderr); sys.exit(2)
print(f"roteiro ok: {d['titulo']!r} — {len(d['cenas'])} cenas, {len(d['texto_narracao'].split())} palavras")
PY
