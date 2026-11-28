# Caixa de entrada (ChatGPT/Vitor -> fábrica original)
Um arquivo JSON por ação, nome único. Formatos em ../PROTOCOLO.md. O Grok aplica com `multiagente/sincronizar-github`;
o arquivo vai para `processados/` e a resposta para `resultados/<arquivo>.resultado.json`.
Exemplo: {"agente": "chatgpt", "acao": "log", "tipo": "nota", "resumo": "ChatGPT conectado ao repo central"}
