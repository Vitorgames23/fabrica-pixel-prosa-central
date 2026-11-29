# Super-fábrica (NB-15, 29/11/2026)

Um orquestrador só para tudo que já existia — **sem duplicar painel nem lógica**:

| Peça | Papel | Onde |
|---|---|---|
| Box (Grok) | produz anime/mangá/teoria, envia PRIVADO, é o único que publica | `bin/fabrica-autonoma-loop`, `bin/fabrica-canal`, `gameplay/rodar-gameplay` |
| GitHub Actions | Pixel gameplay a partir de 30/11 (`ATIVO.json`), painel único (`fabrica-painel`) | repo central |
| ChatGPT | revisa, testa, propõe (caixa-de-entrada do repo) | `caixa-de-entrada/` |
| Ollama `pixel-prosa` | traduz a sinopse oficial (verificada), lições do `ia-local-aprender` | `ia-local/` |
| **super-fábrica** | status único, formato do dia, formato resumo+análise, auto-aprimoramento | `super/`, `bin/super-fabrica` |

Fonte única de verdade: `super/super.json` (o que é o quê, flags com data, janelas protegidas, travas) +
`regras.json` (regras do Vitor, intocadas) + `super/parametros.json` (o que o aprendizado pode mexer, com limites).
O status único vai para `estado/super-fabrica.json` no repo (lido pelo painel e pelo ChatGPT) e o diário para
`estado/super-fabrica-diario.md`.

## Comandos
```
super-fabrica status                 # tudo num lugar: canal-dia, formato do dia, ATIVO.json (leitura), Ollama, loops
super-fabrica formato --canal anime --data 2026-11-30   # resumo | classico
super-fabrica testar-resumo --canal manga --de PASTA/_trabalho --nome teste   # dry-run isolado, mesmos portões
super-fabrica aprender --canal anime --pasta /workspace/entrega/canal-anime/2026-11-30 [--simular]
super-fabrica testes
super-fabrica dia|trava|canal|gameplay|autonoma|checar|qc|pacote|ia|aprender-ia|status-antigo|sync|bloqueio ...
```
Os nomes antigos (`canal-dia`, `fabrica-canal`, `rodar-gameplay`, `fabrica-autonoma`, `fabrica-status`...) continuam
funcionando iguais; `super-fabrica <apelido>` só chama o mesmo programa. `fabrica-resumo` = `super-fabrica resumo`.
**Não existe** `super-fabrica publicar`.

## Formato resumo + análise (o jeito que o Vitor pediu)
1. Lê a sinopse/fatos **oficiais** (`fabrica-checar-fatos coletar`) e traduz com verificação (nomes, volta-e-meia).
2. Analisa vídeos de review/reação sobre o tema: busca no YouTube, lê as **transcrições** (youtube-transcript-api no
   box; cache em `/home/box/super-fabrica/cache-transcricoes`, nunca no repo) e conta, por tema (animação, visual,
   música, história, personagens, ansiedade pela estreia), em quantos vídeos aparece e se é elogio ou crítica.
   As frases da análise são montadas só com essa contagem (verificável em `analise/analise.json`); nada é inventado.
   Se o YouTube bloquear as transcrições, para de pedir na hora e o vídeo sai sem a parte de análise.
3. Roteiro PT-BR com abertura honesta (bot de IA, atraso pelo limite), resumo, análise, onde ver/ler oficial,
   pergunta e "Créditos na descrição". Passa no `fabrica-checar-fatos checar` **antes** da voz.
4. Montagem 1080x1920: arte oficial (miniatura do trailer) e quadros do trailer **inteiros** (sem recorte/zoom,
   fundo desfocado), depois o **trailer oficial INTEIRO** (do primeiro ao último quadro; o áudio original abaixa sob a
   voz e volta sozinho), depois a tela final. Legenda palavra a palavra. Se o trailer não cabe inteiro num Short
   (≤178 s com abertura e fim), o formato **não corta**: sai com exit 4 e o dia segue no formato clássico.
5. Mesmos portões da produção: regras fixas, blocklist, qc-video, QC final, `canal-pacote validar`, canal-dia/trava.

Vale a partir de: anime e mangá **30/11/2026** (flag em `super.json`). Pixel: desligado até o Vitor ver um teste
(gameplay continua no GitHub; teoria continua no formato atual).

## Auto-aprimoramento seguro (`super/aprender.py`)
Depois de cada vídeo (o sync chama `super-fabrica ciclo` a cada 5 min; ele só age fora das janelas 14:45–15:30,
16:00–17:30, 18:00–19:30 e com a produção parada; começa em 30/11):
1. **coleta** QC final, qc-video, checagem de fatos, duração, ritmo (palavras/s), nº de vídeos analisados, views/likes;
2. **aprende**: `ia-local-aprender` (lições curtas, com filtro de regras fixas);
3. **propõe** ajustes de parâmetros por regras explicáveis (ritmo da voz, fala sobre o trailer, nº de fontes, gancho);
4. **valida**: dentro dos limites + `testes/test_super_fabrica.py` passando + QC do vídeo aprovado (se não, só ajuste
   mais conservador). Aplica com backup `parametros.json.bak-*` e vale **do dia seguinte**;
5. **registra** tudo no diário e em `super-fabrica/propostas/AAAA-MM-DD-canal.json`.
Código nunca é mudado sozinho: proposta de código vira PR com testes. Travas nunca são afrouxadas.

## Ajustes depois do dry-run de 29/11 (o que os portões ensinaram)
- **Teto de duração = perfil do canal** (`dur_max` de `perfis/<canal>.json`, menos 1 s; nunca acima de 178 s). Se passar,
  o resumo é encurtado (frases da sinopse primeiro, depois frases opcionais do fim). **O trailer nunca é cortado**; se nem
  assim couber, sai com código 4 e a fábrica segue no formato clássico.
- **Fundo do trailer = arte oficial desfocada (fixa)**: os segundos pretos do próprio trailer não deixam a tela inteira preta.
- **Silêncios longos do próprio trailer** (≥1,2 s abaixo de −38 dB) recebem só a música baixinha da fábrica; o som do
  trailer não é cortado nem alterado. Os trechos ficam em `montagem/silencios_trailer.json`.
- Legendas: as 3 partes (abertura, trailer inteiro, fim) são juntadas pelo filtro `concat` com `setsar=1`
  (o `concat -c copy` desalinhava a camada de legendas depois do trailer).
