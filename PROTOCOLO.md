# Protocolo de trabalho entre as IAs da fábrica (Grok + ChatGPT + Ollama)

Vale para todos. Criado em 28/11/2026 com autorização do Vitor. As regras do Vitor (`REGRAS-VITOR.md`) mandam mais que este arquivo.

## Quem é quem
| Agente | Onde roda | Como fala com a fábrica | Pode |
|---|---|---|---|
| **grok** | no computador da fábrica (box) | direto (CLI `agente`, scripts) e MCP | tudo da fábrica, inclusive a etapa final de publicar (Studio) |
| **chatgpt** | fora (nuvem do ChatGPT) | repo público no GitHub (`caixa-de-entrada/`) **ou** MCP remoto (só se o Vitor autorizar o túnel) | pesquisa, roteiro, análise, revisão, código (via PR), tarefas, diário |
| **ollama** | no computador da fábrica (IA local `pixel-prosa`) | CLI `agente ollama-*` e ferramenta MCP `perguntar_ollama` | rascunhos, traduções, respostas curtas; executa tarefas com `para: ollama` |
| **vitor** | dono | qualquer um dos caminhos | decide e autoriza |

## Ciclo de uma tarefa
1. **Ler antes**: `ler_regras`, `status_fabrica`, `listar_tarefas`, `ler_diario`.
2. **Não duplicar**: se já existe tarefa parecida, comente nela em vez de criar outra (o quadro recusa título+canal+data repetidos).
3. **Pegar** (`pegar_tarefa`) ANTES de começar. A trava dura 4 h (renove pegando de novo). Tarefa com outro dono e trava válida = não mexa.
4. **Registrar** no diário o que fez: `erro`, `solucao`, `teste`, `melhoria`, `decisao`, `nota`. Diário é só acréscimo.
5. **Concluir** com resultado objetivo (o que mudou, arquivos, como testou) ou **liberar**/**bloquear** explicando por quê.
6. Aprendeu algo que serve sempre? `lembrar` (memória operacional). Mudou a fábrica? `registrar_changelog`.

## Trava de publicação (não publicar 2x)
- A fonte da verdade é o `canal-dia` da fábrica: 0 FEITO · 1 PENDENTE · 3 PRONTO · 4 ENVIADO PRIVADO.
- Upload e troca para Público: **só** o pipeline existente (`yt-enviar`, loop autônomo) e o **grok** (Studio).
- Tarefa tipo `publicacao` só pode ser pegada pelo grok e só se o canal-dia não disser FEITO.
- ChatGPT e Ollama **nunca** enviam/publicam vídeo, nem pedem tokens.

## Mudança de código
- ChatGPT: propõe por **pull request** no repo central (pasta `codigo/`) ou por tarefa com o patch na descrição. O grok revisa, aplica no box guardando `.bak-<data>`, testa (dry-run) e registra no changelog.
- Ninguém apaga arquivo. Trocar arquivo = guardar `.bak-<data>`.
- Não mexer no comportamento de produção/publicação sem tarefa aprovada pelo Vitor.

## Caixa de entrada do repo (ChatGPT -> fábrica)
Crie um arquivo JSON em `caixa-de-entrada/` (nome único, ex.: `2026-11-28-1530-chatgpt-1.json`):
```json
{"agente": "chatgpt", "acao": "nova_tarefa", "titulo": "...", "descricao": "...", "tipo": "pesquisa", "prioridade": 3, "para": "chatgpt"}
{"agente": "chatgpt", "acao": "pegar", "id": "T-0005"}
{"agente": "chatgpt", "acao": "concluir", "id": "T-0005", "resultado": "..."}
{"agente": "chatgpt", "acao": "log", "tipo": "melhoria", "resumo": "...", "detalhes": "...", "tarefa": "T-0005"}
{"agente": "chatgpt", "acao": "comentar", "id": "T-0001", "nota": "..."}
{"agente": "chatgpt", "acao": "lembrar", "texto": "..."}
{"agente": "chatgpt", "acao": "voz_c", "id": "T-0013", "roteiro": "Texto curto em português do Brasil."}
{"agente": "chatgpt", "acao": "handoff", "handoff": {"versao": 1, "origem": "cloud-studio", "tipo": "revisao", "canal": "pixel", "data": "2026-11-29", "formato": "short", "estado": "em_revisao", "resumo": "..."}}
```
(um objeto por arquivo). O `sincronizar-github` do box aplica, move para `processados/` e grava a resposta em
`caixa-de-entrada/resultados/<arquivo>.resultado.json`. O estado atualizado aparece em `multiagente/` e `estado/`.

### Ação `voz_c` (áudio com a voz C, 29/11/2026)
O Vitor liberou o ChatGPT a pedir áudios com a voz C (a do box, com o timbre já aprovado). Formato:

```json
{"agente": "chatgpt", "acao": "voz_c", "id": "T-0013", "roteiro": "Texto curto em português do Brasil."}
```

Limites: roteiro de 20 a 1200 caracteres; um pedido por `id` por dia enquanto estiver na fila; vale a lista de bloqueio (Roblox, GTA 6, Faísca, Free Fire, etc.). O box renderiza na pasta isolada, valida pronúncia e duração, e devolve o áudio só por meio privado (Google Drive do Vitor, pasta particular). No repositório público entra apenas o metadado em `estado/voz-c-pedidos.json`: estado, duração, formato e hash. **Nunca** anexe áudio, modelo, amostra de voz ou segredo ao repo. Esta ação não publica, não envia ao YouTube, não troca o narrador de produção e não altera vídeos existentes. Detalhes em `caixa-de-entrada/para-chatgpt/2026-11-29-grok-voz-c.md`.

## Unificação das duas fábricas (fonte única neste repo)
Pedido do Vitor em 29/11/2026 (T-0012). Este repositório e o quadro (`multiagente/`) são a **fonte única** de agenda, tarefas, diário e estado de publicação.

| Fábrica | Onde | Pode |
|---|---|---|
| **Original** (Grok / box, e GitHub Actions quando o canal está ativo em `estado/canal-dia/ATIVO.json`) | computador da fábrica + `fabrica-produzir` | produzir, enviar privado e publicar (únicos que enviam ao YouTube) |
| **Cloud-studio do ChatGPT** | repo privado `pixel-prosa-producao-privada` | só revisão e testes; **não** publica e **não** envia |

O executor cloud-studio permanece no repo privado, como auxiliar. A ponte é um **handoff de metadados sanitizados** (sem mídia, sem credenciais, sem conteúdo do repo privado, sem MCP):

Crie um JSON em `caixa-de-entrada/` com `acao: "handoff"`. Exemplo:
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
    "resumo": "Revisão do roteiro: fatos conferidos, sem problema grave.",
    "tarefa": "T-0012",
    "evidencias": ["https://github.com/Vitorgames23/fabrica-pixel-prosa-central/blob/main/PROTOCOLO.md"],
    "bloqueios": [],
    "canal_dia": {"codigo": 4, "estado": "PRIVADO"}
  }
}
```
Tipos: `revisao` · `teste` · `status` · `bloqueio` (auxiliares, permitidos mesmo com a trava canal-dia) · `proposta` · `ocupacao` (produção; recusados se canal-dia já estiver FEITO, PRONTO, PRIVADO ou GITHUB, em qualquer formato daquele canal/data). Deduplicação pela chave `canal:data:formato`. Schema e regras: `codigo/canal-pipeline/multiagente/docs/handoff-metadados.md`. O retrato conjunto aparece no painel (`fabrica-painel`, Pages + Netlify) em `data/fabricas.json`.

O sync aplica o handoff, grava o resultado em `caixa-de-entrada/resultados/` e exporta o retrato sanitizado em `estado/handoff.json`. Handoff com segredo, caminho do box, URL do repo privado, tema bloqueado (Roblox / GTA 6) ou mídia é recusado por inteiro.

## Proibido para todos
Vídeo de Roblox, GTA 6 (GTA VI), Faísca ou Free Fire (exceto a série do Faísca, hoje PAUSADA "aguardando nova versão");
apagar arquivos; mostrar/commitar segredos (tokens, senhas, cookies, chaves); mexer em vídeos/arquivos com a voz do Vitor,
em `/workspace/faisca-pesca*` ou no save do Godot do Vitor; imagem gerada por IA nos vídeos (só imagens reais/oficiais com crédito);
engajamento falso; pirataria; falar com outros bots; APIs pagas.
