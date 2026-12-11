# Executar a revisão conjunta nos três canais

Em Linux x86-64, com Python 3.11+, curl, tar e zstd: `python -B preparar_dupla.py /caminho/local/privado`. Isso baixa aproximadamente 6,1 GB dos fornecedores e verifica hashes dos arquivos. Use diretório dedicado e não coloque mídia ou chaves nele. Sem Debian remoto, serviços pagos ou sudo.

`bash rodar_dupla.sh /caminho/local/privado` liga por instantes o Ollama 0.40.22 em loopback e gera uma ficha de ensaio para cada canal: jogos, anime e mangá. Em cada ficha, os dois modelos analisam o mesmo trecho e trabalham como um único revisor. Qwen e DeepSeek são carregados um por vez. O serviço para ao finalizar. Nenhuma ficha autoriza publicação; não liga um serviço 24 h, não toca na fila original nem usa mídia real. Se a máquina for reiniciada ou trocar, valide se o cache foi mantido antes do próximo ensaio.

Aprendizado anterior: em seis casos sintéticos, Qwen acertou cinco categorias e DeepSeek duas. O consenso ocorreu em apenas uma das seis. Por isso, mantenha revisão humana mesmo quando concordarem.
