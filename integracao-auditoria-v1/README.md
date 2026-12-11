# Revisão em observação • Pixel Prosa

Triagem local, comum às bases Central, Cloud e Privada. Não substitui o pipeline, os 110 testes em execução, a revisão humana nem um inventário real. Não lê contas, não usa IA paga, não posta, não muda a fila. Não recupera mídia sem cópia de origem. O diagnóstico deve operar em uma pasta privada, com exportações revisadas e checksums conferidos pela fonte. Nenhum arquivo de vídeo ou manifesto real deve entrar neste repositório por causa deste kit.

## Fluxo

1. O responsável por cada base exporta seu histórico local e o confere com a origem; só marca um canal confirmado se a lista for completa. Um arquivo ausente, desatualizado ou incompleto mantém o candidato retido.
2. O editor entrega o MP4 final e o manifesto com as revisões explícitas. Cada revisão se refere ao SHA-256 dos mesmos bytes. O kit confere o hash do vídeo final em leitura e não presume direito de uso ou áudio limpo apenas por existir MP4.
3. A triagem compara as três bases: arquivo idêntico, título normalizado, mesma obra e pauta; gameplay do mesmo jogo também fica retido, mesmo que o título ou o canal mudem. A pausa do Dino vale para candidatos de gameplay no Pixel, inclusive aliases. Obras de análise podem receber uma pauta nova.
4. Código de saída 0 = candidato encaminhável à revisão humana, nunca autorizado a postar; 3 = retenção; 2 = entrada inválida. Todos os resultados negam produção, envio e publicação.

## Contrato v1

Inventário: objeto com `schema: 1`, `base` (`central`, `cloud` ou `privada`), `coletado_em` (ISO 8601 com fuso), `canais_confirmados` e `registros`. Não fabrique histórico vazio. Há tolerância de relógio de 5 minutos e validade máxima de 36 horas desde a coleta.

Registro: `id`, `canal` (`pixel`, `anime` ou `manga`), `formato` (`short` ou `longo`), `tipo` (`gameplay`, `analise`, `recap` ou `noticia`), `obra`, `tema`, `titulo`, `estado` (`privado`, `publicado`, `pendente` ou `cancelado`), `mp4_sha256` (pode ser nulo somente no histórico). A obra e o tema devem ser chaves editoriais distintas, não formadas a partir do título sozinho. Hash igual detecta bytes iguais, não edições parciais. Casos ambíguos devem receber revisão manual.

Candidato: registro pendente com `mp4_sha256` e `revisao`. O mapa de revisão contém `narração`, `direitos`, `imagem`, `legendas` e `render`, cada um com `status: "conferido"` e o hash do MP4. Narração inclui `vozes_principais: 1` e `sobreposicao: false`, resultados de checagens separadas; uma trilha com duas falas misturadas não atende. Atestados devem ser preenchidos por quem conferiu. Um hash verifica integridade, não autentica o responsável; use apenas cópias confiáveis. O kit ainda não coleta snapshots nem substitui OCR, escuta ou análise audiovisual.

```bash
python -B revisao.py --agora '2026-12-11T14:00:00-03:00' \
  --mp4 copia.mp4 --candidato candidato.json HASH_CONFERIDO \
  --inventario central.json HASH_CENTRAL \
  --inventario cloud.json HASH_CLOUD \
  --inventario privada.json HASH_PRIVADA
python -B -m unittest -q test_revisao
```
