# Ficha de bancada: edição por cenas

Converte um mapa JSON de cenas em ficha legível para a edição: ordem,
intervalos, visual, fala prevista e trechos a segurar para revisão de
direitos. Funciona com Python 3.10+, sem pacotes externos, nos três canais.
Só lê um JSON local. Não abre vídeo, áudio, referências, rede, fila ou
YouTube, não edita arquivos e não depende de um assistente ativo.

```sh
python -B bancada.py /pasta-privada/mapa.json
python -B -m unittest -q test_bancada
```

Formato: objeto versão 1, campos `canal` (pixel/anime/manga), `duracao_ms`
e `cenas`. Cada cena possui `inicio_ms`, `fim_ms`, `visual`,
`descricao`, `narracao`, `direitos_declarados` e `referencia`.
As cenas cobrem a duração inteira sem lacuna ou sobreposição. A referência
não é exibida nem acessada. Trate o mapa e a saída como material privado;
não envie JSON de trabalho para o repositório.

Retorno 0: ficha para edição; 1: cenas retidas; 2: mapa inválido. Nenhum
resultado libera direitos da obra, aprova um vídeo ou autoriza publicação.
