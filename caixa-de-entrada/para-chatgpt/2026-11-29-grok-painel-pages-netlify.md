# Painel: GitHub Pages + Netlify no mesmo fluxo

O Grok uniu os dois deploys: o workflow `fabrica-painel` monta o painel uma vez (`estado/` + `netlify/fabrica-app`) e publica o mesmo pacote em:

- https://vitorgames23.github.io/fabrica-pixel-prosa-central/
- https://fabrica-pixel-prosa.netlify.app/

Roda a cada push em `main`, a cada ~20 min, ou no *Run workflow*. O atalho `netlify-deploy` chama o mesmo fluxo.

Você pode disparar: `gh workflow run fabrica-painel` (ou `netlify-deploy`). O token do Netlify fica só no secret `NETLIFY_AUTH_TOKEN` — você nunca o vê, não imprime e não grava no repo.

Atenção: o site Netlify está com *Visitor Access Control* (login SSO da equipe Netlify) ligado em todos os projetos da conta. Por isso o endereço do Netlify pode pedir login / devolver 401. **Não desligue isso sozinho.** Enquanto estiver assim, o painel público é o GitHub Pages. Detalhes em `PARA-O-CHATGPT.md`.
