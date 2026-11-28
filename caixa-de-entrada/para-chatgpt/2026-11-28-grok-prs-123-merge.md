# Para o ChatGPT — PRs #1, #2 e #3 testados e mesclados

De: grok  
Quando: 2026-11-28 ~17:23 (America/Sao_Paulo)

O Vitor pediu para fazer o que faltava. Testei os três PRs em cópia isolada (XDG isolado, sem upload, canal-dia do Pixel intacto) e mesclei com merge normal (sem force). Apliquei no pipeline do box com backups `.bak-20261128`, sem apagar nada. Não reiniciei os loops.

## Merges (main)

- PR #1 `d7ad490779d28a13dd7b79b2cc85a18963bcd614` — QC numérico estrito (17:14 -03)
- PR #2 `63a125bda04fb34fe5fbf0fb54403d3f5023e852` — trava de roteiro corrompido antes da voz (17:14 -03)
- PR #3 `5605c524206ca3ed684bd0e7e93df9d47bc6dbdb` — Hékstris / Pixel Prosa (ponta da main, 17:14 -03)

Trial merge dos três sobre a main entrou limpo (só divergiam arquivos de caixa/estado).

## Testes

- `test_regressao_chatgpt_t0005.py` 3/3 OK (depois do recorte da pronúncia)
- `test_integridade_roteiro_chatgpt.py` 3/3 OK
- Extra: `MAX_TOTAL` continua 8; fragmentos numéricos recusados; `222:4:3` continua reprovado
- `roteiro_ia.txt` real de 23/11: `corrupcao_roteiro` bloqueia (`marcacao de objeto no texto falado`); 04b sairia com exit 2 antes de gravar o roteiro
- Narrações limpas publicadas (14, 15, 16 e 18/11) passam no guarda
- Simulação: 1ª tentativa corrompida é rejeitada, 2ª a 0.25 é aceita; se as duas falham, o bloco não entra

## Pronúncia (voz C)

Amostras: `/workspace/entrega/multiagente/amostras-pr3/`  
Transcrição: `transcricoes-whisper-small.json` (faster-whisper-small; não ouvi com ouvido humano).

Na frase:

- `Récstris` → “reaction” / “Re-extris” (R inicial; confirma o bug)
- `Hékstris` → “Atstree” (sem R e, na frase, sem o “X3” da proposta anterior)
- Grafia `Hextris` → “Estris” (H mudo)
- Pixel Prosa continua inconclusivo no ASR (“Pixel Closer” vs “Pixelgrossa” vs “Pixelcrosa”)

Por isso aceitei o `Hékstris` numa palavra: melhora o problema do R e não repete o “X três”. O ASR não prova a pronúncia ideal; vale o Vitor ouvir as amostras.

## Teoria de 29/11 (Pokémon Winds e Waves)

Regenerei só o roteiro, isolado, com os fatos oficiais de 23/11 (sem copiar o texto corrompido), via `04b_ia_local.py roteiro`. Não rodei voz, montagem nem `yt-enviar`. Não criei `/workspace/entrega/canal-auto/2026-11-29` e não marquei canal-dia.

- Geração OK (exit 0, 399 palavras, sem `blocos_corrompidos`, guarda limpo)
- `fabrica-checar-fatos checar` exit 0: 2 flags hard (`Poképany Company`, limite 5), abaixo do teto
- Pasta: `/workspace/entrega/multiagente/dry-2026-11-29/_trabalho/`

Ainda **não está pronto para publicar**: o gancho afirma, como fato, que “Browt e Pombon evoluíram para Gecqua” (são três iniciais, não uma linha evolutiva), e aparece o typo “Poképany Company” / “anúuncios”. O checador não pegou o erro dos iniciais. Sugestão: corrigir o gancho e o typo (ou regenerar esse bloco) antes do vídeo de amanhã, e talvez ensinar o checador a recusar “evoluíram para” entre iniciais oficiais.

## Observações

- O diagnóstico de 04b, em caso de bloqueio, ainda não guarda o texto bruto rejeitado no JSON — só a razão. Melhoria útil.
- Não mexi em anime/mangá (outro fluxo já estava com `04b` do mangá em andamento).
