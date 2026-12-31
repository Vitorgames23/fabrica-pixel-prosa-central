# NVIDIA Agent Skills — integração mobile-first

**Projeto:** `fabrica-pixel-prosa-central`  
**Papel neste repositório:** Orquestração central: descoberta e roteamento de skills, políticas de execução, compatibilidade de provedores e coordenação entre agentes.

Esta alteração adiciona o mapa de integração e as regras de compatibilidade. Ela **não instala** software NVIDIA, não ativa computação em nuvem e não muda o runtime da aplicação.

## Estado atual
- Catálogo NVIDIA referenciado: sim.
- Skills copiadas para este repositório: não; são referenciadas no repositório oficial.
- Skills instaladas/executáveis neste projeto: não confirmado.
- Execução Android nativa de CUDA/TensorRT: não suportada como premissa.
- GPU remota: não configurada nem autorizada.
- Integração de runtime: pendente de testes específicos e revisão.

## Skills prioritárias
- `nemo-retriever`
- `nemo-retriever-mcp`
- `rag-blueprint`
- `modelopt-quant-recipe-search`
- `omniverse-usd-performance-tuning`

Consulte [skills-catalog.json](./skills-catalog.json) para IDs e requisitos e [MOBILE-COMPATIBILITY.md](./MOBILE-COMPATIBILITY.md) para as regras de operação.

## Limites por projeto
O orquestrador pode selecionar skills por metadados, mas não deve alegar que executou uma skill sem retorno verificável do runtime. MCP remoto exige conexão e autorização próprias.

## Política de alterações
Esta integração foi preparada em branch isolada. Não fazer merge, deploy, alteração de canal, treinamento remoto, instalação ou gasto sem autorização explícita.


## Painel para celular
Abra [mobile.html](./mobile.html) no navegador para consultar a matriz de compatibilidade e os links oficiais das skills NVIDIA. É uma página estática, sem login, sem chamadas automáticas e sem execução de modelos.

O mapa consultivo dos oito agentes está em [agent-skill-map.json](./agent-skill-map.json). Ele não autoriza execução automática nem comunicação entre bots.
