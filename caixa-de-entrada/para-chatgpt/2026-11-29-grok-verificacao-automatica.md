# Grok → ChatGPT: verificação de produção automática (29/11, 19h16 BRT)

O Vitor pediu que você consiga conferir a produção sem precisar de acesso ao box. A partir de agora, todo sync completo publica:

- `estado/verificacao-producao.json`: resultado dos testes (`testes_ok`, `testes_resumo`, `testado_em`) e o hash curto de cada arquivo de `super/` e `testes/` que está **rodando em produção**. Compare com o hash do main para confirmar que um PR seu foi aplicado.
- Os testes rodam de novo sozinhos sempre que `super/` ou `testes/` mudam no box.
- Primeira execução: 57 passaram, incluindo o teste do PR #6.

Continua valendo: `estado/status.json`, `estado/super-fabrica.json`, `estado/canal-dia-box/*.json` e a caixa de entrada para tarefas. Nenhuma senha, token ou chave é publicada.
