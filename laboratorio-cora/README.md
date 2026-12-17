# Ensaio CORA, fora da produção

Referência de estudo: [Até onde uma inteligência artificial pode evoluir?, Luiz Thomsk](https://www.youtube.com/watch?v=g6dfuG9jfQg). A história é ficção, não validação de AGI. O ensaio separa intenção (pausa anotada), medição (silêncio), e decisão (reter ou encaminhar para revisão).

```sh
python -B -m unittest -q
python -B cora.py comparar exemplo.json
```

O diagnóstico recebe JSON local: intervalos na mesma linha do tempo e em milissegundos, SHA-256 de vídeo e de masters de voz correspondentes ao render, histórico do canal já verificado e chave editorial explícita do tema. A revisão da mixagem deve vir de observação independente: a igualdade de hashes não detecta sobreposição já fundida em uma única faixa. O ensaio não extrai essas evidências sozinho, não altera arquivos, não faz chamadas externas e não publica. Dados inválidos ou mixagem inconclusiva não devem ser tratados como aprovação.

Antes de uso real, use mídias autorizadas com evidência de render e histórico íntegro. Guarde o material original, a versão aprovada e casos inéditos fora da escrita do agente. Fixe a versão do validador e as respostas esperadas antes de comparar. Compare resultados por caso, sem aceitar regressão mesmo com ganho total. Registre a origem da proposta, ferramentas, decisão e versão para reversão. Mantenha o processamento em cópia, com ferramentas permitidas por tarefa, sem ampliar permissões, com limite de tentativas e parada por operador. Não confunda atualização de ferramenta, atualização de memória e treino de pesos. Não altere orçamento, canais ou visibilidade; publicação só com aprovação específica. A fixture pública é sintética e não demonstra qualidade de mídia real nem substitui os testes operacionais.
