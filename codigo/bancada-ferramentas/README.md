# Bancada Python opt-in

Kit de ferramentas auxiliares, sem integração automática na produção. Python 3.12/Linux x86-64 é o ambiente em que os pinos de topo foram verificados.

- `python bancada.py plano`: lista os pinos sem instalar.
- `python bancada.py verificar [--perfil licencas-pesado]`: confere pinos no Python atual.
- `python bancada.py preparar --destino /tmp/pixel-bancada-NOVA --wheelhouse /caminho/wheels`: instala em ambiente novo, exclusivamente com wheels fornecidos localmente e sem usar índices. ScanCode fica à parte com `--perfil licencas-pesado` e outro destino.

Os pinos são das dependências diretas. Para reproduzir a árvore completa, preserve uma wheelhouse confiável com dependências transitivas e checksums. Wheels ausentes bloqueiam a instalação, sem rede ou build a partir de código. A bancada não ativa os binários globalmente e não autoriza uso de mídias, promoções ou uploads. Ferramentas de análise não substituem revisão humana.
