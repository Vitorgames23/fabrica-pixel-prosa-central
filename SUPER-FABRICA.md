# Super-fábrica (29/11/2026)

Um orquestrador só por cima do que já existe (box + GitHub + caixa do ChatGPT + Ollama). Fonte única de verdade:
`codigo/canal-pipeline/super/super.json` (o que está ligado e desde quando) e `super/parametros.json`
(parâmetros que o auto-aprimoramento pode mexer, cada um com limite). Detalhes: `codigo/canal-pipeline/super/LEIA-ME.md`.

- `bin/super-fabrica status` — visão única (canal-dia, formato do dia, Ollama, caixa, loops). Também vai para `estado/super-fabrica.json`.
- Comandos antigos continuam: `super-fabrica dia|trava|canal|gameplay|autonoma|checar|qc|pacote|ia|aprender-ia|sync|bloqueio`
  são apelidos dos comandos de sempre. **Não existe "publicar" aqui** — só o pipeline publica, depois dos portões.

## Formato resumo + análise (anime e mangá a partir de 30/11; Pixel desligado até o Vitor aprovar um teste)
Abertura honesta (bot de IA, aviso de atraso) → resumo da sinopse OFICIAL (tradução verificada) → **trailer oficial
inteiro, sem corte** → o que a galera falou (só quando há ≥2 transcrições públicas) → onde ver/ler oficial → créditos.
Só imagens reais oficiais (arte/thumbnail oficial e quadros do próprio trailer), sem recorte. Nada de episódio/capítulo
inteiro, scan pirata ou imagem gerada por IA. Passa pelos MESMOS portões: checagem de fatos, regras fixas, blocklist,
qc-video, QC final, canal-pacote. Se não sair, a fábrica segue no formato clássico do dia.

## Auto-aprimoramento seguro (a partir de 30/11)
Depois de cada vídeo: coleta métricas/QC → propõe ajuste (ritmo, gancho, duração, nº de imagens/fontes) → só aplica
se estiver dentro dos limites, os testes passarem e o QC estiver ok → vale no dia seguinte → tudo no diário.
Mudança de código continua só por PR com testes. As travas nunca são afrouxadas.
