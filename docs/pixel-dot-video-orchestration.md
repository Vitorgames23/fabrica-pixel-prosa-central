# Pixel Dot — ponte segura com a fábrica central

Status: documentação aditiva em branch de revisão. Não altera workflows, estado ou produção.

## Responsabilidades
- Pixel Dot (repositório privado): memória, regras, fila, validação e coordenação.
- TinyFish: pesquisa pública e navegação quando uma tarefa exigir; sujeito a saldo/créditos e autorização.
- Fábrica central: executor de produção já existente; permanece responsável por gameplay, renderização, áudio, QC e fluxo de publicação autorizado.
- ChatGPT: planeja, analisa, revisa e coordena durante a conversa.

## Integração por handoff
O Pixel Dot deve produzir apenas metadados sanitizados e pacotes editoriais. A comunicação com a fábrica central deve seguir o protocolo existente em `PROTOCOLO.md` e o esquema de handoff já mantido em `codigo/canal-pipeline/multiagente/docs/handoff-metadados.md`. Não enviar mídia, credenciais, tokens, cookies, modelos ou voz.

## Portões obrigatórios antes de vídeo
1. Tema permitido conforme regras da fábrica.
2. Fontes oficiais identificadas; fatos separados de teoria.
3. Direitos/licenças e créditos documentados.
4. Roteiro e plano de cenas revisados.
5. Áudio/narração e legendas validados.
6. QC do MP4 aprovado.
7. Estado privado preservado durante teste.

## Restrições invioláveis
- Não modificar `estado/canal-dia/ATIVO.json`, agenda, estado de publicação, workflows, scripts de produção ou secrets.
- Não disparar produção real, upload ou publicação.
- Não tocar V16/R9 nem resultados concluídos.
- Não adicionar serviços pagos, API keys, credenciais ou dependências de cobrança.
- Mudanças executáveis na fábrica central precisam de revisão do responsável pela fábrica antes de integração.

## Capacidade real
Esta ponte coordena e valida metadados; não executa sozinha a fábrica central. O TinyFish não renderiza vídeo. A produção de MP4 depende do executor existente e de autorização própria.
