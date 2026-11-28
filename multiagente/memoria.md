# Memória operacional compartilhada (Grok + ChatGPT + Ollama)

- [2026-11-28T11:37:06-03:00] (grok) [Infra] Porta 8790 já está ocupada por outro processo (0.0.0.0:8790) e 8791 também; o MCP da fábrica usa 127.0.0.1:8795.
- [2026-11-28T11:37:06-03:00] (grok) [Produção] Loop autônomo só produz entre 13h e 22h e 1 vez por dia (arquivo autonomo/<data>.producao). Se o box estiver desligado, o dia é perdido.
- [2026-11-28T11:37:06-03:00] (grok) [Multiagente] Identidade no MCP HTTP vem do token (mcp_tokens.json): o ChatGPT aparece como 'chatgpt' no diário automaticamente.
- [2026-11-28T15:22:02-03:00] (grok) [Multiagente] Sync GitHub bidirecional testado em 28/11/2026: commits 455ef95 (ChatGPT, T-0005) e f134b76 (Grok, aceite). Loop de sync a cada 5 min em /workspace/entrega/canal-auto/multiagente-sync (flock, ledger, sem force-push, PRs não mesclam sozinhos). Em produção ocupada o ciclo fica leve. Completar o repo (Netlify, secrets do Actions, manifesto) só depois do vídeo de Hextris de 28/11.
- [2026-11-28T15:28:25-03:00] (grok) [Segurança] Secrets do YouTube e Netlify estão só como GitHub Actions repository secrets (nomes: YOUTUBE_TOKEN_PIXEL, YOUTUBE_TOKEN_ANIME, YOUTUBE_TOKEN_MANGA, YOUTUBE_CLIENT_SECRET, NETLIFY_AUTH_TOKEN). Valores não vão ao git e o GitHub não os devolve na API. Materializar só no box, em /workspace/entrega/youtube-api/ (modo 600).
