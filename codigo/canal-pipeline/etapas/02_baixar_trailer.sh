#!/usr/bin/env bash
set -euo pipefail
source /home/box/tools/canal-pipeline/lib.sh
cd "$WORKDIR"
mkdir -p trailer
# idempotente: trailer já baixado e legível -> não baixa de novo
if [[ -s trailer/trailer.mp4 ]] && "$FFPROBE" -v error -show_entries format=duration -of csv=p=0 trailer/trailer.mp4 >/dev/null 2>&1; then
  ok "trailer/trailer.mp4 já existe e abre — reaproveitando"
  exit 0
fi
if [[ "${CANAL_SMOKE:-0}" == "1" ]]; then
  # smoke: trailer sintético de 12 s (sem download, sem direitos de terceiros)
  log "smoke: gerando trailer sintético (testsrc2 12 s, 1920x1080)"
  "$FFMPEG" -v error -y -f lavfi -i "testsrc2=size=1920x1080:rate=30:duration=6" -f lavfi -i "mandelbrot=size=1920x1080:rate=30" \
    -filter_complex "[1:v]trim=duration=6,setpts=PTS-STARTPTS[b];[0:v][b]concat=n=2:v=1[v]" -map "[v]" \
    -c:v libx264 -preset ultrafast -crf 28 -pix_fmt yuv420p trailer/trailer.mp4
  # testa só se o yt-dlp alcança o YouTube (sem baixar nada); falha aqui só avisa
  U=$("$PYTHON" -c "import json; d=json.load(open('pesquisa.json')); print((d.get('itens') or [{}])[0].get('url') or '')" 2>/dev/null || true)
  if [[ -n "$U" ]]; then
    run_to 60 "$YTDLP" --simulate --no-warnings --print title "$U" && ok "yt-dlp alcança o YouTube" || log "AVISO: yt-dlp --simulate falhou (rede?)"
  fi
  ls -lh trailer/trailer.mp4
  exit 0
fi
rm -f trailer/trailer.mp4.part-Frag* 2>/dev/null || true
URL="${CANAL_TRAILER_URL:-}"
if [[ -z "$URL" && -f escolha.json ]]; then
  URL=$("$PYTHON" -c "import json; print(json.load(open('escolha.json')).get('url') or '')")
fi
if [[ -z "$URL" && -f pesquisa.json ]]; then
  URL=$("$PYTHON" -c "import json; d=json.load(open('pesquisa.json')); print((d.get('itens') or [{}])[0].get('url') or '')")
fi
if [[ -z "$URL" ]]; then
  err "sem URL de trailer. Passe --url, ou crie escolha.json, ou rode a etapa pesquisar."
  exit 2
fi
log "baixando $URL"
# limite de tamanho e resolução para caber no disco
# Prefere H.264/AVC: o PySceneDetect desta máquina não abre AV1 (ffmpeg abre).
run_to 450 "$YTDLP" -f "bv[height<=1080][ext=mp4][vcodec^=avc]+ba[ext=m4a]/bv[height<=1080][vcodec!*=av01]+ba[ext=m4a]/b[height<=1080][ext=mp4]/b[height<=1080]" \
  --max-filesize 250M --merge-output-format mp4 \
  -o "trailer/trailer.%(ext)s" --no-playlist --no-warnings \
  --write-info-json --write-description \
  "$URL"
# 21/11/2026: se mesmo assim veio AV1/VP9 (fallback do yt-dlp), transcodifica para H.264 aqui,
# para TODOS os caminhos (rotina do bot e fábrica autônoma), não só na fábrica autônoma.
VCODEC=$("$FFPROBE" -v error -select_streams v:0 -show_entries stream=codec_name -of csv=p=0 trailer/trailer.mp4 2>/dev/null || true)
case "$VCODEC" in
  av1|av01|vp9|vp8)
    log "trailer veio em $VCODEC — transcodificando para H.264 (cenas/montagem)"
    run_to 900 "$FFMPEG" -y -hide_banner -loglevel error -i trailer/trailer.mp4 \
      -map 0:v:0 -map '0:a:0?' -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p \
      -c:a aac -ac 2 -movflags +faststart trailer/trailer.h264.mp4
    mv -f trailer/trailer.h264.mp4 trailer/trailer.mp4
    ok "trailer agora é H.264"
    ;;
esac
ls -lh trailer/trailer.mp4
ok "trailer pronto"
