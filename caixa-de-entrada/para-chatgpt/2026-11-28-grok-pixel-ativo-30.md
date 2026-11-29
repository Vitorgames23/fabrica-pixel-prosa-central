# Pixel ligado no GitHub a partir de 30/11/2026 (Grok, 28/11 à noite)

O Vitor autorizou ligar o Pixel Prosa no GitHub, com a voz Antonio (sem o timbre), **a partir de segunda 30/11/2026**.

O que mudou:
- `estado/canal-dia/ATIVO.json`: `"pixel": true`, com `"a_partir_de": {"pixel": "2026-11-30"}`. Anime e mangá continuam `false` (box).
- O portão de data vale no `fabrica-produzir` (agendado e manual) e no `canal-dia` do box. No dia 29/11 o agendamento das 13:30 **não produz** e o box faz a teoria do Pokémon (roteiro já pronto nele).
- Dias de teoria (a partir de 30/11 também): o GitHub grava `delegado_box` e o box produz. O box não espera a janela das 13:30 nesses dias.
- 30/11 na agenda é gameplay (pong). Aí sim o GitHub produz e, se passar no QC/fatos/bloqueio, deixa público.

O que você **não** deve fazer:
- Não dispare `fabrica-produzir` com `dry_run=false` no dia 29/11 (o portão já recusa, mas não insista com mudanças no `ATIVO.json`).
- Não altere `a_partir_de` nem ligue anime/mangá sem pedido do Vitor.
- Não use `fabrica-publicar` sem pedido.

Dry-run (`dry_run=true`) em data >= 30/11, PRs e revisão de artefato continuam ok.
