#!/usr/bin/env bash
# Monta no runner do GitHub Actions o MESMO layout de caminhos do box (/home/box/..., /workspace/entrega/...),
# para o código da fábrica (codigo/canal-pipeline) rodar sem alteração. Não usa nenhum segredo.
# Uso (no workflow, depois do checkout e do setup-python 3.13): bash .github/scripts/fabrica_ambiente.sh
# Variáveis: ASSETS_TAG (padrão fabrica-assets-v1), PRECISA_WHISPER=1, PRECISA_YTDLP=1
set -euo pipefail
set +x
WS="${GITHUB_WORKSPACE:-$PWD}"
ASSETS_TAG="${ASSETS_TAG:-fabrica-assets-v1}"
echo "::group::layout /home/box e /workspace"
sudo mkdir -p /home/box/tools/bin /home/box/tools/assets-cc0/audio /workspace/entrega
sudo chown -R "$(id -u):$(id -g)" /home/box /workspace
ln -sfn "$WS/codigo/canal-pipeline" /home/box/tools/canal-pipeline
chmod +x "$WS"/codigo/canal-pipeline/bin/* "$WS"/codigo/canal-pipeline/gameplay/rodar-gameplay \
  "$WS"/codigo/canal-pipeline/gameplay/agenda-gameplay "$WS"/codigo/canal-pipeline/gameplay/comum/montar-jogo \
  "$WS"/codigo/canal-pipeline/etapas/*.py "$WS"/codigo/canal-pipeline/etapas/*.sh 2>/dev/null || true
echo "::endgroup::"

echo "::group::python (um venv no lugar de canalenv/dubenv/xttsenv/yt-api-venv/mt-venv)"
python3 -m venv /home/box/canalenv
/home/box/canalenv/bin/pip install --quiet --disable-pip-version-check \
  numpy==2.5.4 pillow==11.3.0 soundfile==0.14.0 requests \
  faster-whisper==1.2.1 edge-tts==7.3.1 huggingface_hub \
  google-api-python-client google-auth google-auth-oauthlib google-auth-httplib2 yt-dlp
for v in dubenv xttsenv ovenv; do ln -sfn /home/box/canalenv "/home/box/$v"; done
ln -sfn /home/box/canalenv /home/box/tools/yt-api-venv
ln -sfn /home/box/canalenv /home/box/tools/mt-venv
ln -sfn /home/box/canalenv/bin/yt-dlp /home/box/tools/bin/yt-dlp
echo "::endgroup::"

echo "::group::ffmpeg estático 8.1 (BtbN, GitHub releases; reserva: apt)"
if [[ ! -x /home/box/tools/ffmpeg/ffmpeg ]]; then
  mkdir -p /home/box/tools/ffmpeg
  ok=0
  if curl -fsSL --retry 3 -o /tmp/ff.tar.xz https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-n8.1-latest-linux64-gpl-8.1.tar.xz \
     && mkdir -p /tmp/ffx && tar -xJf /tmp/ff.tar.xz -C /tmp/ffx --strip-components=1; then
    cp /tmp/ffx/bin/ffmpeg /tmp/ffx/bin/ffprobe /home/box/tools/ffmpeg/ && ok=1
  fi
  if [[ $ok -ne 1 ]]; then
    echo "::warning::ffmpeg estático indisponível — uso o do apt"
    sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg
    ln -sfn "$(command -v ffmpeg)" /home/box/tools/ffmpeg/ffmpeg; ln -sfn "$(command -v ffprobe)" /home/box/tools/ffmpeg/ffprobe
  fi
fi
ln -sfn /home/box/tools/ffmpeg/ffmpeg /home/box/tools/bin/ffmpeg
ln -sfn /home/box/tools/ffmpeg/ffprobe /home/box/tools/bin/ffprobe
/home/box/tools/bin/ffmpeg -version | head -1
echo "::endgroup::"

echo "::group::assets (release $ASSETS_TAG: fontes OFL, sons Kenney CC0, jogos open source)"
mkdir -p /tmp/assets
gh release download "$ASSETS_TAG" --pattern 'fabrica-assets-*.tar.gz' --dir /tmp/assets --repo "$GITHUB_REPOSITORY" --clobber
mkdir -p /tmp/assets/x && tar -xzf /tmp/assets/fabrica-assets-*.tar.gz -C /tmp/assets/x
cp -a /tmp/assets/x/fonts /home/box/tools/fonts
cp -a /tmp/assets/x/kenney-interface /home/box/tools/assets-cc0/audio/kenney-interface
# jogos de terceiros: os arquivos do repo (bot.js, studio.html, adaptadores) têm prioridade
for j in /tmp/assets/x/jogos/*; do
  id=$(basename "$j"); dst="$WS/codigo/canal-pipeline/gameplay/jogos/$id"
  mkdir -p "$dst/jogo"; cp -an "$j/jogo/." "$dst/jogo/"
done
echo "::endgroup::"

echo "::group::Xvfb / Chrome"
falta=(); command -v Xvfb >/dev/null || falta+=(xvfb); command -v xsetroot >/dev/null || falta+=(x11-xserver-utils)
command -v xdotool >/dev/null || falta+=(xdotool)
if (( ${#falta[@]} )); then sudo apt-get update -qq && sudo apt-get install -y -qq --no-install-recommends "${falta[@]}"; fi
command -v google-chrome >/dev/null && google-chrome --version || echo "::warning::google-chrome ausente"
fc-cache -f /home/box/tools/fonts >/dev/null 2>&1 || true
echo "::endgroup::"

if [[ "${PRECISA_WHISPER:-1}" == "1" ]]; then
  echo "::group::faster-whisper small (Hugging Face público; cache do Actions)"
  export HF_HOME=/home/box/tools/hf-cache
  /home/box/canalenv/bin/python - <<'PY'
from huggingface_hub import snapshot_download
p = snapshot_download("Systran/faster-whisper-small")
print("whisper small em", p)
PY
  du -sh /home/box/tools/hf-cache || true
  echo "::endgroup::"
fi

echo "::group::estado do box -> runner (agenda/histórico do repo)"
mkdir -p /workspace/entrega/canal-auto/autonomo /workspace/entrega/canal-anime /workspace/entrega/canal-manga
[[ -f "$WS/estado/agenda.json" ]] && cp "$WS/estado/agenda.json" /workspace/entrega/canal-auto/agenda.json
[[ -f "$WS/estado/historico.md" ]] && cp "$WS/estado/historico.md" /workspace/entrega/canal-auto/historico.md
[[ -f "$WS/estado/publicados.json" ]] && cp "$WS/estado/publicados.json" /workspace/entrega/canal-auto/publicados.json
echo "::endgroup::"
{
  echo "HF_HOME=/home/box/tools/hf-cache"
  echo "VOZ_SEM_TIMBRE=1"
  echo "CANAL_DIA_IGNORAR_GH=1"
  echo "TZ=America/Sao_Paulo"
  echo "PATH=/home/box/tools/bin:/home/box/tools/canal-pipeline/bin:/home/box/canalenv/bin:$PATH"
} >> "${GITHUB_ENV:-/dev/null}"
df -h / | tail -1
echo "ambiente pronto"
