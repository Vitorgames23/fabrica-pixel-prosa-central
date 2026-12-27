# Trava compartilhada da Super Fábrica

Usa a mesma regra para Pixel Prosa, anime e mangá. Compara identidade canônica do trecho e SHA-256 do roteiro, material de origem e MP4 (quando a mídia existe). Título e canal diferentes não liberam trechos iguais. Não é reconhecimento visual nem decide direitos de uso.

A revisão exige três inventários verificados (`grok`, `historico_privado`, `youtube_tres_canais`), cada um cobrindo os três canais, com menos de 24 horas e SHA-256 confirmado por fonte independente. Inventários e candidatos ficam no ambiente privado, fora do GitHub público. As ferramentas não geram os históricos nem concedem autorização de envio. Um registro repetido é retido mesmo se outro inventário faltar.

Formato do candidato: `canal`, `segmento_id`, `roteiro_sha`, `origem_sha`, `mp4_sha`. Inventário: `schema: 1`, `fonte`, `completo: true`, `canais: [pixel, anime, manga]`, `gerado_em` ISO 8601 com fuso, `videos` no formato do candidato. Use a mesma identidade de trecho entre produtores. SHA do roteiro é UTF-8 do texto sem espaços externos; origem é do material utilizado. Status sem coincidência só significa ausência de correspondência nesses inventários.

Use `super-fabrica conferir-repeticao --candidato ... --fonte NOME CAMINHO SHA ...` para conferir uma proposta isoladamente. Não altera os fluxos automáticos originais. Saída 2 significa retenção.
