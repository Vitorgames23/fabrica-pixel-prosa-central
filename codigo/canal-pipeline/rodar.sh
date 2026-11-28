#!/usr/bin/env bash
# Orquestrador dos Shorts de @Pixel-Prosa.
# Encadeia pesquisa → baixar trailer → cenas → (roteiro) → voz → arte →
# música/sfx → legendas → montagem → dublagens → QA → thumbnail → agenda.
# A cada etapa grava /workspace/entrega/canal-auto/status.json (painel Fábrica).
# NÃO publica no YouTube. A postagem fica para o navegador / YouTube Studio.
#
# Uso:
#   rodar.sh --dir DIR [--from ETAPA] [--only ETAPA] [--url URL] [--query "busca"]
#   rodar.sh --dir DIR --forcar ETAPA     # refaz a partir dessa etapa
#   rodar.sh --smoke [--manter]           # teste rápido de TODAS as etapas numa amostra mínima
#                                         # (/tmp, trailer sintético, status/agenda separados, nada publicado)
#   rodar.sh --canal pixel|anime|manga …  # perfil do canal (ou CANAL=...; padrão pixel = igual a antes)
#   IA=local rodar.sh …                   # Farelo/Tinta pela IA local (Ollama): roteiro + ajuste pós-voz
#   rodar.sh --estado [--dir DIR]         # mostra checkpoints/travas/tmp sem rodar nada
# Atualização 15/11/2026: trava contra 2 runs no mesmo DIR, checagem de disco, novas tentativas
# automáticas nas etapas de rede (pesquisar/baixar/voz/dublar/thumbnail), relatório por etapa em
# .etapas/NOME.json e nota de erro no <run>/<mesa>.done.json (FABRICA_DONE=1), linha do tempo no painel.
#
# Etapas: pesquisar baixar cenas roteiro voz arte musica legendas montar dublar qa thumbnail agenda
# Retomada: etapas já concluídas (arquivo .etapas/NOME.ok) são puladas, a menos que --forcar.
# Atualização GRANDE 15/11/2026 (noite):
#   - perfis de canal (perfis/*.json): saída, duração, tamanho, selo, status/agenda próprios; anime/manga
#     nunca disparam o fabrica-publicar (app/Netlify é só do Pixel);
#   - retomada robusta: limpa *.tmp/*.fix/*.2pass de run interrompido, mata processos ÓRFÃOS do run
#     anterior (ppid=1 e cwd no DIR), confere se a saída de cada .ok ainda existe/é válida (senão refaz),
#     e se o roteiro.json mudou desde a última etapa, refaz da voz em diante (voz/arte têm cache);
#   - --only usa trava compartilhada (Eco e Lente podem rodar juntos) + trava por etapa;
#   - QA chama o qc-video (timeout da etapa 420 s); dublagem paralela; tamanho automático na montagem;
#   - IA=local: etapa 'ajustar' depois da voz (tempos, cenas, traduções, títulos pela IA local).
set -euo pipefail
SOURCE="${BASH_SOURCE[0]}"
ROOT="$(cd "$(dirname "$SOURCE")" && pwd)"
# shellcheck source=lib.sh
source "$ROOT/lib.sh"

usage() { sed -n '2,16p' "$0" | sed 's/^# \?//'; exit 2; }

DIR=""
FROM=""
ONLY=""
FORCAR=""
URL="${CANAL_TRAILER_URL:-}"
QUERY="${CANAL_BUSCA:-minecraft trailer}"
SMOKE=0
MANTER=0
ESTADO=0
CANAL="${CANAL:-pixel}"
IA="${IA:-}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dir) DIR="${2:?}"; shift 2 ;;
    --from) FROM="${2:?}"; shift 2 ;;
    --only) ONLY="${2:?}"; shift 2 ;;
    --forcar|--force) FORCAR="${2:?}"; shift 2 ;;
    --url) URL="${2:?}"; shift 2 ;;
    --query) QUERY="${2:?}"; shift 2 ;;
    --smoke) SMOKE=1; shift ;;
    --manter) MANTER=1; shift ;;
    --canal) CANAL="${2:?}"; shift 2 ;;
    --ia) IA="${2:?}"; shift 2 ;;
    --estado) ESTADO=1; shift ;;
    -h|--help) usage ;;
    *) err "argumento desconhecido: $1"; usage ;;
  esac
done

# perfil do canal -> CANAL_AUTO, limites de duração/tamanho, selo (padrão pixel = comportamento antigo)
PERFIL_ENV="$("$PYTHON" "$ROOT/bin/canal-perfil" env "$CANAL")" || { err "perfil inválido: $CANAL"; exit 2; }
eval "$PERFIL_ENV"
export CANAL IA CANAL_CTA_NOME="$("$PYTHON" -c "import sys,json;print(json.load(open(sys.argv[1])).get('cta_nome',''))" "$ROOT/perfis/$CANAL.json")"
if [[ "$CANAL" != "pixel" ]]; then
  export CANAL_STATUS="${CANAL_STATUS:-$CANAL_STATUS_PERFIL}" CANAL_AGENDA="${CANAL_AGENDA:-$CANAL_AGENDA_PERFIL}"
  export FABRICA_NO_PUBLICAR=1 CANAL_PUBLICADOS="${CANAL_PUBLICADOS:-$CANAL_AUTO/publicados.json}"
  mkdir -p "$CANAL_AUTO"
fi
if [[ $SMOKE -eq 1 ]]; then
  # amostra mínima isolada: nada toca o status.json real, a agenda real, o app ou o YouTube
  SMOKE_RUN="/tmp/canal-smoke-$(date +%Y%m%d-%H%M%S)"
  DIR="$SMOKE_RUN/_trabalho"
  mkdir -p "$DIR"
  cp "$ROOT/templates/roteiro.smoke.json" "$DIR/roteiro.json"
  export CANAL_SMOKE=1 CANAL_STATUS="$SMOKE_RUN/status-smoke.json" FABRICA_NO_PUBLICAR=1 \
         CANAL_AGENDA="$SMOKE_RUN/agenda-smoke.json" CANAL_BUSCA_N=2
  QUERY="minecraft trailer oficial"
  log "SMOKE: run isolado em $SMOKE_RUN (nada é publicado)"
fi
if [[ -z "$DIR" ]]; then
  DIR="$CANAL_AUTO/$(date +%F)/_trabalho"
fi
# 21/11/2026: Pixel Prosa = só gameplay (canal-gameplay). O caminho de trailer fica para anime/mangá/smoke.
if [[ "$CANAL" == "pixel" && $SMOKE -eq 0 && $ESTADO -eq 0 && "${CANAL_FORCAR_TRAILER:-0}" != "1" ]] \
   && grep -q '"formato": "gameplay"' "$ROOT/perfis/pixel.json" 2>/dev/null; then
  err "Pixel Prosa agora é SÓ gameplay: use  canal-gameplay [--jogo ID]  (CANAL_FORCAR_TRAILER=1 para o caminho antigo)"
  exit 2
fi
# 21/11/2026: não posta 2x no mesmo dia. Run completo e novo (sem --only/--from/--forcar) num DIR
# de HOJE só começa se canal-dia disser PENDENTE. CANAL_FORCAR_DIA=1 ignora (ex.: vídeo extra pedido pelo Vitor).
if [[ $SMOKE -eq 0 && $ESTADO -eq 0 && -z "$ONLY$FROM$FORCAR" && "${CANAL_FORCAR_DIA:-0}" != "1" ]] \
   && [[ "$DIR" == *"$(TZ=America/Sao_Paulo date +%F)"* ]] && [[ ! -f "$DIR/.etapas/pesquisar.ok" ]]; then
  set +e
  DIA_MSG="$("$ROOT/bin/canal-dia" estado --canal "$CANAL" 2>&1)"; DIA_EC=$?
  set -e
  if [[ $DIA_EC -eq 0 ]]; then
    log "$DIA_MSG — já saiu vídeo hoje neste canal; não produzo outro (CANAL_FORCAR_DIA=1 para forçar)"
    exit 0
  elif [[ $DIA_EC -eq 3 || $DIA_EC -eq 4 ]]; then
    log "$DIA_MSG — publique o pacote pronto em vez de gerar outro (CANAL_FORCAR_DIA=1 para forçar)"
    exit 0
  fi
fi
mkdir -p "$DIR/.etapas"
DIR="$(cd "$DIR" && pwd)"
export WORKDIR="$DIR" CANAL_BUSCA="$QUERY" CANAL_TRAILER_URL="$URL" FABRICA_DONE=1
cd "$DIR"
log "WORKDIR=$DIR  canal=$CANAL${IA:+  IA=$IA}"

# trava: 2 rodar.sh completos no mesmo DIR estragariam os arquivos.
# Run completo = trava exclusiva. --only = compartilhada (2 etapas diferentes podem rodar juntas) + trava da etapa.
# Limpeza de restos só acontece quando ninguém mais está usando o DIR (conseguimos a exclusiva).
exec 9>"$DIR/.etapas/.lock"
SOZINHO=0
if flock -n -x 9; then
  SOZINHO=1
elif [[ -n "$ONLY" || $ESTADO -eq 1 ]] && flock -n -s 9; then
  :
else
  err "já existe um canal-rodar usando $DIR (trava .etapas/.lock). Espere ele terminar."
  exit 3
fi
if [[ $ESTADO -eq 1 ]]; then
  "$PYTHON" "$ROOT/etapas/retomada.py" estado "$DIR"; exit 0
fi
if [[ $SOZINHO -eq 1 ]]; then
  "$PYTHON" "$ROOT/etapas/retomada.py" preparar "$DIR" || true
  [[ -n "$ONLY" ]] && flock -s 9   # rebaixa para compartilhada
fi
if [[ -n "$ONLY" ]]; then
  exec 8>"$DIR/.etapas/.lock-$ONLY"
  flock -n -x 8 || { err "a etapa $ONLY já está rodando em $DIR"; exit 3; }
fi
# disco: abaixo de 1,5 GB nem começa
AVAIL_KB=$(df -Pk "$DIR" | awk 'NR==2{print $4}')
if (( AVAIL_KB < 1500000 )); then
  err "disco livre só $((AVAIL_KB/1024)) MB — libere espaço antes de rodar"
  "$ROOT/bin/fabrica-status" fim --erro "disco cheio" >/dev/null 2>&1 || true
  exit 4
fi

ETAPAS=(pesquisar baixar cenas roteiro voz arte musica legendas montar dublar qa thumbnail agenda)
if [[ "$IA" == "local" ]]; then
  # IA local: depois da voz, 'ajustar' cronometra as falas, monta cenas e traduções
  ETAPAS=(pesquisar baixar cenas roteiro voz ajustar arte musica legendas montar dublar qa thumbnail agenda)
fi
# etapas extras: se falharem, só avisam (o Short aprovado no QA continua valendo)
declare -A OPCIONAL=([thumbnail]=1 [agenda]=1)
STATUS_BIN="$ROOT/bin/fabrica-status"
st() { "$STATUS_BIN" "$@" >/dev/null 2>&1 || true; }
# timeouts em segundos
# novas tentativas automáticas (etapas que dependem de rede ou de processo pesado)
declare -A RETRY=([pesquisar]=2 [baixar]=2 [voz]=2 [dublar]=2 [thumbnail]=1 [arte]=1 [ajustar]=1)
declare -A TO=(
  [pesquisar]=180 [baixar]=480 [cenas]=300 [roteiro]=30
  [voz]=1200 [arte]=1200 [musica]=180 [legendas]=180
  [montar]=1200 [dublar]=900 [qa]=420 [thumbnail]=420 [agenda]=60 [ajustar]=1500
)
[[ "$IA" == "local" ]] && TO[roteiro]=1500
declare -A CMD=(
  [pesquisar]="$PYTHON $ROOT/etapas/01_pesquisar.py"
  [baixar]="$ROOT/etapas/02_baixar_trailer.sh"
  [cenas]="$ROOT/etapas/03_detectar_cenas.sh"
  [roteiro]="$ROOT/etapas/04_roteiro.sh"
  [ajustar]="$PYTHON $ROOT/etapas/04b_ia_local.py ajustar"
  [voz]="$ROOT/etapas/05_voz.sh"
  [arte]="$PYTHON $ROOT/etapas/06_arte.py"
  [musica]="$PYTHON $ROOT/etapas/07_musica_sfx.py"
  [legendas]="$PYTHON $ROOT/etapas/08_legendas.py"
  [montar]="$PYTHON $ROOT/etapas/09_montar.py"
  [dublar]="$PYTHON $ROOT/etapas/10_dublar.py"
  [qa]="$PYTHON $ROOT/etapas/11_qa.py"
  [thumbnail]="$PYTHON $ROOT/etapas/12_thumbnail.py"
  [agenda]="$PYTHON $ROOT/etapas/13_agenda.py"
)

# agenda automática (13_agenda.py) é a do Pixel; nos canais de teste a rotina escolhe o tema (canal-tema)
if [[ "$CANAL" != "pixel" ]]; then
  CMD[agenda]="echo agenda automática só no perfil pixel — canal $CANAL usa a agenda da rotina"
fi

idx_of() {
  local i
  for i in "${!ETAPAS[@]}"; do
    [[ "${ETAPAS[$i]}" == "$1" ]] && { echo "$i"; return; }
  done
  return 1
}

START=0
if [[ -n "$FROM" ]]; then
  START="$(idx_of "$FROM")" || { err "etapa desconhecida: $FROM"; exit 2; }
fi
if [[ -n "$FORCAR" ]]; then
  START="$(idx_of "$FORCAR")" || { err "etapa desconhecida: $FORCAR"; exit 2; }
  # apaga os .ok a partir desta
  local_i=$START
  for ((j=START; j<${#ETAPAS[@]}; j++)); do
    rm -f "$DIR/.etapas/${ETAPAS[$j]}.ok"
  done
  log "forçando a partir de ${ETAPAS[$START]}"
fi

run_etapa() {
  local nome="$1"
  local okfile="$DIR/.etapas/${nome}.ok"
  local logfile="$DIR/.etapas/${nome}.log"
  if [[ -n "$ONLY" && "$ONLY" != "$nome" ]]; then
    return 0
  fi
  if [[ -f "$okfile" ]]; then
    log "pulada (já ok): $nome"
    st etapa "$nome" pronto "pronto!"
    return 0
  fi
  # 21/11/2026: montagem já morreu por falta de RAM com o modelo do Ollama carregado (~6 GB) — libera antes
  if [[ "$nome" == "montar" || "$nome" == "dublar" ]] && pgrep -f "/home/box/tools/ollama/bin/ollama serve" >/dev/null 2>&1; then
    log "   liberando memória: parando o Ollama antes de $nome"
    /home/box/tools/ollama/servir.sh parar >/dev/null 2>&1 || true
  fi
  log ">> etapa $nome  (timeout ${TO[$nome]}s)"
  local t0=$SECONDS
  st etapa "$nome" trabalhando
  local tent=0 maxt=$(( ${RETRY[$nome]:-0} + 1 )) ec=0
  : >"$logfile"
  while (( tent < maxt )); do
    tent=$((tent + 1))
    (( tent > 1 )) && { log "   nova tentativa $tent/$maxt de $nome em $((5 * tent))s..."; sleep $((5 * tent)); echo "=== tentativa $tent ===" >>"$logfile"; }
    set +e
    # shellcheck disable=SC2086
    run_to "${TO[$nome]}" ${CMD[$nome]} >>"$logfile" 2>&1
    ec=$?
    set -e
    [[ $ec -eq 0 ]] && break
    # roteiro faltando não adianta repetir
    [[ "$nome" == "roteiro" ]] && break
  done
  local dt=$((SECONDS - t0))
  export FABRICA_LOG="$logfile"
  "$PYTHON" - "$DIR/.etapas/${nome}.json" "$nome" "$ec" "$dt" "$tent" "$logfile" <<'PY' || true
import json, sys, datetime
out, nome, ec, dt, tent, logf = sys.argv[1:7]
try:
    tail = open(logf, encoding="utf-8", errors="replace").read().splitlines()[-12:]
except Exception:
    tail = []
json.dump({"etapa": nome, "exit": int(ec), "ok": ec == "0", "duracao_s": int(dt), "tentativas": int(tent),
           "quando": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
           "timeout": ec == "124", "log": logf, "ultimas_linhas": tail if ec != "0" else []},
          open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
PY
  if [[ $ec -eq 124 ]]; then
    err "etapa $nome estourou o timeout de ${TO[$nome]}s — ver $logfile"
    st etapa "$nome" erro "estourou o tempo (${TO[$nome]}s, ${tent} tentativa(s))"
    return 124
  elif [[ $ec -ne 0 ]]; then
    err "etapa $nome falhou (exit $ec) após ${dt}s — ver $logfile"
    tail -n 40 "$logfile" >&2 || true
    if [[ "$nome" == "roteiro" ]]; then
      st etapa "$nome" erro "esperando o roteiro.json..."
    else
      st etapa "$nome" erro "falhou (exit $ec) após ${tent} tentativa(s): $(grep -v '^\s*$' "$logfile" | tail -n 1 | cut -c1-70 | tr -d '"')"
    fi
    return $ec
  fi
  date --iso-8601=seconds >"$okfile"
  echo "duracao_s=$dt" >>"$okfile"
  "$PYTHON" "$ROOT/etapas/retomada.py" marcar "$DIR" >/dev/null 2>&1 || true
  st etapa "$nome" pronto "pronto em ${dt}s"
  log "<< $nome ok em ${dt}s"
}

# se --only, roda só ela
if [[ -n "$ONLY" ]]; then
  idx_of "$ONLY" >/dev/null || { err "etapa desconhecida: $ONLY"; exit 2; }
  set +e
  run_etapa "$ONLY"
  ec=$?
  set -e
  st fim
  exit $ec
fi

st inicio --dir "$DIR"
for ((i=START; i<${#ETAPAS[@]}; i++)); do
  nome="${ETAPAS[$i]}"
  if ! run_etapa "$nome"; then
    if [[ -n "${OPCIONAL[$nome]:-}" ]]; then
      err "etapa opcional $nome falhou — seguindo (o Short continua valendo)"
      continue
    fi
    if [[ "$nome" == "roteiro" ]]; then
      err "Pare aqui: escreva $DIR/roteiro.json (veja $ROOT/templates/roteiro.exemplo.json) e rode:"
      err "  $0 --dir $DIR --from roteiro"
    fi
    st fim --erro "parou na etapa $nome"
    exit 1
  fi
done
st fim

if [[ $SMOKE -eq 1 ]]; then
  log "SMOKE OK: todas as etapas rodaram em $SMOKE_RUN"
  ls -lh "$DIR"/short_pt-BR.mp4 "$DIR"/qa.json 2>/dev/null || true
  cp "$DIR/qa.md" "/tmp/canal-smoke-ultimo-qa.md" 2>/dev/null || true
  for f in "$DIR"/.etapas/*.json; do printf '%s ' "$(basename "$f" .json)"; "$PYTHON" -c "import json,sys;d=json.load(open(sys.argv[1]));print(('ok' if d['ok'] else 'FALHA'), str(d['duracao_s'])+'s', 'tent='+str(d['tentativas']))" "$f"; done
  # 21/11/2026: regra do Vitor — nunca apagar. O smoke fica em /tmp; canal-limpar compacta (sem perda) depois de 2 h.
  log "smoke mantido em $SMOKE_RUN (canal-limpar --executar compacta sem perda depois de 2 h)"
  exit 0
fi
log "pipeline concluído. Arquivo final (se QA passou):"
ls -lh "$DIR"/short_pt-BR.mp4 "$DIR"/qa.json 2>/dev/null || true
ls -lh "$(dirname "$DIR")"/thumb/ 2>/dev/null || true
log "Nada foi publicado. Abra o YouTube Studio no navegador para postar."
