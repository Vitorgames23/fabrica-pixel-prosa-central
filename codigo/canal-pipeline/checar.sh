#!/usr/bin/env bash
# Verificador de saúde do pipeline do canal @Pixel-Prosa.
# Uso: checar.sh [--completo]
# --completo também gera 1 imagem IA de teste (uns 6–40 s).
set -euo pipefail
SOURCE="${BASH_SOURCE[0]}"
ROOT="$(cd "$(dirname "$SOURCE")" && pwd)"
# shellcheck source=lib.sh
source "$ROOT/lib.sh"

COMPLETO=0
[[ "${1:-}" == "--completo" ]] && COMPLETO=1

PASS=0
FAIL=0
WARN=0
fail() { err "$1"; FAIL=$((FAIL+1)); }
pass() { ok "$1"; PASS=$((PASS+1)); }
warn() { log "AVISO: $1"; WARN=$((WARN+1)); }

echo "=== checagem do canal Pixel Prosa $(date '+%Y-%m-%d %H:%M:%S %Z') ==="

# disco / RAM
AVAIL_KB=$(df -Pk / | awk 'NR==2{print $4}')
AVAIL_GB=$(awk -v k="$AVAIL_KB" 'BEGIN{printf "%.1f", k/1024/1024}')
if awk -v k="$AVAIL_KB" 'BEGIN{exit !(k<1500000)}'; then
  fail "disco livre ${AVAIL_GB} GB (mínimo recomendado: 2 GB)"
elif awk -v k="$AVAIL_KB" 'BEGIN{exit !(k<3000000)}'; then
  warn "disco livre só ${AVAIL_GB} GB — evite baixar trailers grandes"
  pass "disco ${AVAIL_GB} GB"
else
  pass "disco livre ${AVAIL_GB} GB"
fi
MEM=$(awk '/MemAvailable/{printf "%.1f", $2/1024/1024}' /proc/meminfo)
pass "RAM disponível ${MEM} GB"

req_cmd() {
  local c="$1"
  if command -v "$c" >/dev/null 2>&1; then pass "comando $c -> $(command -v "$c")"
  else fail "comando ausente: $c"; fi
}
req_file() {
  local f="$1" lbl="${2:-$1}"
  if [[ -e "$f" ]]; then pass "$lbl"
  else fail "faltando $lbl ($f)"; fi
}

req_cmd ffmpeg; req_cmd ffprobe; req_cmd yt-dlp
req_cmd magick; req_cmd rembg
req_cmd scenedetect; req_cmd auto-editor
req_cmd gerar-imagem; req_cmd upscale
req_file "$VOZ_SH" "gerar.sh da voz C"
req_file "$SDXS_MODEL/unet/diffusion_pytorch_model.safetensors" "modelo SDXS-512-0.9"
req_file "$CANALENV/bin/python" "canalenv"
req_file "$DUBENV_PY" "dubenv (edge-tts)"
req_file "$CANAL_FONTS/Montserrat-VariableFont_wght.ttf" "fonte Montserrat"
req_file "$CANAL_FONTS/BebasNeue-Regular.ttf" "fonte Bebas Neue"
req_file "$CANAL_FONTS/Anton-Regular.ttf" "fonte Anton"
req_file "$CANAL_FONTS/LuckiestGuy-Regular.ttf" "fonte Luckiest Guy"
req_file "$CANAL_FONTS/NotoColorEmoji.ttf" "fonte Noto Color Emoji (use size 109)"
req_file "$ASSETS_CC0_AUDIO/kenney-interface/confirmation_001.wav" "SFX Kenney CC0"
req_file "$ROOT/bin/fabrica-status" "fabrica-status (status.json do painel)"
req_file "$ROOT/etapas/12_thumbnail.py" "etapa THUMBNAIL"
req_file "$ROOT/etapas/13_agenda.py" "etapa AGENDA"
# atualização 15/11/2026
req_file "$ROOT/bin/voz-natural" "voz-natural (voz C frase a frase; VOZ_MODO=classico volta ao gerar.sh)"
req_file "$ROOT/etapas/palavras.py" "palavras.py (tempos palavra a palavra)"
req_file "$ROOT/etapas/20_longo.py" "etapa LONGO 16:9 (canal-longo)"
req_file "$ROOT/bin/qc-video" "qc-video (QC visual pré-entrega; não roda sozinho aqui para não atrasar a rotina)"
req_file "$ROOT/templates/roteiro.smoke.json" "roteiro do smoke (canal-rodar --smoke)"
if compgen -G "${HF_HOME:-/home/box/tools/hf-cache}/hub/models--Systran--faster-whisper-small/snapshots/*/model.bin" >/dev/null; then
  pass "faster-whisper small no cache local (legenda palavra a palavra)"
else
  fail "faster-whisper small não está no cache local (legenda palavra a palavra cairia no modo clássico)"
fi
if [[ -x "$ROOT/bin/voz-natural" ]] && head -1 "$ROOT/bin/voz-natural" | grep -q xttsenv && /home/box/xttsenv/bin/python -c "import numpy, soundfile" 2>/dev/null; then
  pass "voz-natural: python do xttsenv com numpy/soundfile"
else
  fail "voz-natural sem o python do xttsenv"
fi
if [[ -f /workspace/fabrica-app/.deploy-bloqueado ]]; then
  warn "deploy do app no Netlify BLOQUEADO (créditos esgotados) — app público mostra dados antigos; painel local ok"
fi
# --- atualização grande 15/11/2026: perfis, ferramentas novas, IA local, API do YouTube ---
if "$PYTHON" "$ROOT/bin/canal-perfil" >/dev/null 2>&1; then pass "perfis de canal: $("$PYTHON" "$ROOT/bin/canal-perfil" | awk '{print $1}' | tr '\n' ' ')"; else fail "perfis de canal (perfis/*.json) inválidos"; fi
for t in canal-pacote canal-limpar canal-tema canal-folha canal-relatorio canal-perfil ia-local ia-local-aprender qc-video; do
  if "$PYTHON" -m py_compile "$ROOT/bin/$t" 2>/dev/null; then :; else fail "bin/$t não compila"; fi
done
for e in 04b_ia_local.py retomada.py perfil.py _tts_lote.py 09_montar.py 10_dublar.py 11_qa.py 08_legendas.py; do
  "$PYTHON" -m py_compile "$ROOT/etapas/$e" 2>/dev/null || fail "etapas/$e não compila"
done
pass "ferramentas novas compilam (canal-pacote/limpar/tema/folha/relatorio, ia-local, retomada, dublagem em lote)"
if /home/box/tools/ollama/servir.sh status >/dev/null 2>&1; then
  pass "IA local: Ollama ligado ($(/home/box/tools/ollama/bin/ollama list 2>/dev/null | awk 'NR>1{print $1}' | tr '\n' ' '))"
elif [[ -x /home/box/tools/ollama/bin/ollama ]]; then
  warn "IA local instalada mas desligada (liga sozinha no ia-local; ou /home/box/tools/ollama/servir.sh)"
else
  warn "IA local (Ollama) não instalada — IA=local indisponível"
fi
if [[ -f /workspace/entrega/youtube-api/token_pixel.json ]]; then pass "API do YouTube: token do Pixel presente (yt-enviar / yt-metricas)"; else warn "API do YouTube sem token do Pixel"; fi
if [[ -f /workspace/fabrica/index.html ]]; then pass "painel Fábrica (/workspace/fabrica)"; else warn "painel Fábrica não encontrado em /workspace/fabrica"; fi

# python imports
if "$PYTHON" - <<'PY'
mods = ["torch","diffusers","cv2","scenedetect","moviepy","PIL","auto_editor","soundfile","numpy"]
bad=[]
for m in mods:
    try:
        __import__(m)
    except Exception as e:
        bad.append(f"{m}: {e}")
import sys
if bad:
    print("FALHA imports:", "; ".join(bad)); sys.exit(1)
print("ok")
PY
then pass "imports do canalenv (torch, diffusers, cv2, scenedetect, moviepy, auto_editor, PIL)"
else fail "imports do canalenv"
fi

if "$DUBENV_PY" -c "import edge_tts,faster_whisper; print('ok')" >/dev/null 2>&1; then
  pass "edge-tts + faster-whisper (dubenv)"
else
  fail "edge-tts / faster-whisper no dubenv"
fi

# ffmpeg / yt-dlp versões rápidas
if "$FFMPEG" -version >/dev/null 2>&1; then pass "ffmpeg responde"; else fail "ffmpeg não roda"; fi
if "$YTDLP" --version >/dev/null 2>&1; then pass "yt-dlp $($YTDLP --version)"; else fail "yt-dlp não roda"; fi

# upscale fallback (sempre deve funcionar via magick)
TMP=$(mktemp -d /tmp/canal-checar.XXXX)
"$PYTHON" -c "from PIL import Image; Image.new('RGB',(32,32),(10,20,30)).save('$TMP/a.png')"
if upscale "$TMP/a.png" "$TMP/b.png" 2 >/dev/null; then
  pass "upscale (magick fallback; Upscayl-ncnn precisa de Vulkan/GPU e falha nesta máquina)"
else
  fail "upscale/magick"
fi

if [[ $COMPLETO -eq 1 ]]; then
  log "teste completo: 1 imagem IA (pode levar até 1 min a frio)..."
  if run_to 180 gerar-imagem "simple blue crystal, dark cave, no text" "$TMP/ia.png" --seed 1 >/tmp/canal-checar-ia.log 2>&1; then
    pass "gerar-imagem $(rg -o 'total=[0-9.]+s' /tmp/canal-checar-ia.log | tail -1)"
  else
    fail "gerar-imagem (ver /tmp/canal-checar-ia.log)"
  fi
  if run_to 60 rembg i "$TMP/a.png" "$TMP/nobg.png" >/dev/null 2>&1; then
    pass "rembg u2net"
  else
    fail "rembg"
  fi
else
  log "pulei gerar-imagem e rembg (passe --completo para testar de verdade)"
fi

rm -rf "$TMP"

# --- atualização pesada 21/11/2026 ---
req_file "$ROOT/bin/canal-dia" "canal-dia (já saiu o vídeo de hoje? evita postar 2x)"
req_file "$ROOT/etapas/legendas_srt.py" "legendas_srt.py (SRT pelo áudio final)"
if "$PYTHON" "$ROOT/bin/fabrica-checar-fatos" final --help >/dev/null 2>&1; then
  pass "fabrica-checar-fatos final (QC final antes de postar)"
else
  fail "fabrica-checar-fatos sem o subcomando final"
fi
if "$PYTHON" -c "import sys;sys.path.insert(0,'$ROOT/etapas');import roteiro_regras as r;assert r.e_metadado('Song: X') and r.e_metadado('Publicado em: 2023-12-04')" 2>/dev/null; then
  pass "filtro de metadado no roteiro (não lê 'Song:', 'Publicado em:' etc.)"
else
  fail "filtro de metadado do roteiro quebrado"
fi
if grep -q "recuso usar arte de IA" "$ROOT/etapas/09_montar.py" && grep -q "proibido_ia" "$ROOT/etapas/06_arte.py"; then
  pass "só imagens oficiais/reais (arte + montagem recusam arte de IA)"
else
  fail "trava contra arte de IA ausente na arte/montagem"
fi
grep -q "transcodificando para H.264" "$ROOT/etapas/02_baixar_trailer.sh" && pass "trailer AV1/VP9 -> H.264 no download" || fail "sem transcode AV1->H.264 no download"
grep -q "parando o Ollama antes de" "$ROOT/rodar.sh" && pass "Ollama é parado antes da montagem" || warn "rodar.sh não para o Ollama antes da montagem"
_ap=/workspace/entrega/canal-auto/autonomo
if [[ -f "$_ap/DESLIGADO" ]]; then
  warn "loop de recuperação DESLIGADO ($_ap/DESLIGADO)"
elif [[ -f "$_ap/loop.pid" ]] && kill -0 "$(cat "$_ap/loop.pid")" 2>/dev/null; then
  pass "loop de recuperação rodando (pid $(cat "$_ap/loop.pid"))"
else
  warn "loop de recuperação parado (relança no login, ou: nohup $ROOT/bin/fabrica-autonoma-loop &)"
fi
"$PYTHON" "$ROOT/bin/canal-dia" pendentes 2>/dev/null | sed 's/^/   dia: /' || true

echo
echo "=== resultado: $PASS ok, $WARN avisos, $FAIL falhas ==="
if [[ $FAIL -gt 0 ]]; then
  err "pipeline NÃO está pronto"
  exit 1
fi
ok "pipeline pronto para rodar.sh (a postagem no Studio continua manual)"
exit 0
