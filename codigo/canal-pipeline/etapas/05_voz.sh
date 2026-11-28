#!/usr/bin/env bash
# NARRAÇÃO (voz C). Atualização 15/11/2026:
#   VOZ_MODO=natural  (padrão) -> bin/voz-natural: frase a frase, pausas curtas naturais,
#                                  variação leve de rate/pitch, de-esser/EQ/comp, 1 passada OpenVoice.
#                                  Se falhar, cai sozinho no gerar.sh clássico.
#   VOZ_MODO=classico            -> /workspace/entrega/voz-vitor/gerar.sh (como era até 14/11).
# Idempotente: se voz.mp3 já existe e é válido (e o texto não mudou), não regera.
set -euo pipefail
source /home/box/tools/canal-pipeline/lib.sh
cd "$WORKDIR"
TEXTO=$("$PYTHON" -c "import json; print(json.load(open('roteiro.json'))['texto_narracao'])")
[[ -n "$TEXTO" ]] || { err "texto_narracao vazio"; exit 2; }
[[ -x "$VOZ_SH" ]] || { err "não achei $VOZ_SH"; exit 2; }
MODO="${VOZ_MODO:-natural}"
PRON_VER=$("$PYTHON" -c "import sys; sys.path.insert(0,'/home/box/tools/canal-pipeline/etapas'); from pronuncia import VERSAO; print(VERSAO)" 2>/dev/null || echo 0)
HASH=$(printf '%s|%s|%s' "$MODO" "$PRON_VER" "$TEXTO" | sha1sum | cut -c1-16)
if [[ -s voz.mp3 && -f voz.hash && "$(cat voz.hash)" == "$HASH" ]] && "$FFPROBE" -v error voz.mp3 >/dev/null 2>&1; then
  ok "voz.mp3 já existe para este texto (modo $MODO) — reaproveitando"
  exit 0
fi
rm -f voz.tmp.mp3
if [[ "${CANAL_SMOKE:-0}" == "1" && "${SMOKE_VOZ_REAL:-1}" != "1" ]]; then
  log "smoke: voz rápida (edge-tts puro, sem OpenVoice)"
  "$DUBENV_PY" -m edge_tts --voice pt-BR-AntonioNeural --rate=-5% --text "$TEXTO" --write-media voz.tmp.mp3
elif [[ "$MODO" == "classico" ]]; then
  log "gerando narração com voz C clássica (gerar.sh)..."
  "$VOZ_SH" "$TEXTO" "$WORKDIR/voz.tmp.mp3"
else
  log "gerando narração com voz C natural (voz-natural; fallback gerar.sh)..."
  "$CANAL_ROOT/bin/voz-natural" "$TEXTO" "$WORKDIR/voz.tmp.mp3" --json "$WORKDIR/voz.info.json"
fi
"$FFPROBE" -v error voz.tmp.mp3 >/dev/null || { err "voz gerada inválida"; exit 3; }
mv -f voz.tmp.mp3 voz.mp3
echo "$HASH" > voz.hash
ls -lh voz.mp3
ok "voz pronta (modo $MODO)"
