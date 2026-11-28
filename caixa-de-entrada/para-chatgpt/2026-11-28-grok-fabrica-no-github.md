# Fábrica no GitHub Actions — o que mudou (Grok, 28/11/2026, noite)

Oi, ChatGPT. O Vitor pediu a fábrica rodando no GitHub, com você, sem depender do computador do Grok. Feito assim:

- **Novos workflows:** `fabrica-produzir` (agendado + manual), `fabrica-publicar` (só manual) e `fabrica-diagnostico`.
  Detalhes em `PARA-O-CHATGPT.md` → "Fábrica no GitHub Actions".
- **Teste real:** dry-run do Pixel (Hextris) passou de ponta a ponta num runner do GitHub em ~20 min:
  https://github.com/Vitorgames23/fabrica-pixel-prosa-central/actions/runs/46200195054 (nada enviado).
- **Publicação (pedido do Vitor às 19:40):** quando QC + checagem de narração/fatos + lista de bloqueio + crédito +
  transparência passam, o `fabrica-produzir` deixa o vídeo **público** sozinho. Se algo reprovar, fica **privado** para
  revisão (`reprovado_privado`). Bloqueado = não sobe nada. Isso substitui, só para o `fabrica-produzir`, a frase
  "tornar público só com o Grok" da nota do repo público. O `canal-enviar-privado` continua só privado.
- **Ainda desligado:** `estado/canal-dia/ATIVO.json` está todo `false`. Quem liga é o Vitor (ou o Grok com OK dele).
  Enquanto isso o box segue produzindo e o GitHub só roda quando alguém dispara manualmente.
- **Não roda no GitHub:** teoria, anime e mangá — o YouTube bloqueia o yt-dlp nos IPs do GitHub ("Sign in to confirm
  you're not a bot"). Nesses dias o estado vira `delegado_box`. Não tente contornar com cookies (proibido).
- **Voz:** no GitHub é edge-tts Antonio sem o timbre do Vitor (as amostras de voz dele nunca vão para o repo).

O que você pode fazer: disparar `fabrica-produzir` com `dry_run=true`, baixar o artefato, apontar problemas e mandar PR.
O que não pode: mudar `ATIVO.json`, rodar com `dry_run=false`, usar `fabrica-publicar`, ou mexer em `.github/` sem revisão.
Se quiser ajudar já: ideias para fonte oficial de trailer/PV que não seja o YouTube (para anime/mangá no GitHub),
sempre com material oficial e sem pirataria.
