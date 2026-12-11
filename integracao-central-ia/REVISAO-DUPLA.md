# Revisão conjunta Qwen e DeepSeek (observação)

Qwen 3.5 4B e DeepSeek-R1 1,5B são dois modelos separados, não uma fusão de pesos. Rodam um depois do outro no Ollama 0.40.22 local, mantendo o uso de memória limitado a um modelo de cada vez. O Qwen 2.5 0,5B anterior fica disponível para a comparação, sem mudar o fluxo original.

Com os dois modelos instalados e servidor exclusivo em `127.0.0.1:21434`: `python -B parecer_duplo.py --porta 21434 < trecho-ficticio.txt`. Use apenas texto curto autorizado. O comando consolida categorias, mas conserva os dois pareceres e não confunde “nenhum” com aprovação. Se discordarem ou se um estiver indisponível, dados incompletos ou inválidos retornam código 2 e revisão humana. A concordância também exige revisão humana; nada vai ao YouTube nem à fila original.

`python -B comparar_modelos.py qwen3.5:4b --comparar` e `python -B comparar_modelos.py deepseek-r1:1.5b --comparar` usam os mesmos seis casos sintéticos. A pontuação mede a categoria esperada, não qualidade editorial geral. `python -B -m unittest -q test_comparar_modelos test_parecer_duplo` roda 13 testes sem servidor. Este módulo é opcional e não liga Ollama 24 horas.
