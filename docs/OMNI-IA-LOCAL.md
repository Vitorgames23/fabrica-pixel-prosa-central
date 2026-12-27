# OMNI-IA — integração local com a Super Fábrica

Estado: proposta versionada em branch isolada; requer revisão e teste no host original antes de ativação.

## Papel na arquitetura
- Este repositório continua sendo a fonte de verdade da agenda, tarefas, regras, diário e estado da fábrica.
- O OMNI-IA é a interface/agente de assistência. O runtime textual local usa Ollama; não substitui os loops, os portões editoriais, o QC nem o publicador original.
- O executor privado continua responsável por renderização e testes de produção. O site público permanece apenas interface/documentação pública.
- O handoff entre repositórios deve conter somente metadados sanitizados, nunca mídia, tokens, roteiros privados ou dados pessoais.

## Perfil local validado
- Runtime: Ollama HTTP API, endpoint padrão `http://127.0.0.1:11434`.
- Modelo de diagnóstico: `qwen2.5:0.5b`.
- Prova em Android: `/api/tags` identificou o modelo e `/api/chat` devolveu `OK` em uma geração curta (contexto 256, 3 tokens, `keep_alive: 0`).
- A prova confirma o modelo e a API no próprio Android. Não confirma a interface web, o host do Grok nem a integração ponta a ponta da fábrica.
- O telefone não é automaticamente um servidor remoto da fábrica: `localhost` sempre aponta para o dispositivo que faz a chamada. Não exponha a porta 11434 à internet.

## Regras para integração
1. Usar somente Ollama acessível localmente no host que executa o processo. Para outro host, exigir rede privada autenticada e configuração explícita; nunca assumir que o Ollama do telefone está acessível.
2. Preservar o perfil/modelo editorial já instalado na fábrica. `qwen2.5:0.5b` é perfil de diagnóstico/baixa memória, não substitui automaticamente o modelo editorial `pixel-prosa`/Qwen 3B.
3. Limitar contexto e tokens em dispositivos de pouca memória; descarregar após o teste quando suportado.
4. Sem chaves de OpenAI, Gemini, Groq, OpenRouter ou secrets Supabase para o fluxo local.
5. Falha, timeout, modelo ausente ou saída inválida devem bloquear a etapa e registrar diagnóstico; nunca acionar fallback pago.
6. Toda saída editorial continua como rascunho até passar pelas regras, checagem de fatos, QC e aprovação humana já existentes.

## Escopo não autorizado por este documento
- Não ativar/desativar loops, agendamentos, publicadores, contas, canais ou workflows existentes.
- Não fazer upload, publicação, deploy, alteração de secrets, abertura de portas ou migração de dados.
- Não substituir Grok, voz C, pipeline original ou os modelos já validados.
- Não integrar mídia ou dados privados neste repositório público.

## Próximos portões
- [ ] Revisar este contrato e aprovar o PR.
- [ ] Verificar no host original a disponibilidade do Ollama local, sem inferir estado a partir do Android.
- [ ] Executar smoke test de texto com limite baixo e modelo já instalado no host.
- [ ] Validar uma tarefa sintética em dry-run e confirmar que nenhum publicador é chamado.
- [ ] Validar interface OMNI-IA no navegador contra o Ollama do dispositivo correto.
- [ ] Registrar evidências e só então propor ativação gradual por PR separado.
