#!/home/box/canalenv/bin/python3
"""AGENDA: escreve /workspace/entrega/canal-auto/agenda.json com os próximos 7 dias de Shorts.
- 15:00 America/Sao_Paulo (BRT); temas variando entre teorias de trailers, Minecraft, Roblox e jogos de celular;
- nunca Faísca (nem Free Fire, que é o conteúdo com a voz real do Vitor);
- não repete o que já está em historico.md, nem o mesmo jogo/categoria em dias seguidos.
Uso: 13_agenda.py [--inicio AAAA-MM-DD] [--dias 7]   (padrão: começa amanhã)
São SUGESTÕES de pauta: a rotina confere os fatos no dia antes de gravar.
"""
from __future__ import annotations
# 21/11/2026: Pixel Prosa agora é SÓ gameplay -> a agenda vem do gameplay/agenda-gameplay
import json as _j, os as _o, subprocess as _sp, sys as _s
try:
    _fmt = _j.load(open("/home/box/tools/canal-pipeline/perfis/pixel.json", encoding="utf-8")).get("formato")
except Exception:
    _fmt = None
if _fmt == "gameplay" and _o.environ.get("CANAL", "pixel") == "pixel" and not _o.environ.get("CANAL_SMOKE"):
    _args = [a for a in _s.argv[1:]]
    _s.exit(_sp.call(["/home/box/tools/canal-pipeline/gameplay/agenda-gameplay", *_args]))

import json, os, re, sys, tempfile, unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

BASE = Path(os.environ.get("CANAL_AUTO", "/workspace/entrega/canal-auto"))
HIST = BASE / "historico.md"
SAIDA = Path(os.environ.get("CANAL_AGENDA", str(BASE / "agenda.json")))
PROIBIDO = re.compile(r"fa[ií]sca|free ?fire", re.I)
DIAS_PT = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]

CATS = ["trailer", "minecraft", "roblox", "celular"]
NOME_CAT = {"trailer": "Teoria de trailer", "minecraft": "Minecraft", "roblox": "Roblox", "celular": "Jogo de celular"}
# (jogo, tema, palavras-chave para checar repetição no histórico)
POOL = {
    "trailer": [
        ("GTA 6", "Teoria: os detalhes escondidos nos trailers de GTA 6", ["gta"]),
        ("Pokémon", "Teoria: as pistas do próximo Pokémon nos trailers recentes", ["pokemon", "pokémon"]),
        ("Trailer em alta", "Teoria: o easter egg que ninguém viu no trailer mais comentado da semana", ["trailer em alta"]),
        ("Hollow Knight Silksong", "Teoria: o que os trailers de Silksong contam sobre a Hornet", ["silksong"]),
        ("Nintendo Direct", "Teoria: o que a Nintendo escondeu no último Direct", ["nintendo direct"]),
    ],
    "minecraft": [
        ("Minecraft", "Minecraft: o nome oficial do drop de inverno (revelado no MCC de 15/11) e o que muda", ["nome oficial do drop"]),
        ("Minecraft", "Minecraft: a teoria dos Illagers, por que eles odeiam os aldeões?", ["illager"]),
        ("Minecraft", "Minecraft: a história dos Piglins e do Nether em 50 segundos", ["piglin"]),
        ("Minecraft", "Minecraft: os segredos do End que quase ninguém sabe", ["end city", "segredos do end"]),
        ("Minecraft", "Minecraft: Herobrine, de onde veio a lenda?", ["herobrine"]),
    ],
    "roblox": [
        ("Roblox", "Roblox: a teoria por trás do jogo que está bombando na semana", ["bombando na semana"]),
        ("Roblox Doors", "Roblox Doors: quem é a Figure de verdade? (teoria)", ["doors", "figure"]),
        ("Roblox Brookhaven", "Roblox Brookhaven: 3 segredos escondidos no mapa", ["brookhaven"]),
        ("Roblox", "Roblox: a lenda do Guest 666 explicada", ["guest 666"]),
        ("Roblox Piggy", "Roblox Piggy: a teoria da infecção", ["piggy"]),
    ],
    "celular": [
        ("Clash Royale", "Clash Royale: teoria, o Rei é o vilão da história?", ["clash royale"]),
        ("Brawl Stars", "Brawl Stars: de onde vieram os Brawlers? (teoria)", ["brawl stars"]),
        ("Subway Surfers", "Subway Surfers: o segredo do inspetor e do cachorro", ["subway surfers"]),
        ("Stumble Guys", "Stumble Guys: segredos dos mapas que pouca gente viu", ["stumble guys"]),
        ("Jogo de celular em alta", "Celular: o jogo que mais cresceu na semana, vale a pena?", ["cresceu na semana"]),
    ],
}

def norm(t):
    return unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()

def ler_historico():
    if not HIST.is_file():
        return "", []
    txt = HIST.read_text(encoding="utf-8")
    linhas = [l for l in txt.splitlines() if re.match(r"\|\s*20\d\d-\d\d-\d\d", l)]
    return norm(txt), linhas

def cat_da_linha(l):
    n = norm(l)
    for c in ("minecraft", "roblox"):
        if c in n:
            return c
    if any(k in n for k in ("clash", "brawl", "subway", "stumble", "celular", "mobile")):
        return "celular"
    return "trailer"

def main(argv):
    ini = date.today() + timedelta(days=1)
    dias = 7
    if "--inicio" in argv:
        ini = date.fromisoformat(argv[argv.index("--inicio") + 1])
    if "--dias" in argv:
        dias = int(argv[argv.index("--dias") + 1])
    hist, linhas = ler_historico()
    ultima_cat = cat_da_linha(linhas[-1]) if linhas else None
    # rotação fixa por data (estável entre execuções)
    cats = [CATS[(ini + timedelta(days=i)).toordinal() % 4] for i in range(dias)]
    if ultima_cat and cats and cats[0] == ultima_cat and len(cats) > 1:
        cats[0], cats[1] = cats[1], cats[0]
        # garante que a troca não criou repetição em seguida
        if len(cats) > 2 and cats[1] == cats[2]:
            pass  # rotação de 4 nunca repete vizinhos
    usados = set()
    itens = []
    for i, cat in enumerate(cats):
        d = ini + timedelta(days=i)
        escolha = None
        for jogo, tema, chaves in POOL[cat]:
            if tema in usados or PROIBIDO.search(tema + jogo):
                continue
            if any(norm(k) in hist for k in chaves):
                continue  # já saiu no histórico
            escolha = (jogo, tema); break
        if not escolha:
            escolha = (NOME_CAT[cat], f"{NOME_CAT[cat]}: o assunto em alta do dia (pesquisar na hora)")
        usados.add(escolha[1])
        itens.append({
            "data": d.isoformat(), "dia_semana": DIAS_PT[d.weekday()],
            "horario": "15:00", "fuso": "America/Sao_Paulo (BRT, UTC-3)",
            "quando": f"{d.isoformat()}T15:00:00-03:00",
            "categoria": NOME_CAT[cat], "jogo": escolha[0], "tema": escolha[1],
            "status": "planejado",
        })
    # checagem final: nada de Faísca, nada de categoria repetida em dias seguidos
    for a, b in zip(itens, itens[1:]):
        if a["categoria"] == b["categoria"]:
            print("aviso: categoria repetida em", a["data"], b["data"], file=sys.stderr)
    assert not any(PROIBIDO.search(json.dumps(x, ensure_ascii=False)) for x in itens)
    out = {
        "canal": "@Pixel-Prosa", "gerado_em": datetime.now().astimezone().isoformat(timespec="seconds"),
        "regra": "1 Short por dia às 15:00 BRT; varia teorias de trailers / Minecraft / Roblox / jogos de celular; sem Faísca; sem repetir o histórico",
        "ultimo_publicado": linhas[-1] if linhas else None,
        "dias": itens,
    }
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(SAIDA.parent), prefix=".agenda.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    os.chmod(tmp, 0o644)
    os.replace(tmp, SAIDA)
    for x in itens:
        print(x["data"], x["dia_semana"], x["horario"], "|", x["categoria"], "|", x["tema"])
    print("agenda ok", SAIDA)

if __name__ == "__main__":
    main(sys.argv[1:])
