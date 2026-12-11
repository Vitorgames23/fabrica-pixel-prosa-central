# Revisão dupla com evidência separada

Esta etapa opcional de observação recebe uma ficha da versão em revisão via `python -B evidencia_dupla.py --porta 21434 < ficha.json`. Use o Ollama local de teste com os dois modelos do módulo anterior. A ficha JSON contém `id`, `canal` (pixel, anime ou manga), `sha256` (da versão em revisão), `trecho` (texto autorizado até 2.000 caracteres) e `evidencias`.

As chaves possíveis de `evidencias` são `fonte_factual`, `licenca_midias`, `audio_final` e `historico`. Cada item tem `estado` (confirmado, problema ou pendente), `sha256_relatorio` e `sha256_versao`. O relatório é obrigatório exceto em pendências (`null`). Campos omitidos ficam pendentes. Relatórios de outra versão, repetição de hash entre checagens e chaves duplicadas são recusados. O módulo não recebe os relatórios: as referências são declaradas e **não autenticadas**. A origem, o conteúdo e a cobertura ainda cabem ao operador autorizado.

Consenso das IAs não substitui evidência nem vira licença ou aprovação. No ensaio sintético de mangá, o Qwen e o DeepSeek reais sugeriram **fonte**. A ficha preservou **problema de direitos**, sinalizou o conflito, manteve os três outros critérios pendentes e não autorizou publicação. Dez testes do módulo passaram. Produção, queue, provedores originais e YouTube não foram alterados. Evite usar a saída como prova de licença ou de qualidade geral.
