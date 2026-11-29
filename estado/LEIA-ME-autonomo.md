# Fábrica — recuperação + controle do dia (atualizado 21/11/2026)

> O texto antigo (fábrica autônoma de 16–20/11, trailers) está em `LEIA-ME.md.bak-20261121`.
> Os envios privados daquela semana (GTA 6 e Roblox) ficam **como estão**
> (privados, não apagados) — pedido do Vitor.

## REGRAS DO VITOR (arquivo único, lido antes de cada run)
`/home/box/tools/canal-pipeline/REGRAS-VITOR.md` + `regras.json` (máquina). Mudou regra → edite lá (com backup).

## Pixel Prosa = MISTURA gameplay + teoria (21/11/2026 23:22)
- A agenda (`gameplay/agenda-gameplay` → `agenda.json`) **alterna** `tipo`: gameplay / teoria / gameplay / teoria ...
  Sem repetir jogo/tema em dias seguidos; jogo de gameplay não repete na semana. Temas de teoria em
  `gameplay/teorias.json` (trailer de canal OFICIAL: `url` + `canal_oficial` + `fatos` do site/comunicado oficial).
- **Despacho**: o loop chama sempre `rodar-gameplay --enviar --data D`; ele lê o `tipo` do dia:
  gameplay → caminho de gameplay; **teoria → `fabrica-autonoma`** (fatos oficiais → trailer oficial → roteiro IA
  local → checagem de fatos → voz C → montagem → regras fixas + bloqueio → qc-video → QC final → envio PRIVADO);
  faisca → `gameplay/faisca/rodar-faisca` (gancho **DESLIGADO**, "aguardando nova versão": `faisca-serie/estado.json`).
- `canal-dia estado` funciona para os dois (procura `<data>*/publicar.json`: teoria em `<data>/`, gameplay em `<data>-<jogo>/`).
- **Bloqueio** (Roblox, GTA 6, Faísca, Free Fire): `canal-bloqueio`, na escolha do tema (agenda + fábrica) e no
  `yt-enviar` (recusa o envio se aparecer em título/descrição/roteiro/narração/legendas).
- Teste sem enviar nem marcar o dia: `GAMEPLAY_SAIDA=/pasta/teste` (com uma cópia do agenda.json) +
  `rodar-gameplay --enviar --dry-run --data D` (teoria usa `FABRICA_SAIDA` = a mesma pasta).
- Detalhes do gameplay: `/home/box/tools/canal-pipeline/gameplay/LEIA-ME.md`.

## Fábrica 100% no box, sem o Grok Bot
- **Agendador:** `fabrica-autonoma-loop` (pid `loop.pid`, log `loop.log`). Não existe cron nem systemd de
  usuário nesta máquina (é um contêiner com `tini`), então é um loop com `nohup setsid`, religado por
  `fabrica-iniciar` (chamado no topo do `~/.bashrc` e no `~/.profile`: qualquer shell/terminal que abrir no
  box religa o loop se ele tiver morrido).
- **Todo dia, a partir das 13h** (ou assim que o box acordar, até 22h), se o Pixel de hoje está PENDENTE:
  `rodar-gameplay --enviar` (despacha: dia de teoria → fábrica de teoria; dia de gameplay →) jogo da agenda (licença ok) → grava o bot jogando (Xvfb + Chrome headless) →
  narração por modelos a partir dos eventos reais + portão de fatos → voz C → legendas pt-BR/pt-PT/en/es
  (traduções por tabela) → Short 2:40–2:55 + longo → qc-video + QC final → **envio PRIVADO pela API**
  (`yt-enviar`; a API força privado enquanto o app não é auditado). 1 produção por dia (`<data>.producao`).
- Pacote PRONTO que não subiu (ex.: **token expirado**) → tenta só o envio de novo, 1x por hora. Token
  expirado aparece em `fila-revisao.md` como **TOKEN EXPIRADO** com o comando para o Vitor reautorizar
  (o app OAuth está em **Produção** desde 21/11/2026 e o token do pixel foi reautorizado às 21:52 BRT: ele **não expira mais a
  cada 7 dias** — só se for revogado, se a senha da conta Google mudar ou se ficar 6 meses sem uso. A detecção de TOKEN EXPIRADO continua ligada).
- **Limite real:** o loop só roda enquanto o box está ligado. O box é ligado quando algum agente/Vitor usa
  o computador; se ele ficar desligado o dia todo, o vídeo daquele dia não sai (no dia em que acordar,
  produz o do dia). Ver “o que ainda precisa do bot/Vitor” abaixo.
- Parar: `fabrica-autonoma --desligar` (cria `DESLIGADO`). Religar: renomear `DESLIGADO` e `fabrica-iniciar -v`.

## Único passo da rotina das 15h do bot (quando tiver cota)
```
canal-dia estado --canal pixel
```
- **4 = ENVIADO PRIVADO** → abrir o link do Studio que o comando mostra → Visibilidade **Público** → Salvar
  → fixar comentário se der → `canal-dia marcar --canal pixel --video URL [--comentario "comentário postado, fixar pendente"]`
  → linha no `historico.md`. **Não gerar outro vídeo.**
- 5 = o GitHub está cuidando deste dia (Pixel, a partir de 30/11/2026): **não gerar outro vídeo**.
  Se a mensagem for "canal ativo" ou "produzindo": não fazer nada (o GitHub publica sozinho se passar no QC).
  Se for `enviado_privado` (passou no QC, falhou só a troca para público): pode tornar público no Studio e `canal-dia marcar`.
  Se for `reprovado_privado`: **não publicar** — avisar o Grok/Vitor.
- 3 = PRONTO (não subiu) → `canal-gameplay --enviar --de enviar` (ou yt-enviar no pacote) e depois o passo acima.
- 1 = PENDENTE (box não produziu) → `canal-gameplay --enviar` e depois o passo acima.
  A partir de 30/11, exit 1 no Pixel depois das 14:45 significa que o GitHub não fez (falhou ou delegou teoria) e o box/rotina pode produzir.
  No dia 29/11 (teoria Pokémon) o exit deve ser 1/3/4 (box), como antes.
- 0 = FEITO (também quando o GitHub já deixou público) → nada.

## O que ainda precisa do bot ou do Vitor
- **Trocar para Público** (Studio no navegador) — a API não deixa enquanto o app não for auditado.
- **Reautorizar o token** só se aparecer TOKEN EXPIRADO na fila (revogado / senha trocada / 6 meses sem uso — não é mais a cada 7 dias, o app está em Produção) (Vitor): `/home/box/tools/yt-api-venv/bin/python /home/box/tools/yt-api/autorizar.py pixel`.
- Box ligado: se ninguém abrir o computador no dia, nada roda.
- Vitor Games / Vitormax tv: desde 28/11/2026 o box também PRODUZ e ENVIA PRIVADO sozinho (ver abaixo). O bot só troca para Público.

## Não postar 2x
`canal-dia estado --canal pixel|anime|manga` → 0 FEITO (historico.md "publicado" ou `.feito/<data>.json`),
3 PRONTO (pacote validado esperando envio), 1 PENDENTE. As rotinas (Pixel 15h, anime 17h, mangá 19h)
**começam por isso**: FEITO = não produz; PRONTO = só publica o pacote. Depois de publicar:
`canal-dia marcar --canal C --video URL [--comentario "comentário postado, fixar pendente"]`
(e a linha no historico.md como antes). `canal-rodar` também recusa run novo no dia já FEITO
(`CANAL_FORCAR_DIA=1` para vídeo extra pedido pelo Vitor).

## QC final antes de postar
`fabrica-checar-fatos final --pasta <pasta>` — narração/legenda finais × fatos, metadado lido em voz
alta, legenda sincronizada com o áudio final, títulos en/es traduzidos, descrições sem português no
lugar de en/es, imagens só oficiais/reais. Grave ou leves demais → exit 2 = **não posta nesse dia**.

## Canais de teste (Vitor Games / Vitormax tv) — AUTOMÁTICO desde 28/11/2026
- `fabrica-autonoma-loop` chama `fabrica-canal --canal anime` (a partir das 14h) e `--canal manga` (a partir das 16h), em sequência
  depois do Pixel. Até 2 tentativas por canal/dia (30 min entre elas; a 2ª usa `--novo-tema`). PRONTO sem envio → reenvia 1x/hora.
- TRAVA (28/11): `bin/canal-trava --canal C --testar` (exit 1 = ocupado) e `--segurar -- CMD`; o loop só produz se canal-dia=1/3 e a trava/pasta estiverem livres. Rotinas do bot devem testar antes de produzir.
- Logs: `/workspace/entrega/canal-<anime|manga>/autonomo/<data>.log` e `fila-revisao.md` (TOKEN EXPIRADO aparece lá).
- Teste sem enviar: `fabrica-canal --canal anime --data AAAA-MM-DD --dry-run` (usa uma data futura e já adianta o dia).
- Passos antigos pelo Studio (abaixo) valem só para TROCAR PARA PÚBLICO e fixar comentário.
- O YouTube barra rajadas do yt-dlp ("Sign in to confirm you're not a bot"): a coleta usa o cliente web_safari para metadados e
  o download espera/tenta de novo (até 5x). Nunca usar cookies do navegador.
- Envio pelo **YouTube Studio no navegador** (não pela API).
- O YouTube pode pedir **confirmação de identidade** na hora de enviar → só o Vitor faz. Deixar a tela
  aberta no desktop do box, avisar e esperar. Não é falha do vídeo.
- **Fixar comentário** exige a verificação de recursos avançados (uma vez por conta). Até lá: postar o
  comentário e registrar `comentário postado, fixar pendente` — **não tratar como erro**.
