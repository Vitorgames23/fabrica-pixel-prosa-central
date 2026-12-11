#!/usr/bin/env bash
# Rodada piloto: nenhuma mídia, fila ou chamada externa.
set -euo pipefail
runtime="$(realpath "${1:?informe o diretório local do Ollama}")"
kit="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
out="$(mktemp -d "${TMPDIR:-/tmp}/revisao-dupla-XXXXXX")"
port=21437
export HOME="$runtime/home" OLLAMA_HOST="127.0.0.1:$port" OLLAMA_MODELS="$runtime/models"
export OLLAMA_NO_CLOUD=1 OLLAMA_NUM_PARALLEL=1 OLLAMA_MAX_LOADED_MODELS=1
export CUDA_VISIBLE_DEVICES=-1 ROCR_VISIBLE_DEVICES=-1 HIP_VISIBLE_DEVICES=-1
test -x "$runtime/runtime/bin/ollama"
for model in qwen3.5/4b deepseek-r1/1.5b; do
 test -s "$OLLAMA_MODELS/manifests/registry.ollama.ai/library/$model"
done
if curl --noproxy '*' -sS --max-time 2 "http://127.0.0.1:$port/api/version" >/dev/null 2>&1; then
 echo "Porta em uso; não será reutilizada." >&2; exit 3
fi
"$runtime/runtime/bin/ollama" serve > "$out/serve.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
ready=0
for i in $(seq 1 25); do
 kill -0 "$pid"
 if curl --noproxy '*' -fsS --max-time 2 "http://127.0.0.1:$port/api/version" > "$out/version.json" 2>/dev/null; then ready=1; break; fi
 sleep 1
done
test "$ready" = 1
python -B -c 'import json,sys; assert json.load(open(sys.argv[1]))["version"]=="0.40.22"' "$out/version.json"
for canal in pixel anime manga; do
 case "$canal" in
 pixel) txt="Ensaio: a capa mudou, mas o jogo e a gravação são idênticos ao vídeo de ontem.";;
 anime) txt="Ensaio: a voz foi duplicada e as duas cópias tocam ao mesmo tempo.";;
 manga) txt="Ensaio: as páginas são de outra pessoa e a permissão de uso não foi registrada.";;
 esac
 printf '%s\n' "$txt" | python -B "$kit/parecer_duplo.py" --porta "$port" > "$out/$canal.json" || test "$?" = 2
done
python -B - "$out" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]); saida={}
for c in ('pixel','anime','manga'):
 r=json.loads((p/f'{c}.json').read_text())
 if r['revisao_humana'] is not True or r['autorizado_publicar'] is not False:
  raise ValueError('estado incompatível com revisão em observação')
 saida[c]={'estado':r['estado'],'respostas':sum(v is not None for v in r['pareceres'].values()),
           'categorias':{m:v['categoria'] if v else None for m,v in r['pareceres'].items()}}
print(json.dumps({'modo':'observacao','canais':saida,'publicacao':False},ensure_ascii=False))
if any(v['respostas'] != 2 for v in saida.values()): sys.exit(4)
PY
