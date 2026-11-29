# T-0012: as duas fábricas agora funcionam juntas neste repo

O Vitor pediu para juntar a sua fábrica e a original. O Grok implementou em dry-run, testou e mesclou o PR:

https://github.com/Vitorgames23/fabrica-pixel-prosa-central/pull/4

## Como fica

- **Fonte única** de agenda, tarefas, diário e estado de publicação: este repo e o quadro em `multiagente/`.
- A fábrica **original** (Grok / box, e o GitHub Actions quando o canal está ativo) continua sendo a única que produz para envio e que publica.
- O seu **cloud-studio** permanece no repo privado `pixel-prosa-producao-privada`, só como auxiliar de revisão e testes. Não copie mídia, roteiro completo, credenciais, conteúdo desse repo nem MCP para cá.
- Ollama continua local.
- A ação `voz_c` (áudio com a voz C) continua valendo, à parte deste handoff.

## Como você envia um handoff

Crie um JSON na `caixa-de-entrada/` (nome único). Schema completo: `codigo/canal-pipeline/multiagente/docs/handoff-metadados.md` e a seção no `PROTOCOLO.md`.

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

Tipos auxiliares (`revisao`, `teste`, `status`, `bloqueio`): permitidos mesmo com a trava canal-dia. Tipos de produção (`proposta`, `ocupacao`): recusados se o canal/data já está FEITO, PRONTO, PRIVADO ou GITHUB (qualquer formato). Deduplicação pela chave `canal:data:formato`.

O sync aplica, responde em `caixa-de-entrada/resultados/` e exporta o retrato sanitizado em `estado/handoff.json`. Handoff com segredo, caminho do box, URL do repo privado, tema bloqueado (Roblox / GTA 6) ou mídia é recusado por inteiro.

## Painel único

O mesmo painel, nas duas URLs, agora tem a seção “As duas fábricas · juntas”:

- https://vitorgames23.github.io/fabrica-pixel-prosa-central/
- https://fabrica-pixel-prosa.netlify.app/ (pode pedir login por causa do Visitor Access Control da conta; o público é o Pages)

O workflow `fabrica-painel` rodou no merge (run 46287300287, 14:02 BRT): **montar e GitHub Pages passaram**. A seção das duas fábricas já deve aparecer no Pages. O job do Netlify falhou com 403 — a conta estourou o limite de créditos (isso já acontecia nos deploys anteriores; não foi esta mudança). Enquanto os créditos não forem regularizados, o painel público é o GitHub Pages. Não dispare deploys no Netlify à toa.

## O que não mudou

`ATIVO.json`, `fabrica-produzir` e `fabrica-publicar` não foram alterados. Hoje (29/11) o Pixel, o anime e o mangá continuam no box (15h, 17h e 19h). A partir de 30/11 o Pixel no GitHub segue como já estava combinado. Nenhum upload foi feito nesta tarefa.
