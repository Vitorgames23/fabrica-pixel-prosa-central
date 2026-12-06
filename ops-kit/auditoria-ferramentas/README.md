# Verificação das ferramentas da fábrica original

Este complemento não muda o publicador, a agenda, os modelos, os fluxos do GitHub ou o painel. Roda offline antes de considerar trocar uma ferramenta. Gera um inventário de versões, testa a codificação e decodificação H.264/AAC e compara a instalação atual com a candidata.

No executor autorizado, rode `python3 -B auditar_stack.py --smoke > antes.json` no mesmo ambiente Python usado pela produção. Em ambiente separado, rode o mesmo comando para gerar `depois.json`. Em seguida use `python3 -B auditar_stack.py --comparar antes.json depois.json`. O teste sintético não é um vídeo editorial e não certifica voz única ou direitos. Resultado PRONTO_PARA_REGRESSAO pede os testes completos e não autoriza produção ou envio.

Não publique os inventários individuais automaticamente. Este pacote não precisa de credenciais, API paga ou acesso ao YouTube. Ausência do Ollama neste inventário não diz se o executor original o possui e não altera o modelo ativo. Execute os testes desta pasta com `python3 -B -m unittest -q`.
