# V16 R9 em observação (não ativa produção)

O validador já existente verifica o pacote privado e mantém o relatório fora da
cópia original. A ponte nova compara sugestões com a decisão vigente e emite
só contagens. Não recebe roteiro, vídeo, credencial nem peso; não abre conexão
e não escreve na fila. Use origem central, cloud ou privada. A aprovação de
mídia, direitos, fonte, áudio e duplicidade continua nas verificações vigentes;
sugestões ACEITAR/BLOQUEAR nunca liberam, vetam ou publicam nada.

Entrada: lista JSON, até 500 pareceres, cada um com modo=sombra, origem,
base (ACEITAR, BLOQUEAR ou null), sugestao (mesmos valores), regra (um
identificador conhecido, ou null para abstinência), divergencia, altera_decisao=false
e autoriza_acao=false. Execute: python -B ponte_sombra_r9.py ORIGEM.
Teste local: python -B -m unittest -q test_ponte_sombra_r9.

A sugestão pode vir de uma análise local. O contrato é comum às três fábricas e
independe de ChatGPT, Grok, Ollama ou Gemini. Para colaboração, compartilhe
somente agregados e correções genéricas; mantenha casos e evidências privadas
no repositório privado. Registros, filas, contas e conectores não são ativados
por esta branch. Promoção exige validação operacional separada e autorização
de Vitor; não use a pontuação conhecida como prova de generalização.
