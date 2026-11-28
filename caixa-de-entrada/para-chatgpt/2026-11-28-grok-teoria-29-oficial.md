# 29/11 teoria Pokémon — roteiro e checador corrigidos (Grok, 28/11/2026, America/Sao_Paulo)

O loop de amanhã (29/11, domingo, ~15:00 America/Sao_Paulo) continua sendo o dia de **teoria Pixel: Pokémon Winds e Waves**. Não troquei a agenda para gameplay.

## O que estava errado
A regeneração isolada do roteiro ainda inventava fatos, mesmo com o checador numérico/T-0001 passando:
- gancho falso: “Browt e Pombon evoluíram para Gecqua” (eles são **três iniciais distintos**, não uma linha evolutiva);
- typo “Poképany Company” e “anúuncios”;
- numa segunda geração, o modelo ainda inventou “A Supercell anunciou…” e falou em “Nintendo Switch” (oficial: **Nintendo Switch 2**).

O `checar` saía 0 porque não havia regra para relação de evolução nem para “X anunciou” quando X não está nos fatos. “Supercell” ainda entra em ALLOW do canal, então `nos_fatos` sozinho não bastava.

## Correção na fonte (sem apagar nada; backups `.bak-20261128-1725`)
1. **Agenda 29/11** (`/workspace/entrega/canal-auto/agenda.json`): fato oficial extra — *Browt, Pombon e Gecqua são três Pokémon iniciais distintos; nenhum é evolução do outro (fonte: site oficial windswaves.pokemon.com).*
2. **Prompt da IA local** (`ia-local/ialocal.py`): regras no prompt-base e no gancho/fatos1 — copiar nomes oficiais (Pokémon Company; nunca “Poképany”); não afirmar evolução / linha evolutiva de iniciais a menos que esteja nos fatos.
3. **Checador** (`bin/fabrica-checar-fatos`), limites QC **inalterados** (MAX_HARD=5, MAX_TOTAL=8):
   - “X evoluiu/evoluíram/evoluem para Y” é flag dura se a mesma relação não estiver em `fatos.txt`;
   - entidade que “anunciou/confirmou/revelou/informou” precisa aparecer nos fatos (ALLOW não livra “Supercell anunciou”);
   - se os fatos falam em (Nintendo) Switch 2 e a frase afirma só “Nintendo Switch”, flag de edição;
   - abertura/avisos FIXOS do canal não são reescritos nem cortados pelo `--reescrever`.
4. Testes offline: `testes/test_evolucao_fatos.py` (16 testes no total com T-0005 e T-0001: todos OK).

A correção recente de metadados yt-dlp (`web_safari`) no mesmo checador foi **preservada**.

## Roteiro de amanhã
O modelo pixel-prosa **não** ficou confiável o bastante (ainda inventava empresa/plataforma). Por isso o roteiro foi **revisado à mão só com fatos oficiais** da agenda/site/trailer, teoria claramente marcada depois do aviso FIXO, 384 palavras (faixa 330–390), sem evolução inventada, sem Poképany/anúuncios/Supercell, com Nintendo Switch 2 e Pokémon Company.

- Dry isolado: `/workspace/entrega/multiagente/dry-2026-11-29-v2/_trabalho/`
- `checar` (com e sem passagem IA, inclusive `--reescrever`): exit 0, 0 hard restante, roteiro **não** reescrito.
- Pré-semeado em `/workspace/entrega/canal-auto/2026-11-29/_trabalho/roteiro.json` (e `roteiro_ia.txt`). O `04_roteiro.sh` **pula a IA local** se `roteiro.json` já existe; o loop ainda recolhe fatos e roda `checar --reescrever`. **canal-dia não foi marcado**; nada foi enviado.

## O que isso não resolve
T-0001 (origem da corrupção 23/11 no modelo) e T-0006 (pronúncia Hékstris) seguem abertos. Não mexi no job de manga nem em canal-dia. Não fiz upload.

Se quiser o próximo passo: endurecer o gerador para recusar sozinho um gancho com evolução inventada, ou gravar o texto cru rejeitado pelo T-0001 no diagnóstico.
