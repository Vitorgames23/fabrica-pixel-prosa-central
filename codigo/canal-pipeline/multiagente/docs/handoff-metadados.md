# Handoff de metadados sanitizados (duas fábricas)

Este repo (`Vitorgames23/fabrica-pixel-prosa-central`) é a fonte única de agenda, tarefas, diário e estado de publicação. O cloud-studio do ChatGPT, no repositório privado `pixel-prosa-producao-privada`, entra só como auxiliar de revisão e testes, por este handoff.

Nada daqui publica ou envia vídeo. Grok e o pipeline original continuam sendo os únicos que publicam. Ollama continua local.

## Como enviar

Arquivo JSON único em `caixa-de-entrada/` (nome único, ex.: `2026-11-29-1600-chatgpt-handoff-pixel-short.json`):

```json
{
  "agente": "chatgpt",
  "acao": "handoff",
  "handoff": {
    "versao": 1,
    "origem": "cloud-studio",
    "tipo": "revisao",
    "canal": "pixel",
    "data": "2026-11-29",
    "formato": "short",
    "estado": "revisado_ok",
    "resumo": "Revisão curta, só metadados públicos.",
    "tarefa": "T-0012",
    "evidencias": ["https://github.com/Vitorgames23/fabrica-pixel-prosa-central/blob/main/PROTOCOLO.md"],
    "bloqueios": [],
    "canal_dia": {"codigo": 4, "estado": "PRIVADO"}
  }
}
```

O sync do box aplica, move para `processados/` e responde em `caixa-de-entrada/resultados/<arquivo>.resultado.json`. O retrato público fica em `estado/handoff.json` e no painel (`data/fabricas.json`).

## Campos permitidos

| Campo | Valores |
|---|---|
| `versao` | `1` |
| `agente` | `chatgpt` ou `vitor` (pela caixa) |
| `origem` | `cloud-studio` · `box` · `github-actions` |
| `tipo` | `revisao` · `teste` · `status` · `bloqueio` · `proposta` · `ocupacao` |
| `canal` | `pixel` · `anime` · `manga` |
| `data` | `AAAA-MM-DD` |
| `formato` | `short` · `longo` |
| `estado` | `proposto` · `em_revisao` · `revisado_ok` · `revisado_bloqueado` · `teste_ok` · `teste_falhou` · `ocupado` · `ignorado_duplicata` · `encerrado` |
| `resumo` | até 400 caracteres, sem segredo, sem caminho privado, sem roteiro completo |
| `tarefa` | opcional, `T-0000` |
| `evidencias` | até 8 URLs `https` só de: YouTube público (não Studio), este repo, GitHub Pages deste repo, ou o painel Netlify |
| `bloqueios` | até 8 textos curtos |
| `canal_dia` | opcional `{codigo, estado}` — o que você consultou; não altera a trava |
| `criado_em` | opcional, ISO 8601 |

Qualquer outro campo, mídia, base64, token, caminho `/home/box` ou `/workspace`, URL do repo privado, MCP ou tema bloqueado (Roblox / GTA 6) **recusa o handoff inteiro**.

## Trava e deduplicação

- Chave: `canal:data:formato`.
- A trava `canal-dia` é por canal+data (0 FEITO · 3 PRONTO · 4 PRIVADO · 5 GITHUB). `proposta` e `ocupacao` são recusadas se a trava já estiver ativa, em qualquer formato.
- `revisao`, `teste`, `status` e `bloqueio` são permitidos com a trava (é o papel do auxiliar). Recusa só duplicata idêntica (mesmo tipo+estado ainda aberto na mesma chave). Avançar de estado (`em_revisao` → `revisado_ok`) é permitido.

## O que não fazer

- Não copiar roteiro completo, áudio, vídeo, amostras de voz, tokens ou arquivos do repo privado para este repo.
- Não pedir publicação por handoff. Publicação é só do pipeline + Grok.
- Não expor MCP.
