# Orquestra da Fábrica — 8 IAs próprias

A Fábrica do Pixel Prosa tem **8 robôs**, cada um com uma inteligência artificial própria e um briefing só dele em `/home/box/tools/canal-pipeline/agentes/<etapa>.md`. Quem coordena é **este documento**, seguido pelo orquestrador da rotina diária (o agente principal no chat do Vitor). Os robôs não falam entre si e **não falam com outros bots** (Mestre, Cortes, etc.).

Painel: `/workspace/fabrica/servir.sh` → http://127.0.0.1:8765/  
Status: `/workspace/entrega/canal-auto/status.json` (escrito por `bin/fabrica-status`)  
Run do dia: `/workspace/entrega/canal-auto/<data>/`  
Trabalho: `/workspace/entrega/canal-auto/<data>/_trabalho` (`$WORKDIR`)

Nada aqui publica sozinho no YouTube. Sem engajamento falso. Sem pirataria. Sem mexer em `/workspace/faisca-pesca*`, no save do Godot, ou nos arquivos de `/workspace/entrega/voz-vitor` (só o Eco chama `gerar.sh`).

## Os 8 agentes

| Ordem | Mesa | Arquivo do briefing | Persona | Função |
|---|---|---|---|---|
| 1 | Pauta | `pauta.md` | **Farelo** | Escolhe tema + trailer oficial do dia |
| 2 | Cenas (turno 1) | `cenas.md` | **Lente** | Baixa o trailer e detecta cortes |
| 3 | Roteiro | `roteiro.md` | **Tinta** | Escreve o roteiro (fato vs teoria, abertura honesta) |
| 4 | Narração | `narracao.md` | **Eco** | Gera a voz C em pt-BR |
| 4b | Cenas (turno 2) | `cenas.md` | **Lente** | Põe FRAMES OFICIAIS/imagens reais nas cenas (nunca arte de IA; pode ir **em paralelo** com o Eco) |
| 5 | Montagem | `montagem.md` | **Tesoura** | Trilha, legendas, Short, dublagens |
| 6 | Shorts | `shorts.md` | **Selo** | QA + pacote `publicar.json` |
| 7 | Thumbnail | `thumbnail.md` | **Pincel** | Thumb 1280×720 e capa 1080×1920 |
| 8 | Agenda | `agenda.md` | **Ronda** | Próximos 7 dias às 15:00 BRT |

A ordem das **mesas** no escritório é Pauta, Roteiro, Narração, Cenas, Montagem, Shorts, Thumbnail, Agenda. A ordem de **execução** coloca a Lente em dois turnos porque o Tinta precisa de `trailer/cenas.json` e o Eco não precisa esperar a arte.

Pipeline real (`canal-rodar`): `pesquisar → baixar → cenas → roteiro → voz → arte → musica → legendas → montar → dublar → qa → thumbnail → agenda`. Mapa para as mesas: ver `bin/fabrica-status` (`MAPA`).

## Como rodar cada um como subagente separado

Para **cada** etapa (e para cada turno da Lente):

1. O orquestrador abre um subagente de IA **novo**, só para aquela mesa.
2. A instrução do subagente é: *leia e siga somente* `/home/box/tools/canal-pipeline/agentes/<etapa>.md`. Inclua também o caminho do run (`/workspace/entrega/canal-auto/<data>/`), o `$WORKDIR`, e este lembrete de limites (Faísca, outros bots, voz-vitor, não publicar).
3. Não junte duas mesas no mesmo subagente. Não entregue o briefing do Tinta para o Eco “já aproveitar”.
4. O subagente atualiza o painel no começo (`fabrica-status etapa … trabalhando`) para o robô **animar**, trabalha, faz o checklist dele, tenta **uma** alternativa se falhar, e entrega.
5. O orquestrador só dispara o próximo quando existe `<etapa>.done.json` com `"estado": "pronto"` (ou trata o erro e decide se retenta / para). Exceção: Lente turno 1 pode deixar o `cenas.done.json` parcial; o Tinta pode começar quando `trailer/cenas.json` existir. Eco e Lente turno 2 podem correr juntos depois do roteiro pronto.
6. Thumbnail e Agenda são opcionais no `rodar.sh` (falha não invalida o Short já aprovado pelo Selo), mas ainda assim rodam em subagentes próprios.

Comando-esqueleto (o subagente detalha no briefing dele):

```bash
source /home/box/tools/ativar.sh
export WORKDIR=/workspace/entrega/canal-auto/<data>/_trabalho
mkdir -p "$WORKDIR"
# no arranque do dia, uma vez:
/home/box/tools/canal-pipeline/bin/fabrica-status inicio --dir "$WORKDIR"
```

Nomes de etapa aceitos pelo `fabrica-status`: `pesquisar`, `baixar`, `cenas`, `roteiro`, `voz`, `arte`, `musica`, `legendas`, `montar`, `dublar`, `qa`, `thumbnail`, `agenda`. Não use o id da mesa (`pauta`, `narracao`…) como nome da etapa — o helper não anima.

## Handoff padronizado

Todo agente, no fim, faz duas coisas:

1. Escreve `/workspace/entrega/canal-auto/<data>/<etapa>.done.json` no **run** (não dentro de `_trabalho`, para o painel servir o arquivo). `<etapa>` é o id da mesa: `pauta`, `roteiro`, `narracao`, `cenas`, `montagem`, `shorts`, `thumbnail`, `agenda`.

Campos:

```json
{
  "etapa": "pauta",
  "agente": "Farelo",
  "quando": "2026-11-15T14:52:00-03:00",
  "estado": "pronto",
  "resumo": "parágrafo curto do que foi feito",
  "nota": "uma linha para o balão do robô, até ~60 caracteres",
  "qualidade": ["item do checklist que passou"],
  "avisos": [],
  "saidas": ["arquivos gerados"]
}
```

2. Atualiza `/home/box/tools/canal-pipeline/bin/fabrica-status etapa <nome_pipeline> pronto "nota"` (ou `erro "motivo"`). No encerramento do dia, o orquestrador chama `fabrica-status fim` (ou `fim --erro "msg"`).

O campo `nota` é o que o painel mostra no balão / linha do robô quando a mesa está pronta. Se não houver `done.json`, o painel usa a `mensagem` do `status.json` ou o texto de espera da persona.

## Como o painel reflete cada um

- Cada mesa mostra o **nome da persona**, um selo **IA própria**, a barra de progresso e a última nota (`nota` do `done.json`, mensagem de trabalho, ou texto ocioso).
- `fabrica-status etapa … trabalhando` acende a mesa, anima o sprite e posiciona o Vitor no corredor.
- Subetapas somam na mesma mesa (Cenas = baixar + cenas + arte; Montagem = musica + legendas + montar + dublar). A mesa só fica verde em 100% quando todas as subetapas estão prontas.
- O painel lê `status.json` e `agenda.json` a cada 3 s, e tenta ler `/canal-auto/<data>/<etapa>.done.json`.
- Demo (sem gravar arquivo): http://127.0.0.1:8765/?demo=1
- Ligar / parar: `/workspace/fabrica/servir.sh` e `servir.sh parar`.

## Regras que o orquestrador não esquece

- Temas: teorias de trailer, Minecraft, Roblox, jogos de celular. **Tudo menos Faísca** (e nada de Free Fire).
- Sem o mesmo jogo em dias seguidos.
- Abertura honesta em todo Short novo, com a voz C, legendas e dublagens pt-PT / en / es.
- Trailer oficial só como recorte visual: 3–5 s cada, ≤ 40% do vídeo, sem áudio do trailer, crédito + link.
- O Tinta marca teoria vs fato.
- Sem pirataria. Sem engajamento falso. Postagem no Studio é depois do Selo aprovar, pelo orquestrador/navegador, não pelo robô.
- Disco: não baixar modelo novo nem trailer gigante. `canal-checar` precisa continuar passando.

## Atualização 15/11/2026 — robustez, smoke, painel

- **Antes da rotina**: `canal-checar` (precisa 0 falhas) e, se der tempo, `canal-rodar --smoke` (~3 min, tudo numa amostra de 16 s em `/tmp`, status/agenda separados, nada publicado; `--manter` guarda a pasta).
- `canal-rodar` agora: trava (`.etapas/.lock`) contra 2 runs no mesmo DIR; recusa começar com < 1,5 GB livres; **tenta de novo sozinho** `pesquisar`/`baixar`/`voz`/`dublar` (2×) e `arte`/`thumbnail` (1×); grava `.etapas/NOME.json` (exit, duração, tentativas, timeout, últimas linhas do log em caso de erro).
- **Notas no `<mesa>.done.json`**: o `canal-rodar` exporta `FABRICA_DONE=1`, e o `fabrica-status` escreve/atualiza `<run>/<mesa>.done.json` a cada subetapa (campo `pipeline`, `estado`, e no erro `erro.motivo` + `ultimas_linhas` + caminho do log). O robô (subagente) continua dono do `resumo`/`qualidade` e pode sobrescrever o arquivo. **Atenção:** o `estado` só vira `"pronto"` quando todas as subetapas da mesa estão prontas (Cenas = baixar+cenas+arte; Montagem = musica+legendas+montar+dublar).
- **Painel/app**: `status.json` ganhou `eventos` (linha do tempo do dia) e `erro` por mesa (robô fica vermelho). Depois de postar, registre: `fabrica-status publicado short|longo URL "título" --thumb arquivo.jpg` → histórico dos 7 últimos e “último vídeo longo”.
- **Netlify**: o deploy do app a cada etapa esgotou os créditos da conta em 15/11 (“Account credit usage exceeded”). Agora o `fabrica-publicar` só faz deploy no `fim` do run e ao registrar um `publicado` (máx. 1 a cada 6 h, exceto publicado) e pausa 24 h se a API disser que os créditos acabaram. O painel local (`/workspace/fabrica`) continua ao vivo a cada 3 s.
- Voz: padrão `VOZ_MODO=natural` (ver `narracao.md`); `VOZ_MODO=classico` volta ao `gerar.sh`.

## Autoanálise 15/11/2026 — regras novas (baixo risco)

- **Antes de afirmar status** (fábrica “em construção”, app no ar, créditos, “já está pronto”): abra o arquivo real (`status.json`, `/workspace/fabrica/index.html`, `/workspace/fabrica-app/.deploy-bloqueado`, pasta do dia). Não fale de memória.
- **Antes de entregar/postar um vídeo**: rode `qc-video ARQUIVO` e **olhe** a `folha_contato.jpg`. O QA antigo só via duração/volume e deixou passar tela de erro, cursor e tabuleiro cortado no 2048 v1. `11_qa.py` não chama o qc-video ainda (rotina das 15h intacta); o orquestrador/Selo roda na mão.
- **Gancho nos primeiros 3 s**: a primeira frase falada é o assunto (pergunta ou achado), não uma introdução genérica. O selo “feito por IA” pode estar na tela, mas não come o gancho. Fechar teoria com “é só teoria” + “qual é a sua?”.
- **Título específico > vago**. No próprio canal, o mesmo episódio de Minecraft: “Building the Future…” teve 4 views; “Iron Pickaxe and a Giant Mine (Narrated)” teve 122. Número concreto, palavra em CAPS, “(teoria)” quando for palpite.
- **Short 28–55 s** é a faixa que puxa o canal. Vídeo longo só com recorte Short. Sem Faísca (pedido do Vitor), mesmo o Short da Faísca tendo ido bem. Sem mexer nos vídeos antigos com a voz real do Vitor.


## Atualização GRANDE 15/11/2026 (noite) — 3 canais, IA local, API do YouTube

### Fluxo novo da rotina (Pixel 15h; Anime 17h e Mangá 19h a partir de 22/11)
1. `canal-checar` (0 falhas). Tema: `canal-tema "<tema>" [--canal ID]` → se FALHA, escolha outro.
2. `canal-rodar [--canal pixel|anime|manga]` (padrão pixel = igual a antes). Se cair no meio, **rode de novo o mesmo comando**: a retomada limpa restos `.tmp`, mata órfãos, confere as saídas de cada `.ok` e refaz só o que falta (`canal-rodar --estado --dir DIR` mostra tudo).
3. Selo: QA já inclui o **qc-video** (olhe `_trabalho/short_pt-BR_qc/folha_contato.jpg`). Pacote: `canal-pacote gerar <run>` (completa o que falta) → `canal-pacote validar <run>` (0 falhas).
4. **Envio pela API**: `yt-enviar <run> [--perfil ID]` → sobe **PRIVADO** com título/descrição/tags/localizações pt-PT/en/es, legendas `.srt` e thumb; grava `youtube.video_id` no `publicar.json` e registra `estado: enviado_privado` em `publicados.json`. (`--dry-run` mostra sem enviar.)
5. **Navegador (barato)**: no Studio só **trocar para Público**, **adicionar as dublagens** (pt-PT/en/es — não existe API) e **fixar o comentário**. Depois: `fabrica-status publicado short URL "título" --video-id ID` (estado público) → dispara o `ia-local-aprender` em 2º plano.
6. Números: `yt-metricas` (só leitura, 1 unidade de cota) atualiza views/likes/comentários no `publicados.json`; `canal-relatorio` resume os 3 canais.

### Perfis (`perfis/*.json`, `canal-perfil`)
| perfil | canal | saída | duração QA | tamanho alvo/máx | selo |
|---|---|---|---|---|---|
| pixel | Pixel Prosa | `/workspace/entrega/canal-auto` | 160–175,5 s | 70/80 MB | FEITO POR IA · BOT DO PIXEL PROSA |
| anime | Vitor Games (teste) | `/workspace/entrega/canal-anime` | 100–150 s | 60/75 MB | FEITO POR IA · REVIEW COM BOT |
| manga | Vitormax tv (teste) | `/workspace/entrega/canal-manga` | 100–150 s | 60/75 MB | FEITO POR IA · RESUMO COM BOT |
Briefings extras: `canal-anime.md`, `canal-manga.md` (valem para todos os robôs quando o perfil for anime/mangá). Anime/mangá nunca disparam o app/Netlify; a agenda automática (13_agenda) é só do Pixel.

### IA local (Farelo/Tinta sem o Grok Bot)
- `IA=local canal-rodar …` → se não houver `roteiro.json`, a IA local (Ollama, modelo `pixel-prosa` = qwen2.5:3b + `ia-local/MANUAL.md`) escreve o roteiro em blocos (abertura honesta e avisos são **fixos**, não dependem do modelo); depois da voz, a etapa `ajustar` cronometra as falas (faster-whisper), monta cenas (trailer ≤ limite do perfil + artes IA), traduz pt-PT/en/es e escreve títulos/descrições.
- Entradas opcionais do orquestrador: `escolha.json` (tema/url/crédito) e `fatos.txt` (fatos confirmados). Sem fatos, usa a descrição do trailer oficial.
- **Qualidade**: o 3b é fraco (frases de redação, às vezes inventa detalhe). Use IA=local como **plano B** (sem Grok Bot / limite estourado) e revise o roteiro antes da voz quando der.
- `ia-local roteiro|pauta|titulo|traduzir|perguntar` na mão; `ia-local-aprender` anota lições datadas (nunca muda as regras fixas).

## Atualização 21/11/2026 — rotina nova
0. **Sempre primeiro:** `canal-dia estado --canal <pixel|anime|manga>`. 0 FEITO = não faz nada · 4 ENVIADO
   PRIVADO (o box já produziu e subiu) = só trocar para Público no Studio + `canal-dia marcar` · 3 PRONTO =
   enviar o pacote · 1 PENDENTE = produzir.
1. Pixel: `canal-gameplay --enviar` (só gameplay; ver `gameplay/LEIA-ME.md`). Anime/mangá: fluxo antigo.
2. Antes de postar qualquer coisa: `fabrica-checar-fatos final --pasta <pasta>` (reprovou = não posta hoje).
3. Depois de publicar: `canal-dia marcar --canal C --video URL [--comentario "comentário postado, fixar pendente"]` + linha no historico.md.
4. Nunca apagar arquivo (Vitor). Liberar espaço = compactar sem perda.
