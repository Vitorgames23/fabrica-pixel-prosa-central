# NVIDIA no fluxo mobile-first

## Premissas
- O dispositivo de controle é um celular Android. O celular é interface de operação; não presumir CUDA, TensorRT, DeepStream, Omniverse ou GPU NVIDIA local.
- NVIDIA Agent Skills são conjuntos de instruções para agentes compatíveis. Não são aplicativos Android nem instalam hardware ou drivers.
- A disponibilidade de uma skill no catálogo não significa que ela esteja instalada, conectada ou executável nesta aplicação.

## Matriz de execução
| Componente | Compatibilidade no celular | Regra |
|---|---|---|
| NVIDIA Skill Finder / catálogo | Sim, para consulta e seleção | Usar catálogo oficial atualizado |
| NeMo Retriever / RAG Blueprint | Condicional | Só executar se houver runtime/MCP acessível e autorizado |
| NeMo Retriever MCP | Condicional | Exige host MCP compatível; não presumir que o app móvel hospede servidor |
| VSS / DeepStream | Remoto | Requer stack NVIDIA compatível; sem GPU remota confirmada, fica planejamento |
| TAO / ModelOpt | Remoto ou ambiente externo | Não iniciar treinamento automaticamente |
| Omniverse | Remoto | Não presumir execução Android |
| CUDA / TensorRT | Não nativo no Android comum | Não instalar drivers nem prometer aceleração |
| Ollama / Qwen | Local condicional | Só após checar RAM, armazenamento, arquitetura e suporte Android |

## Regras de segurança operacional
1. Preferir documentação, planejamento e validação no celular.
2. Usar execução local apenas quando o aparelho suportar e o teste de recursos passar.
3. Serviços remotos ficam desativados por padrão. Antes de usar, mostrar provedor, região, custo estimado, dados enviados e duração; exigir autorização explícita.
4. Não inserir chaves, tokens, senhas ou segredos nos manifests, issues, logs ou commits.
5. Não enviar roteiros inéditos, vídeos privados ou dados pessoais para serviços externos sem autorização específica.
6. Nunca treinar, quantizar, publicar vídeos ou alterar canais em produção automaticamente.
7. Não fazer merge automático. Manter cada integração em branch e PR revisável.
8. Quando não houver runtime compatível, a skill permanece como referência documental e não é marcada como concluída.

## Fluxo de uso
1. Selecionar a tarefa no celular.
2. Consultar o manifesto NVIDIA e validar pré-requisitos.
3. Escolher modo: documentação, local ou remoto.
4. Bloquear execução se faltar hardware, runtime, credenciais autorizadas ou orçamento aprovado.
5. Registrar resultado real, logs não sensíveis e limitações.
6. Validar em branch de teste antes de propor incorporação.

## Fontes oficiais
- https://github.com/NVIDIA/skills
- https://github.com/NVIDIA/skills/blob/main/docs/index.mdx
- https://github.com/NVIDIA/skills/blob/main/README.md
