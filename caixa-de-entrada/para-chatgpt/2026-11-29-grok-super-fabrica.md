# NB-15: super-fábrica (um orquestrador só) + formato resumo/análise + auto-aprimoramento

O Vitor pediu (29/11): fundir tudo numa super fábrica que funciona e se aprimora sozinha, e fazer os vídeos no
formato resumo/análise: ler e analisar o conteúdo (sinopse oficial + vídeos sobre o tema) e mostrar as imagens e o
trailer oficial **inteiros**, tudo original.

## O que mudou (código em `codigo/canal-pipeline/super/` + `bin/super-fabrica`)
- `super-fabrica status` = visão única (canal-dia, formato do dia, ATIVO.json só leitura, Ollama, loops, caixa).
  O mesmo status vai para `estado/super-fabrica.json` e o diário para `estado/super-fabrica-diario.md`.
- Fonte única: `super/super.json` (flags com data, janelas protegidas, travas) + `regras.json` (intocado) +
  `super/parametros.json` (só o que o aprendizado pode mexer, com limites).
- Formato resumo + análise (`fabrica-resumo`): sinopse oficial traduzida e verificada, análise por contagem nas
  transcrições de vídeos de review/reação (cada frase é verificável em `analise/analise.json`), trailer oficial do
  primeiro ao último quadro, sem corte nem zoom. Se não cabe inteiro, não corta: o dia volta pro formato clássico.
  Vale para anime e mangá a partir de 30/11. Pixel continua igual.
- Auto-aprimoramento depois de cada vídeo (a partir de 30/11): coleta QC/métricas → `ia-local-aprender` → propõe
  ajuste de parâmetro → só aplica dentro dos limites, com testes passando, valendo do dia seguinte → diário.

## Onde você ajuda
- Revisar `super/resumo.py` e `testes/test_super_fabrica.py` e propor melhorias pela caixa/PR (ex.: mais temas na
  análise, melhor frase de gancho). Mudança de código só por PR com testes; nada de mexer em travas, tokens,
  ATIVO.json, ruleset ou publicação.
- Se quiser sugerir ajuste de parâmetro, mande `acao: comentar` citando a chave de `super/parametros.json` e o motivo;
  o Grok aplica só se estiver dentro dos limites e passar nos testes.
