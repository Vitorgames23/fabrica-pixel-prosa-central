# shellcheck shell=bash
# Uso: source /home/box/tools/canal-pipeline/lib.sh
CANAL_ROOT=/home/box/tools/canal-pipeline
CANALENV=/home/box/canalenv
export PATH="/home/box/tools/bin:${CANALENV}/bin:${PATH}"
export HF_HOME="${HF_HOME:-/home/box/tools/hf-cache}"
export U2NET_HOME="${U2NET_HOME:-/home/box/models/rembg}"
export IMAGEIO_FFMPEG_EXE="${IMAGEIO_FFMPEG_EXE:-/home/box/tools/ffmpeg/ffmpeg}"
export SDXS_MODEL="${SDXS_MODEL:-/home/box/models/sdxs-512-0.9}"
export CANAL_FONTS="${CANAL_FONTS:-/home/box/tools/fonts}"
export ASSETS_CC0_AUDIO="${ASSETS_CC0_AUDIO:-/home/box/tools/assets-cc0/audio}"
export ASSETS_CC0="${ASSETS_CC0:-/home/box/tools/assets-cc0}"

VOZ_SH=/workspace/entrega/voz-vitor/gerar.sh
FFMPEG=/home/box/tools/bin/ffmpeg
FFPROBE=/home/box/tools/bin/ffprobe
YTDLP=/home/box/tools/bin/yt-dlp
PYTHON=${CANALENV}/bin/python
DUBENV_PY=/home/box/dubenv/bin/python
PYENV_PY=/home/box/tools/pyenv/bin/python

log()  { printf '[%s] %s\n' "$(date +%H:%M:%S)" "$*"; }
err()  { printf '[%s] ERRO: %s\n' "$(date +%H:%M:%S)" "$*" >&2; }
ok()   { printf '[%s] OK  %s\n' "$(date +%H:%M:%S)" "$*"; }

# timeout com mensagem clara; 124 = estourou o tempo
run_to() {
  local secs="$1"; shift
  if command -v timeout >/dev/null 2>&1; then
    timeout --foreground --signal=TERM --kill-after=20s "${secs}" "$@"
  else
    "$@"
  fi
}
