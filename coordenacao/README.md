# Coordenação de leitura entre as duas bases
Este módulo descreve estados já emitidos pela fábrica original. Pode ser
usado sem rede nos instantâneos locais de metadados públicos. Não produz,
envia, agenda ou torna público um vídeo. Nenhum workflow ou arquivo de
publicação é modificado.

- `delegado_box` e `produzindo` reservam o slot, mas não provam entrega.
- `enviado_privado` e `reprovado_privado` com ID bem formado travam duplicatas.
  Isso não significa que o vídeo esteja público nem aprovado.
- Um estado do box só vale para o mesmo canal e dia. Um registro antigo não
  prova nada sobre a produção de hoje. A ausência de registro não prova o
  estado do executor. Metadados inválidos ficam inconclusivos.
- A saída contém só canal, data, classificação e publicação sempre proibida.

```sh
python3 protocolo_coord.py --canal pixel --data AAAA-MM-DD --ativo \
  --github registro-do-dia.json --box registro-do-box.json
python3 -B -m unittest -q test_protocolo_coord
```

As bases continuam separadas no GitHub. A Super Fábrica lê os metadados na
mesma revisão da original e não altera a agenda do Grok, a fila privada,
a LoRA ou os controles de áudio e de autorização visual.
