#!/usr/bin/env bash
# Liga o Ollama local (CPU) em 127.0.0.1:11434. Uso: servir.sh [parar|status]
# Instalado em 15/11/2026 a partir do pacote oficial (ollama.com/download/ollama-linux-amd64.tar.zst),
# sem as bibliotecas CUDA/Vulkan (máquina sem GPU). Modelos em /home/box/tools/ollama/models.
export OLLAMA_HOME=/home/box/tools/ollama OLLAMA_MODELS=/home/box/tools/ollama/models \
       OLLAMA_HOST=127.0.0.1:11434 OLLAMA_KEEP_ALIVE=${OLLAMA_KEEP_ALIVE:-10m} OLLAMA_NUM_PARALLEL=1 \
       OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_NOPRUNE=1
B=/home/box/tools/ollama/bin/ollama
case "${1:-}" in
  parar) pkill -f "$B serve" && echo "ollama parado" || echo "não estava rodando"; exit 0 ;;
  status) curl -s -m 3 http://127.0.0.1:11434/api/version && echo || { echo "desligado"; exit 1; }; exit 0 ;;
esac
if curl -s -m 2 http://127.0.0.1:11434/api/version >/dev/null; then echo "ollama já está rodando"; exit 0; fi
nohup "$B" serve >/tmp/ollama.log 2>&1 &
for i in $(seq 1 30); do curl -s -m 1 http://127.0.0.1:11434/api/version >/dev/null && { echo "ollama ligado (log /tmp/ollama.log)"; exit 0; }; sleep 1; done
echo "ollama não respondeu — ver /tmp/ollama.log"; exit 1
