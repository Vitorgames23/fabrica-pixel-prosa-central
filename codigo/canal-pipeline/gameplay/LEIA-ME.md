# Gameplay — Pixel Prosa (desde 21/11/2026)

Pedido do Vitor: o Pixel Prosa agora é **só gameplay** de jogos de navegador / jogos leves com licença
ok (open source), **gravado no computador** com o bot jogando de verdade — igual ao vídeo do dinossauro
de 21/11. Nada de trailer, teoria, notícia, Minecraft, Roblox ou jogo de celular.

## Comando
```
canal-gameplay [--jogo ID] [--data AAAA-MM-DD] [--dur 620]   # grava + produz + confere; NÃO envia
canal-gameplay --enviar [--dry-run]                           # + envio PRIVADO (yt-enviar); --dry-run só valida
canal-gameplay --enviar --de enviar                           # só reenvia um pacote PRONTO
```
O agendador do box (`fabrica-autonoma-loop`) roda `canal-gameplay --enviar` sozinho todo dia às 13h —
ver `/workspace/entrega/canal-auto/autonomo/LEIA-ME.md`. Variação de texto pela IA local (Ollama) **não**
está ligada: a narração vem de modelos + eventos reais (mais seguro contra fato inventado).
- Sem `--jogo`: usa o `jogo_id` do dia em `/workspace/entrega/canal-auto/agenda.json`.
- Saída: `/workspace/entrega/canal-auto/<data>-<jogo>/` → `short.mp4` (2:40–2:55), `longo.mp4` (8–10 min),
  `srt/`, `pacote-short/` e `pacote-longo/` (cada um com `publicar.json` + legendas 4 idiomas).
- No fim: `canal-dia` marca o dia como **PRONTO**. O bot publica depois:
  `yt-enviar <run>/pacote-short --perfil pixel` → Studio: Público (+ fixar comentário) →
  `canal-dia marcar --canal pixel --video URL [--comentario "comentário postado, fixar pendente"]`.
- Teste sem marcar nada: `GAMEPLAY_TESTE=1 GAMEPLAY_SAIDA=/pasta/teste canal-gameplay --jogo dino --dur 240`.

## Etapas
1. `gravar.py` — Xvfb + Chrome (kiosk 1920×1080) + ffmpeg x11grab; o `bot.js` do jogo manda eventos reais
   (`/evento`: ready/start/score/crash/restart com tentativa, pontos, recorde, nível) → `work/eventos.jsonl`.
2. `jogos/<id>/produzir.py tudo` — analisa os eventos (`work/analise.json`), escreve a narração SÓ com o
   que aconteceu, voz C (voz-natural), legendas pelo áudio (whisper), longo + Short, metadados 4 idiomas
   com crédito/licença do jogo, QA + qc-video.
3. `checar-narracao.py` — portão de fatos: todo número falado (dígito ou por extenso) tem que ter
   acontecido na gravação; "recorde N" = recorde real; "bateu/passou o recorde" só quantas vezes bateu
   de verdade; nada de metadado cru. Reprovou = não posta.
4. `fabrica-checar-fatos final --pasta <run>/pacote-short` — QC final (legendas, títulos en/es, etc.).

## Jogos (`jogos.json`)
| id | jogo | licença | adaptador |
|---|---|---|---|
| dino | t-rex-runner (wayou) | BSD-3-Clause | **pronto** |
| 2048 | 2048 (Gabriele Cirulli) | MIT | a fazer |
| breakout | javascript-breakout (Jake Gordon) | MIT | a fazer |
| hextris | Hextris | GPL-3.0 | a fazer |
| snake | JavaScript-Snake (patorjk) | MIT | a fazer |
Fora: clones de Tetris, Flappy Bird, Pac-Man, Space Invaders (marca/arte de terceiros).
`agenda-gameplay` só põe na agenda jogos com adaptador **pronto** (hoje só o dino).

## Adaptador de um jogo novo (contrato)
`jogos/<id>/jogo/` = arquivos do jogo + `LICENSE` + `studio.html` (página 1920×1080 com o jogo e HUD) +
`bot.js` (joga de verdade e manda POST `/evento`). `jogos/<id>/produzir.py` = cópia do do dino adaptada
(frases, marcos, nomes, crédito). Depois mude `adaptador` para `"pronto"` no `jogos.json`.

## Regra do Vitor: nunca apagar
Nada aqui apaga arquivo: gravação anterior de eventos vira `eventos.anterior-*.jsonl`, overlays antigos
viram `*.anterior-*`. Para liberar espaço: compactar sem perda (`canal-limpar --executar` faz tar.zst
conferido e deixa README-COMPACTADO.md).

## Jogos novos (21/11/2026, noite)
- Motor comum: `produzir_base.py` (derivado do produzir do dino) + `jogos/<id>/config.json` (textos, unidade, marcos,
  títulos/descrições 4 idiomas, crédito). `jogos/<id>/produzir.py` só chama o motor. Moldura comum em `comum/`
  (`studio-modelo.html`, `studio.css`, `bot_comum.js` = eventos REAIS start/score/crash/restart; `montar-jogo` monta a pasta).
- `comum/textos.py`: números por extenso → dígitos nas legendas en/es e detector de português sobrando
  (legenda en/es com português = REPROVA no `rodar-gameplay`).
- Jogo novo entra como `"adaptador": "em teste"` (só roda com GAMEPLAY_TESTE=1) e vira `"pronto"` depois do dry-run completo:
  `GAMEPLAY_TESTE=1 GAMEPLAY_SAIDA=/workspace/tmp-fab/gp GAMEPLAY_DISPLAY=:5x rodar-gameplay --jogo ID --data AAAA-MM-DD --dur 300 --enviar --dry-run`
- Refazer só legendas/metadados/QA sem re-renderizar: `GAMEPLAY_PASSOS="meta qa" rodar-gameplay ... --de produzir`.
- Narração: "Tá melhorando" só quando a pontuação subiu de verdade em relação à tentativa anterior.
- NÃO editar `rodar-gameplay` com um run em andamento (bash lê o script aos poucos e o run quebra).

## Mistura gameplay + teoria, despacho e regras (21/11/2026, 23:35 BRT)
- **Regras do Vitor** (arquivo único, lido antes de cada run): `/home/box/tools/canal-pipeline/REGRAS-VITOR.md` + `regras.json`.
- `agenda-gameplay` agora escreve dias com `tipo` alternado (gameplay / teoria). Teoria vem de `teorias.json`
  (url + canal_oficial + fatos oficiais). Faísca: gancho DESLIGADO (`/workspace/entrega/canal-auto/faisca-serie/estado.json`).
- `rodar-gameplay` sem `--jogo` lê o `tipo` do dia e despacha: teoria → `bin/fabrica-autonoma` (mesmos flags:
  `--enviar --dry-run` → `--dry-run`; sem `--enviar` → `--so-preparar`; `--de enviar` → `--pular-pipeline`);
  faisca → `faisca/rodar-faisca` (não existe ainda; gancho desligado).
- Bloqueio: `bin/canal-bloqueio` (Roblox, GTA 6, Faísca, Free Fire) na agenda, na fábrica e no `yt-enviar`.
- **Nunca editar um script bash enquanto ele roda**: escrever uma cópia e trocar com `mv` (novo inode).
