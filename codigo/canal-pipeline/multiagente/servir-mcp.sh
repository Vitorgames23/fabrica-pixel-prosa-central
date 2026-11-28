#!/usr/bin/env bash
# Liga/para o servidor MCP HTTP da fábrica multiagente (só 127.0.0.1:8795 por padrão).
#   servir-mcp.sh [ligar|parar|status]
# Expor para a internet (túnel) SÓ com OK explícito do Vitor — ver /workspace/entrega/multiagente/PARA-O-CHATGPT.md.
P=/home/box/tools/canal-pipeline/multiagente; PORT=${MA_MCP_PORT:-8795}; PIDF=/workspace/entrega/multiagente/mcp-http.pid
mkdir -p /workspace/entrega/multiagente
case "${1:-ligar}" in
  parar) [ -f "$PIDF" ] && kill "$(cat "$PIDF")" 2>/dev/null && echo "MCP parado" || echo "não estava rodando"; exit 0 ;;
  status) if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then echo "MCP rodando (pid $(cat "$PIDF")) em http://127.0.0.1:$PORT/mcp"; else echo "MCP desligado"; exit 1; fi; exit 0 ;;
esac
if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then echo "MCP já rodando (pid $(cat "$PIDF"))"; exit 0; fi
[ -f /home/box/tools/multiagente-segredos/mcp_tokens.json ] || "$P/gerar-token-mcp"
( cd / && MA_AGENTE=grok nohup setsid "$P/mcp_server.py" http --host 127.0.0.1 --port "$PORT" >>/workspace/entrega/multiagente/mcp-http.log 2>&1 & echo $! >"$PIDF" )
for i in $(seq 1 12); do
  c=$(curl -s -o /dev/null -w '%{http_code}' -m 2 -X POST "http://127.0.0.1:$PORT/mcp" 2>/dev/null)
  [ "$c" = "401" ] && { echo "MCP ligado em http://127.0.0.1:$PORT/mcp (pid $(cat "$PIDF")) — exige Bearer"; exit 0; }
  sleep 0.5
done
echo "MCP não respondeu — ver /workspace/entrega/multiagente/mcp-http.log"; exit 1
