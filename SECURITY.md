# Segurança

Este repositório é público, mas **não deve conter segredos**. Tokens do YouTube, `client_secret`, `NETLIFY_AUTH_TOKEN`, tokens do MCP, cookies e senhas ficam só nos secrets do GitHub Actions ou fora do git, no computador da fábrica.

## Se você encontrou um segredo

1. Não abra uma issue pública nem um pull request com o valor.
2. Avise em privado pelo [Security advisory deste repositório](https://github.com/Vitorgames23/fabrica-pixel-prosa-central/security/advisories/new) ou pela conta GitHub [Vitorgames23](https://github.com/Vitorgames23).
3. Não republicar, colar ou testar o valor em logs, gists ou chats públicos.

## Contribuições e Actions

- Pull requests de forks não recebem secrets. Workflows de fork precisam de aprovação antes de rodar.
- Não use `pull_request_target`. Não altere workflows para publicar vídeo no YouTube nem para afrouxar a trava que só aceita upload `private`.
- Mudanças em `.github/` devem ser revisadas pelo dono (`CODEOWNERS`).
