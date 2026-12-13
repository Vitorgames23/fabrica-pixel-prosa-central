# Versões candidatas • Super Fábrica Pixel Prosa

Este mesmo pacote é preparado para Central/Grok, Cloud Studio e Produção Privada. Instala somente em pasta nova escolhida, no Linux x86_64. Não altera PATH global, arquivos anteriores, agenda, autenticação, modelos, privacidade ou publicação.

| Ferramenta | Versão candidata | O que mudou ou foi verificado |
| --- | --- | --- |
| FFmpeg / FFprobe | n9.1-34-g0cad0744d7-20261212, compilação da série 9.1 | A série 9.1 inclui novidades nos protocolos HTTP e filtros. A produção continua exigindo H.264/AAC; esse formato passou no ensaio. [FFmpeg](https://ffmpeg.org/) |
| Blender | 5.3.1 | Atualização da série 5.3, que traz melhorias de escultura e cor. O teste abriu a cena padrão sem interface; não converteu projetos antigos. [Blender](https://www.blender.org/releases/5-3/) |
| Godot | 4.8 estável | Editor destaca erros e avisos com mais precisão. Um script GDScript executou sem interface; projetos existentes não foram migrados. [Godot](https://godotengine.org/releases/4.8/) |
| GitHub CLI / yt-dlp | 2.107.0 / 2026.12.12 | Executáveis verificados no laboratório. Nenhum comando autenticado, download de vídeo ou alteração de canal. [GitHub CLI](https://github.com/cli/cli/releases/tag/v2.107.0) e [yt-dlp](https://github.com/yt-dlp/yt-dlp/releases/tag/2026.12.12) |
| Piper / Whisper.cpp | 1.9.1 / 1.9.6 | Piper 1.9.1 é uma revisão de manutenção; Faber gerou WAV no ensaio. O Whisper novo transcreveu localmente, mas tanto o anterior como o novo erraram a mesma frase com o modelo Tiny. Não é ganho de precisão comprovado. [Piper](https://github.com/OHF-Voice/piper1-gpl/releases/tag/v1.9.1) e [Whisper.cpp](https://github.com/ggml-org/whisper.cpp/releases/tag/v1.9.6) |
| SDK Android | API 36 r02 / Build Tools 37.0.0 | Compilação e alinhamento de um APK de teste, sem instalar no celular nem trocar o APK de produção. [SDK Android](https://developer.android.com/about/versions/16/setup-sdk) |
| Ollama | 0.40.22 (mantido) | Não foi necessário trocar o executável. Nenhum modelo ou peso foi substituído, baixado ou treinado. [Ollama](https://github.com/ollama/ollama/releases/tag/v0.40.22) |

## Validação e adoção
- Primeiro, bata a integridade local com os 7 testes: `python -B -m unittest -q test_preparar`.
- Em uma máquina de teste Linux x86_64, baixe um grupo por vez com `python -B preparar.py --componente midia --destino ./candidato-midia`. A pasta não pode existir. Use `--help` para as outras opções. O catálogo do Google fornece SHA-1 para os dois ZIPs de Android; os demais pacotes têm SHA-256. Se a URL rotativa do FFmpeg retornar arquivos diferentes, a checagem deve reter; nunca aceite novo conteúdo sem rever a versão, o hash e testar.
- Valide o candidato em cópia sem a fila real: `unshare -Urn -- python -B ensaio_midia.py --candidato ./candidato-midia`. Não há acesso a YouTube, chaves, upload, fila ou modelos nessa validação.
- Para voz, use um ambiente Python isolado e instale as versões fixadas em `voz_candidata` do manifesto; não atualize o Python do fluxo ativo. Os pacotes de voz são candidatos registrados, não são baixados por `preparar.py`. Continuam pendentes provas de pronúncia e legendas em amostras privadas autorizadas; o Tiny não aprova áudio.
- Antes de promover em qualquer fábrica: validar arquitetura, espaço, versão anterior, render e voz com material autorizado, legendas, deduplicação, qualidade e a trava de publicação privada. Onde houver Android ou Godot, validar no aparelho/projeto antes de substituir. O computador original do Grok ainda não foi validado com este kit. Nenhuma mudança precisa atingir os três ambientes de uma vez.
- Retorno: basta não selecionar o candidato; este pacote não altera o ambiente ativo, não dispara ações e não grava na produção.

Evidência: 62 testes regressivos passaram no laboratório anterior com os executáveis novos no PATH; nesta rodada, 7 testes do preparador passaram e um FFmpeg recém-baixado com hash conferido renderizou, mediu e decodificou H.264/AAC sintético. Isso não comprova atualização em produção.
