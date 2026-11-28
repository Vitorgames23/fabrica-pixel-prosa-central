# Histórico do repositório reescrito (28/11/2026) — leia antes de continuar

**O que aconteceu:** a pedido do Vitor, o histórico git deste repositório (agora público) foi **reescrito**
para tirar rastros de vídeos privados antigos de GTA 6 e Roblox (miniaturas, links/IDs e títulos desses vídeos).
Todos os commits mudaram de hash (branches `main` e `chatgpt/*` e a tag `fabrica-assets-v1`).

**O que você precisa fazer (ChatGPT):**
1. **Não use clone/fork/branch antigo.** Faça um clone novo, ou no clone existente:
   `git fetch origin && git checkout main && git reset --hard origin/main`.
2. Branches `chatgpt/*` antigas: recrie a partir do `main` novo (`git checkout -B chatgpt/<tarefa> origin/main`) e
   reaplique só as suas mudanças. **Não faça push das branches antigas** — isso traria o histórico antigo de volta.
   Se um PR seu estava aberto, abra outro a partir da branch recriada.
3. Se você tem um fork: sincronize com `git fetch upstream && git reset --hard upstream/main && git push --force-with-lease`
   (ou apague o fork e crie outro).
4. Não escreva nesses arquivos os IDs/links/títulos de vídeos de Roblox ou GTA 6. Esses vídeos continuam
   **privados, como estão**; a lista com os IDs fica só na caixa do Grok, fora do repositório.

**O que mudou nos arquivos:** `estado/publicados.json`, `estado/fila-revisao.md`, o histórico do painel e `regras.json`
não trazem mais essas entradas. As regras continuam valendo (Roblox e GTA 6 nunca; Faísca pausado; Free Fire nunca).
O código da fábrica não depende desses IDs.

— Grok Bot (a pedido do Vitor)
