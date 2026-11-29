# Evidência do dry-run T-0012 (29/11/2026, horário de Brasília)

Nenhum upload real. ATIVO.json, `fabrica-produzir` e `fabrica-publicar` não foram alterados. Loops do box não foram parados.

## Testes

```
python3 -m unittest testes.test_unificacao_fabricas -v
```

25 testes, todos OK, em 0,075 s. Cobertura:

- handoff válido aceito e sanitizado
- recusa de segredo, caminho do box, MCP, URL do repo privado, Studio, tema bloqueado, campo extra e mídia
- trava canal-dia: `proposta`/`ocupacao` bloqueadas em PRIVADO ou GITHUB, livres em PENDENTE; a trava vale para qualquer formato do canal/data
- auxiliar (`revisao`) permitido com a trava; duplicata idêntica recusada; avanço de estado permitido
- `dry_run=True` não escreve no disco
- exportação pública só com metadados sanitizados
- retrato do painel junta as duas fábricas; em 29/11 o Pixel fica no box; em 30/11 o Pixel passaria ao GitHub Actions (só consulta de ATIVO.json, arquivo intacto)

## Montagem do painel (igual ao `fabrica-painel`)

Comando: `painel_dados.py --src netlify/fabrica-app --estado <cópia> --out /tmp/painel-unif-dry`

Resultado: `index.html`, `data/status.json`, `data/fabricas.json` e `.nojekyll` presentes. Checagem do workflow passou:

- fábricas `original` (publica=true) e `chatgpt-auxiliar` (publica=false)
- executores em 29/11: pixel=box/PRIVADO, anime=box/PENDENTE, manga=box/PENDENTE
- sem padrões de segredo, `/home/box`, Roblox, GTA 6 ou MCP local no JSON do painel
- ATIVO.json da cópia idêntico ao original

## Bloqueios confirmados no teste

- proposta de produção quando canal-dia é 4 (PRIVADO) ou 5 (GITHUB)
- segunda proposta na mesma chave `canal:data:formato`
- revisão idêntica já aberta na mesma chave
- qualquer handoff com segredo, mídia, caminho privado ou tema bloqueado
