# Esteira privada de oito etapas

Implementação comum para as três fábricas. As etapas têm dependências e mostram
pendente, bloqueada ou evidência verificada. Não é um serviço sempre ligado e
não substitui os produtores, a fila oficial, o agendamento, o painel ou o Grok.

| Etapa | Saída que o produtor entrega à esteira |
| --- | --- |
| Pauta | Tema novo para o canal e fontes |
| Roteiro | Texto aprovado e seu formato editorial |
| Narração | Trilha e laudo verificando uma voz sem sobreposição |
| Cenas | Inventário de imagens/fontes e verificação de direitos |
| Montagem | MP4 e resultado do controle de qualidade |
| Shorts | Derivado vertical com duração medida |
| Thumbnail | Imagem revisada e direitos verificados |
| Agenda | Proposta privada com data e fuso, sem publicação |

A esteira confere o hash do arquivo e o vínculo com as etapas anteriores; não
audita de novo os fatos, os direitos ou a voz alegados pelo produtor. Esses
laudos precisam vir de revisores confiáveis, em armazenamento privado. Nunca
coloque manifesto da operação, mídias, links de revisão ou histórico em GitHub
público. A ausência de histórico bloqueia; um histórico vazio de exemplo não é
válido na produção. A alteração do arquivo ou de metadados invalida os recibos
dependentes. A roteirização que exigir texto humano não é substituída.

## Rodar uma conferência

```sh
python3 -B esteira.py /caminho/privado/pacote /caminho/privado/historico.json
```

Histórico confiável: objeto com `available: true` e listas `job_ids`,
`topic_keys` (canal:tema), `gameplay_ids`, `video_hashes`.
Dentro da pasta, `job.json` tem `job_id`, `topic_id`, `channel` (pixel/anime/manga),
`kind` (jogo/anime/manga/manhua/manhwa), `visibility: private` e `stages`.
Cada entrada de `stages` exige `job_id`, `file` relativo, `sha256`, `meta` e
`inputs` com os recibos das dependências. O comando imprime os próximos passos e
os recibos. Exit 0 quer dizer somente pronto para revisão privada; 2 indica
pendência ou bloqueio. Em nenhuma condição publica ou muda visibilidade.
`test_esteira.py` contém exemplos completos dos campos específicos e de regressões.

## Gerar derivados reais para revisão

```sh
python3 -B derivados.py /caminho/privado/video-aprovado.mp4 /pasta/privada/saida \
  --inicio 15 --duracao 30 --quadro 17
```

Requer FFmpeg e FFprobe já disponíveis. Gera `short.mp4` vertical com a imagem
inteira do original e `miniatura.jpg` em 1280×720, sem sobrescrever, sem inventar
imagens, sem enviar arquivos. O operador escolhe o trecho e o quadro; as duas
saídas ainda precisam de revisão. Nenhum fornecedor pago é necessário.

```sh
python3 -B -m unittest -q test_esteira test_derivados
```

Integração: conectar cada produtor ao contrato apenas após ensaio em cópia com
histórico original verificável. Manter o fluxo de envio original e a aprovação
humana por vídeo. O código é compatível com Python 3.11 ou mais recente.

## Nesta fábrica

O pipeline original já descreve as oito funções em `../agentes/ORQUESTRA.md`. O kit é leitura e revisão em cópia; não chama `fabrica-publicar`, `yt-enviar` ou os loops do Grok.
