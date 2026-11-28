# REGRAS DO VITOR — fábrica do Pixel Prosa (e canais de teste)

> Arquivo ÚNICO de regras. A fábrica lê isto (e a versão de máquina `regras.json`, ao lado) antes de
> CADA run: `fabrica-autonoma-loop` → `rodar-gameplay` (despacho) → gameplay **ou** teoria
> (`fabrica-autonoma`), e a IA local recebe o resumo `para_ia_local` em todo prompt.
> Atualizado: 28/11/2026 (Tudo original nos canais de teste). Mudou regra? Edite AQUI e no `regras.json` (guarde backup `.bak-<data>`).
> Segredos: este arquivo só tem CAMINHOS de token, nunca o conteúdo. Nunca imprimir tokens/segredos.

## 1. O que o Pixel Prosa posta
- **Mistura gameplay + teoria, alternando** (gameplay / teoria / gameplay / teoria ...), 1 vídeo por dia, 15:00 BRT.
  - **Gameplay**: jogos de navegador/leves com licença livre conferida (`gameplay/jogos.json`), o bot joga DE VERDADE
    no box; narração só com estatística real (eventos).
  - **Teoria**: trailers/notícias OFICIAIS em alta (`gameplay/teorias.json`, com `url` + `canal_oficial`).
- **Sem repetir em dias seguidos** (nem jogo, nem tema de teoria); jogo de gameplay não repete na mesma semana.
- Agenda: `gameplay/agenda-gameplay` → `/workspace/entrega/canal-auto/agenda.json` (campo `tipo`: gameplay | teoria | faisca).

## 2. Lista de bloqueio (tema E QC final; o envio é recusado se aparecer em título/roteiro/narração/legenda/tags)
- **Roblox** — nunca.
- **GTA 6 / GTA VI / Grand Theft Auto VI** — nunca.
- **Faísca** (e Free Fire / voz do Vitor) — bloqueado. **Gancho da série do Faísca: DESLIGADO — "aguardando nova versão"**
  (`/workspace/entrega/canal-auto/faisca-serie/estado.json`). Quando o Vitor ligar: gameplay LONGO (8–10+ min) da
  versão MAIS NOVA existente (sem editar/rebuildar código), Parte 1, 2, 3... continuando do save PRÓPRIO da série
  (XDG_DATA_HOME isolado) até zerar; zerou → Faísca volta ao bloqueio sozinho.
- Os vídeos privados antigos de GTA 6 e Roblox **ficam privados, como estão** (não apagar).
- Aplicação: `bin/canal-bloqueio` (lê `regras.json`), chamado na escolha do tema (agenda + fábrica) e no
  `yt-enviar` (todo envio do perfil pixel, até com --ignorar-validacao).

## 3. Fatos
- Só fatos de **fonte oficial** (canal/site/comunicado oficial). Checagem: `fabrica-checar-fatos checar` + **`final`**.
- O que não está confirmado vira **teoria** e é dito como teoria ("é teoria minha").
- Erro demais na checagem (grave ou leves acima do limite) = **não posta nesse dia**.

## 4. Imagens e trechos
- Só imagens e vídeos **reais e oficiais** (trailer do canal oficial; gameplay gravado pelo bot) com **crédito e link**.
- **Nunca imagem gerada por IA.**
- **Pixel Prosa**: clipes curtos do trailer oficial (3–5 s, ≤ 40%), transformados, **sem áudio original**.
- **Vitor Games (anime) e Vitormax tv (mangá)**, pedido “Tudo original” (28/11/2026): mostrar o **material oficial inteiro**, sem recorte nem zoom, no maior tamanho que couber no Short (1:30–2:30).
  - Anime: trailer/PV **oficial** do estúdio/distribuidora (canal oficial no YouTube), com o **áudio original** duckado sob a narração (mais alto nos intervalos da fala). Se o trailer for mais longo que 2:30, entra o máximo que couber no Short. **Nunca episódio completo.**
  - Mangá: capas, artes promocionais e prévias oficiais gratuitas **inteiras**, sem recorte nem zoom. **Nunca capítulo completo**, nunca scan/site pirata.

## 5. Narração e formato
- **Abertura honesta**: dizer que é um bot/IA cuidando do canal + aviso de que pode atrasar pelo **limite de uso do bot** —
  **falado** no começo **e escrito na descrição**.
- Depois da abertura, **só falas do jogo/da teoria** (nada de metadado, enrolação ou "inscreva-se" no meio).
- Voz: **voz C** aprovada pelo Vitor. Nunca usar nem mexer em vídeos/arquivos com a **voz do Vitor**.
- **Shorts ~2:50** (2:40–2:55). Gameplay pode ter também o longo 8–10 min.

## 6. Arquivos, código e contas
- **Nunca apagar arquivos.** Falta espaço → compactar sem perder dados. Trocar arquivo → guardar `.bak-<data>`.
- **Faísca**: não editar código (`/workspace/faisca-pesca*`), **nunca tocar no save do Godot do Vitor**
  (`~/.local/share/godot/app_userdata/Faísca Pesca/faisca_pesca_save.json`).
- **Sem pirataria**, **sem engajamento falso** (nada de comprar/forjar views, likes, comentários).
- **Não falar com outros bots.**
- **Nunca imprimir tokens/segredos.** A IA local NÃO lê arquivos de token.

## 7. Envio e publicação
- Envio **PRIVADO pela YouTube API** (`bin/yt-enviar`); o **bot troca para Público às 15h** no Studio
  (`canal-dia estado --canal pixel` → `canal-dia marcar ...`).
- App OAuth em **Produção** (21/11/2026): token **não expira mais a cada 7 dias** (só se revogado, senha trocada ou
  6 meses sem uso). `TOKEN EXPIRADO` na fila continua sendo detectado.
- Tokens (só caminhos): pixel `/workspace/entrega/youtube-api/token_pixel.json`; anime `/workspace/entrega/youtube-api/token_anime.json`;
  mangá `/workspace/entrega/youtube-api/token_manga.json`. Autorizar: `/home/box/tools/yt-api/autorizar.py <perfil>` (com o Vitor).

## 8. Canais de teste
- **Vitor Games** — review de anime, 17h (perfil `anime`).
- **Vitormax tv** — recap de mangá, 19h (perfil `manga`).
- Mesmas regras de fatos, abertura honesta e bloqueio. Imagens: ver §4 (material oficial inteiro, sem recorte/zoom).
- **Produção automática no box (28/11/2026)**: `bin/fabrica-canal --canal anime|manga` (chamado pelo `fabrica-autonoma-loop`: anime a partir
  das 14h, mangá a partir das 16h, até 22h). Tema = `bin/canal-escolher-tema` (só trailer/PV de canal OFICIAL, ≤150 dias, descrição oficial
  que fala da obra); roteiro = `etapas/04c_roteiro_modelo.py` (esqueleto honesto + sinopse OFICIAL traduzida e verificada; sem nota inventada);
  QC (regras fixas, qc-video, QC final) → envio **PRIVADO pela API** (`yt-enviar --perfil anime|manga`) → `canal-dia enviado` (estado 4).
  O bot/Vitor só troca para Público às 17h/19h e roda `canal-dia marcar`. Token expirado → fila-revisao do canal (TOKEN EXPIRADO).

## 9. Onde a fábrica lê
| Quem | O que lê |
|---|---|
| `fabrica-autonoma-loop` | chama `rodar-gameplay`, que registra a leitura das regras no log do dia |
| `rodar-gameplay` | `regras.json` (despacho por `tipo`, bloqueio) |
| `fabrica-autonoma` (teoria) | `regras.json` + este arquivo (cópia em `_trabalho/REGRAS-VITOR.md`), bloqueio no tema e no pacote |
| IA local (`ia-local/ialocal.py`) | `regras.json → para_ia_local` + agenda do dia + histórico (nunca tokens) |
| `yt-enviar` | `canal-bloqueio` (regras.json) antes de qualquer envio do Pixel |
