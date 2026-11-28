# multiagente/ — camada compartilhada Grok + ChatGPT + Ollama (28/11/2026)

Não substitui nada da fábrica. Só acrescenta:
- `dados/tarefas.json` — quadro (id, estado, dono, trava_ate, para, histórico). `dados/log.jsonl` — diário append-only.
  `dados/memoria.md` — memória operacional. `dados/CHANGELOG.md`. Tudo com trava (flock) e filtro de segredos.
- `agente` (também `bin/agente-ma`) — CLI. `agente --help`.
- `ollama_agente.py` — Ollama como agente (`agente ollama-perguntar`, `agente ollama-ciclo`).
- `mcp_server.py` — servidor MCP (stdio e HTTP 127.0.0.1:8795 com Bearer). `servir-mcp.sh ligar|parar|status`.
  Tokens por agente: `/home/box/tools/multiagente-segredos/mcp_tokens.json` (600). `gerar-token-mcp [--trocar chatgpt]`.
- `sincronizar-github` — espelho no repo privado + caixa de entrada do ChatGPT. `testes/testar_mcp.py stdio|http`.
- `PROTOCOLO.md` — como as IAs trabalham juntas. `PARA-O-CHATGPT.md` — documento para o Vitor mandar ao ChatGPT.
Venv do MCP: `/home/box/tools/multiagente-venv` (SDK oficial `mcp`).
