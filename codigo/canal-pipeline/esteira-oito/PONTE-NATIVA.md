# Ponte nativa em modo sombra

O adaptador lê saídas já produzidas. Não executa produtores, envia, altera agendas
ou cria novos registros. Rodar em cópia privada:
```sh
python3 -B ponte_nativa.py central /copia/privada/_trabalho
python3 -B ponte_nativa.py cloud /copia/privada/saidas
python3 -B ponte_nativa.py privada /copia/privada/previa
```
Central: lê short_pt-BR.mp4 e qa.json. Checa tamanho, duração, trilhas e QA
visual; timeout não conta como sucesso. Cloud e Privada: lê preview.mp4 e
report.json; prévias técnicas e de revisão não passam à Agenda. Nenhum laudo
isolado confirma direitos, edição ou autorização. Para conciliar candidato
Central, passe juntos --package e --history, ambos privados. A montagem deve
selar o SHA-256 do MP4 e o do laudo no campo meta.native_report_sha256. O
histórico original verificado é obrigatório; não o substitua por um histórico
vazio. Retorno 2 é retenção ou prévia, nunca publicação.

Testes: python3 -B -m unittest -q test_esteira test_derivados test_ponte_nativa
