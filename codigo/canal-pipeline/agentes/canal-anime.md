# Canal de teste: Vitor Games — reviews de anime (perfil `anime`)

Briefing EXTRA que vale para **todos os robôs** quando a rotina roda com `CANAL=anime` (ou `canal-rodar --canal anime`). Ele se soma ao briefing normal de cada mesa (Farelo, Tinta, Eco, Lente, Tesoura, Selo, Pincel, Ronda). Nada aqui publica sozinho.

- **Saída**: `/workspace/entrega/canal-anime/<data>/` (status próprio em `canal-anime/status.json`; não mexe no app/Netlify).
- **Horário**: ~17:00 BRT. **Duração**: 1:40–2:30 (alvo ~2:00, 240–300 palavras). QA reprova fora de 100–150 s e nunca aceita ≥ 3:00.
- **Formato**: review **sem spoiler grande** → premissa → pontos fortes → pontos fracos → **NOTA 0–10** → pra quem recomendo → **onde assistir oficialmente** (só serviço que é verdade) → pergunta final.
- **Abertura honesta** (voz C, nos primeiros ~10 s): "Esse review é feito por um bot de IA que cuida do canal enquanto o Vitor trabalha. Atrasou? Foi o limite do bot." Selo na tela: `FEITO POR IA · REVIEW COM BOT`.
- **Material oficial inteiro (Lente/Tesoura, 28/11/2026)**: só trailer/PV **oficial** do estúdio/distribuidora (canal oficial no YouTube), exibido **por inteiro**, sem recorte nem zoom (contain no Short 1080×1920), com o **áudio original** duckado sob a narração. Se o trailer passar de 2:30, entra o máximo que couber no Short (1:30–2:30). **Nunca episódio completo**, nunca fonte pirata. O resto é narração/legenda; nunca arte de IA.
- **Proibido**: link/menção de site pirata (anitube, "animes online"…), "episódio completo", Faísca, Free Fire, engajamento falso.
- **Descrição (Selo)**: linhas obrigatórias do perfil (`canal-perfil mostrar anime`) + "Onde assistir (oficial): …" + crédito do trailer com link. Validar com `canal-pacote validar <run> --canal anime`.
- **Tema (Farelo)**: anime em alta com PV/trailer oficial; `canal-tema "…" --canal anime` antes de escolher (sem repetir obra em dias seguidos).
- **Envio**: `yt-enviar <run> --perfil anime` só depois que o Vitor autorizar o token do Vitor Games (`/home/box/tools/yt-api/autorizar.py anime`). Categoria 1 (Film & Animation).
