# Central de IA e ferramentas

Módulo aditivo para Pixel Prosa, Vitor Games e Vitormax TV. Não substitui o Grok nem aciona renderização, upload, treino, APIs ou publicação. Funciona com Python 3.10+ e biblioteca padrão. Não instale ferramentas nem cadastre chaves para rodar este diagnóstico.

- `python -B central.py diagnostico`: lista ChatGPT, Grok, Ollama e Gemini com papéis e conexão **não verificada**. Detecta localmente FFmpeg, FFprobe, Git, Blender, Ollama, eSpeak NG e SQLite sem executar os binários.
- `python -B central.py triagem < pacote.json`: agrupa pareceres por área (pauta, roteiro, fatos, continuidade, narração, legendas, visual, thumbnail e tradução). Cada parecer tem de referenciar o mesmo ID, canal e SHA-256 da versão em revisão. Divergências ficam para revisão. Dupla revisão exige provedores distintos e hashes de evidência distintos. Isso **não autentica** autores, conteúdo nem fatos e não autoriza publicação.
- `python -B -m unittest -q test_central`: testes de rotina. Não aborda integração de rede ou treino.

Em `pacote.json`, use `ficha` com `id`, `canal` (pixel, anime ou manga), `sha256` e `areas` (lista), e `pareceres` (lista, vazia se não houver). Cada parecer contém `id`, `canal`, `sha256`, `area`, `provedor` (chatgpt, grok, ollama ou gemini), `resultado` (ok, corrigir ou sem_evidencia) e `evidencia_sha256`. Operadores devem validar as evidências e usar apenas metadados autorizados. Não use campos livres, chaves ou dados privados nesse módulo.

Limites atuais: provedores são entradas identificadas, não conexões automaticamente habilitadas; triagem offline não substitui checagem da mídia, auditoria de repetição, validação de direitos ou a aprovação por vídeo. Sem fallback pago. Não modifica workflows, agenda, histórico, painel ou YouTube.
