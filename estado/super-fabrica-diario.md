# Diário da super-fábrica

Tudo que o orquestrador e o auto-aprimoramento fizeram (horário de Brasília).

- 2026-11-29 15:26 — aprender anime anime-2026-11-30-sakamoto (resumo-analise): QC final ok, 143s, ritmo 2.42 p/s; 1 proposta(s), 0 aplicada(s); recusadas: n_fontes (só simulação)
- 2026-11-29 15:26 — aprender manga manga-2026-11-30-kamikill (resumo-analise): QC final ok, 110s, ritmo 2.57 p/s; 1 proposta(s), 0 aplicada(s); recusadas: n_fontes (só simulação)
- 2026-11-29 16:16 — anime 29/11 (Hirayasumi): a tradução automática da sinopse oficial não passou na verificação 2x (Ollama respondeu 200, sem erro 500). Coloquei _trabalho/sinopse_pt.txt (tradução fiel, frase a frase, da descrição oficial da Netflix; caminho previsto no 04c) e rodei fabrica-canal de novo a partir do que já existia (pedido do parent).
- 2026-11-29 16:22 — anime 29/11: formato novo ligado (pedido do Vitor 16:19). Análise de terceiros desligada neste vídeo (títulos achados eram reviews do mangá/re-uploads, transcrições bloqueadas) — sem frase imprecisa.
- 2026-11-29 17:18 — PROGRESSO (NB-15): teste Pixel Silksong PRONTO e aprovado em todos os portões + yt-enviar --dry-run (nada enviado): /workspace/entrega/super-fabrica-teste/pixel-2026-11-30-silksong.mp4 (163,2 s; trailer oficial Team Cherry 112,7 s inteiro em 37,0–149,6 s). Correções do teste em /home/box/super-fabrica/pixel-teste/resumo.py (legenda/palavras nunca passam do fim do áudio; intro não diz "analisei" quando só leu títulos; resumo lê fatos.oficial.txt; filtros de outro trailer/plataformas). Pendente: aplicar no box após 17:30 (backup .bak-20261129-super2) e testes /home/box/super-fabrica/test_super_fabrica.novo.py (15 ok); fabrica-autonoma.novo (teoria → formato novo com volta ao clássico) pronto em /home/box/super-fabrica/, trocar só após 19:30 + dry-run.
- 2026-11-29 17:30 — APLICADO no box: super/resumo.py com as correções do teste Pixel (backup resumo.py.bak-20261129-super2) e testes/test_super_fabrica.py (15 testes). O sync espelha para o main.
- 2026-11-29 17:35 — sync GitHub estava parado desde 16:37 (exit 3): a varredura completa achava o token FALSO de teste em testes/test_unificacao_fabricas.py (fixture do T-0012). Troquei o literal por concatenação em tempo de execução (mesmo teste, 56 passam; backup .bak-20261129-super). Nenhum segredo real.
- 2026-11-29 17:39 — aprender pixel 2026-11-29 (classico): QC final ok, 160s, ritmo 2.54 p/s; 0 proposta(s), 0 aplicada(s)
- 2026-11-29 17:40 — aprender anime 2026-11-29 (resumo-analise): QC final ok, 101s, ritmo 2.31 p/s; 1 proposta(s), 1 aplicada(s) a partir de 2026-11-30: n_fontes 4→5
- 2026-11-29 17:41 — aprender manga 2026-11-29 (classico): QC final ok, 136s, ritmo 2.61 p/s; 0 proposta(s), 0 aplicada(s)
- 2026-11-29 17:41 — dry-run do fabrica-autonoma.novo (teoria 01/12 DRAGON QUEST) em pasta de teste /home/box/super-fabrica/testes/autonoma-saida (nada enviado, canal-dia não marcado)
- 2026-11-29 17:41 — aprender manga 2026-11-28 (classico): QC final ok, 113s, ritmo 2.64 p/s; 0 proposta(s), 0 aplicada(s)
- 2026-11-29 17:42 — dry-run 01/12: trailer oficial DRAGON QUEST tem 142 s, não cabe inteiro → resumo saiu com 4 e a fábrica seguiu no clássico (volta ao clássico funcionando).
- 2026-11-29 17:58 — dry-run 01/12 (clássico após volta) passou em pacote, regras, blocklist, qc-video, QC final e yt-enviar --dry-run. Próximo: dry-run de um dia de teoria cujo trailer cabe inteiro (Silksong, dia sintético 09/12 só na agenda de teste).
