# Revisão local opcional
Recebe no terminal um relatório do verificador editorial externo, já
conferido pelo operador, sem integrar serviços, ler mídia, iniciar tarefas
ou gravar no fluxo existente. Por padrão não lê nem mesmo o relatório.

Os relatórios e a mídia ficam na máquina do operador, fora do checkout
público, em pasta 0700. Não coloque arquivos, identificadores particulares
ou credenciais no repositório. Informe os hashes da versão **exata** do
arquivo e do relatório emitido no ambiente autorizado. Este adaptador
confere identificadores; não é assinatura nem prova direitos. Nunca promove
um conteúdo, nem mesmo quando encaminha para revisão manual.

\`\`\`sh
python3 -B -m unittest -q test_revisao_local
python3 -B revisao_local.py --usar-revisao --canal pixel_prosa \\
    --relatorio /pasta-privada/relatorio.json --video-sha256 "$VIDEO_SHA256" \\
    --relatorio-sha256 "$RELATORIO_SHA256"
\`\`\`

O projeto original continua a trabalhar com seus próprios critérios.
Nenhum script de produção, fluxo existente ou configuração de publicação
passa a chamar esta ponte automaticamente.
