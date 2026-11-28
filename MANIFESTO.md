# Manifesto do que não entra no repositório

Lista do que a fábrica usa no box e **não** é versionado aqui (tamanho no box em 28/11/2026, America/Sao_Paulo). Use isto para repor os arquivos no lugar certo. Nenhum valor de segredo aparece neste arquivo.

## 1. Segredos (nunca commitar)

| Caminho ou variável no box | Papel | Secret no Actions (só o nome) |
|---|---|---|
| `/workspace/entrega/youtube-api/token_pixel.json` | OAuth do canal Pixel Prosa | `YOUTUBE_TOKEN_PIXEL` |
| `/workspace/entrega/youtube-api/token_anime.json` | OAuth do canal Vitor Games (anime) | `YOUTUBE_TOKEN_ANIME` |
| `/workspace/entrega/youtube-api/token_manga.json` | OAuth do canal Vitormax tv (mangá) | `YOUTUBE_TOKEN_MANGA` |
| `/workspace/entrega/youtube-api/client_secret.json` | Cliente OAuth da YouTube Data API | `YOUTUBE_CLIENT_SECRET` |
| variável de ambiente `NETLIFY_AUTH_TOKEN` | Deploy/admin do painel Netlify | `NETLIFY_AUTH_TOKEN` |
| `/home/box/tools/multiagente-segredos/mcp_tokens.json` | Bearer do MCP local | (gerado no box; não vai ao Actions) |
| `/home/box/.config/netlify/config.json` | Config local do CLI Netlify | (não versionar) |
| `/home/box/tools/vscodium/AppDir/.env` | Ambiente de outro app, fora da fábrica | (não versionar) |

Arquivos `*token*`, `*secret*`, `*cookie*`, `*.env`, `*.pem`, `*.key` e `fabrica-netlify.site-id` são filtrados no sync. O site id em si (`0ad9b747-5f3f-4277-be48-de9b21b07dd1`) está documentado no `SETUP.md`.

## 2. Jogos de terceiros (código-fonte não vai no repo)

O bot, o `README-PIXEL.md`, a licença copiada, o `pixel.html` / `application-pixel.js` e o `main.js` modificado do Hextris **estão** no repo. A pasta `game/` (ou, no dino, os assets e o jogo original) deve ser recarregada assim:

| id | Jogo | Repositório | Licença | Commit git original no box | Hash SHA-256 da cópia local (árvore `game/` ou equivalente) | Tamanho local |
|---|---|---|---|---|---|---|
| dino | t-rex-runner (dinossauro do Chrome) | https://github.com/wayou/t-rex-runner | BSD-3-Clause | não estava gravado (cópia sem `.git`) | `f3ca91ca6d9e7bdb8146c7e8111830b0ec6d13032d65985fdb5f12f5cb9deee1` | 137 KB, 13 arquivos |
| 2048 | 2048 | https://github.com/gabrielecirulli/2048 | MIT | não estava gravado (cópia sem `.git`) | `396c7dd80a6e5ccaaf1493c025ad65d16b265be437504c2c719efa18cda03d28` | 592 KB, 36 arquivos |
| breakout | javascript-breakout | https://github.com/jakesgordon/javascript-breakout | MIT | não estava gravado (cópia sem `.git`) | `cabc10171a325ee6dfe5768c50cdc7d9ada540d377fdbed909342bb277c6bfeb` | 10,6 MB, 72 arquivos |
| hextris | Hextris | https://github.com/Hextris/hextris | GPL-3.0 | não estava gravado (cópia sem `.git`) | `f4faa7ef9216c29a3dcc157259f86257b48a7f5101b9ea27254be1507f6f8558` | 1,5 MB, 75 arquivos |
| snake | JavaScript-Snake | https://github.com/patorjk/JavaScript-Snake | MIT | não estava gravado (cópia sem `.git`) | `886ab35aa572858631070612baa90ab91da8f9d465e16dec379fbfb5e83300d6` | 342 KB, 64 arquivos |
| pong | javascript-pong (tênis retrô) | https://github.com/jakesgordon/javascript-pong | MIT | não estava gravado (cópia sem `.git`) | `cfe46461136bce350a25050eac1505ce11089f0c3167ccf7ccfbe57bf7be0b48` | 184 KB, 38 arquivos |
| campominado | minesweeper (campo minado) | https://github.com/kubowania/minesweeper | MIT | não estava gravado (cópia sem `.git`) | `d45e1a774e2a2e7bab420226fa77f9eaacf7db13b014614e49c57e4c0fe16f86` | 11 KB, 6 arquivos |

**Como repor:** clone o repositório upstream em `gameplay/jogos/<id>/jogo/game/` (no dino, use a raiz `jogo/` para o jogo original). Depois copie por cima os arquivos nossos que estão neste repo (`bot.js`, `pixel.html`, etc.). No Hextris (GPL) o `game/js/main.js` versionado aqui já é a versão modificada (sem envio de placar a servidor externo) e precisa ir junto. Confira o hash da árvore se quiser bater com a cópia da fábrica. O commit git de origem **não ficou registrado** no box; por isso o manifesto usa o hash da cópia local.

## 3. Modelos e mídia grande

| Caminho no box | Tamanho | O que é |
|---|---|---|
| `/home/box/tools/ollama/models` | 1,8 GB | Modelos Ollama: `qwen2.5:3b` e `pixel-prosa` (Modelfile da fábrica em `codigo/canal-pipeline/ia-local/`) |
| `/home/box/tools/piper-voices/pt_BR-faber-medium.onnx` | 61 MB | Voz Piper pt-BR (config `.onnx.json` tem 4,8 KB; pode ser copiada se quiser, o peso não) |
| `/home/box/models/f5-ptbr` | 1,3 GB | Modelo F5 pt-BR |
| `/home/box/models/rembg` | 168 MB | Modelo rembg (`U2NET_HOME`) |
| `/home/box/models/sdxs-512-0.9` | 2,6 GB | Modelo SDXS (`SDXS_MODEL`) |
| `/home/box/ovenv/.../openvoice_cli/checkpoints` | 126 MB | Checkpoints OpenVoice (voz C) |
| `/workspace/entrega/voz-vitor/` | 179 MB | Amostras e trabalho da voz do Vitor. **Não copiar, não commitar.** Só o guia em texto está no repo (`codigo/voz-config/`). |
| `canal-pipeline/testes/ia_vertical_preview.jpg` | 287 KB | Preview de teste do pipeline; de fora de propósito |

Vídeos produzidos (`/workspace/entrega/canal-auto/2026-*/`, `.mp4`, áudio de trabalho) também não entram no repo.

## 4. Ferramentas binárias (instalar, não versionar)

Entre outras, no box: ffmpeg, Google Chrome, Ollama (binário em `/home/box/tools/ollama/bin`), Python 3.12/3.13, Node, fontes em `/home/box/tools/fonts` (LuckiestGuy, Montserrat — os jogos apontam para esses arquivos por symlink). Wrappers pequenos da fábrica **estão** em `codigo/ferramentas/bin/`.

## 5. Backups e lixo de trabalho (não versionar)

Arquivos `*.bak-*`, `*.anterior-*`, `__pycache__`, `*.pyc`, `*.out`. Nada disso é apagado no box; só não é enviado ao GitHub.
