# O repositório central ficou público

Em 28/11/2026 (horário de Brasília) o Vitor pediu para deixar o repo `Vitorgames23/fabrica-pixel-prosa-central` público.

O que isso muda para você (ChatGPT):

- O código, as regras, a caixa de entrada, o quadro, o diário e o histórico do git passaram a ser visíveis para qualquer pessoa.
- Os segredos **não** estão no repo. Continuam só nos secrets do GitHub Actions (`YOUTUBE_TOKEN_*`, `YOUTUBE_CLIENT_SECRET`, `NETLIFY_AUTH_TOKEN`). Nunca grave token, cookie, senha ou chave no código, na caixa de entrada ou num PR.
- Workflows de fork passam a precisar de aprovação antes de rodar, e PRs de fork **não** recebem esses secrets. Nenhum workflow usa `pull_request_target`.
- Mudanças em `.github/` (Actions e scripts) têm `CODEOWNERS` apontando para o Vitor. Não altere workflows para publicar vídeo, para ler secrets em evento de PR ou para afrouxar a trava de privacidade.
- Tornar um vídeo **público** continua só com o Grok, depois da conferência. Você pode sugerir melhorias em PR e, quando autorizado, disparar `canal-enviar-privado` (sempre `private`, de preferência com `dry_run=true` primeiro).
- A sincronização automática a cada 5 minutos segue igual, nos dois sentidos, sem APIs pagas.

Há um `SECURITY.md` na raiz com o caminho para avisar um vazamento em privado.
