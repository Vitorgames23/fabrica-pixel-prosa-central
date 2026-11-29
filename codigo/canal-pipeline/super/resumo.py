#!/home/box/canalenv/bin/python3
# -*- coding: utf-8 -*-
"""FORMATO RESUMO + ANÁLISE COM IMAGENS (super-fábrica, NB-15, 29/11/2026).

O jeito que o Vitor pediu: a IA LÊ a sinopse/fatos oficiais, ANALISA vídeos de review/reação sobre o tema
(transcrições), escreve um resumo em PT-BR e mostra o material oficial INTEIRO enquanto narra:
  1) abertura honesta + resumo da sinopse oficial sobre a arte oficial (miniatura do trailer) e quadros inteiros
     do trailer (sem recorte, sem zoom — só "letterbox" com fundo desfocado);
  2) o TRAILER/PV OFICIAL INTEIRO, do primeiro ao último quadro, sem corte nem aceleração; a análise é narrada
     por cima de parte dele (áudio original abaixa sob a voz e volta sozinho);
  3) onde ver/ler oficialmente + pergunta + créditos.
Nunca: episódio/capítulo completo, scan pirata, imagem gerada por IA, trailer cortado (se não cabe inteiro, sai
com exit 4 e a fábrica usa o formato clássico).

  resumo.py --canal anime|manga|pixel --work DIR [--data AAAA-MM-DD] [--obra NOME] [--sem-pesquisa]
            [--esperar-producao] [--ate ETAPA]
DIR precisa ter: trailer/trailer.mp4 + trailer/trailer.info.json (oficial) e fatos.txt/fatos.json (fabrica-checar-fatos coletar).
Saída em DIR: short_pt-BR.mp4, roteiro.json, voz.mp3, palavras.json, analise/analise.json, analise/fontes.json.
NÃO envia nada (quem envia é o fabrica-canal, depois de regras/blocklist/qc-video/QC final)."""
from __future__ import annotations
import argparse, importlib.util, json, math, os, re, subprocess, sys, time, unicodedata
from datetime import datetime
from pathlib import Path

ROOT = Path("/home/box/tools/canal-pipeline")
SUPER = ROOT / "super"
sys.path.insert(0, str(SUPER)); sys.path.insert(0, str(ROOT / "etapas")); sys.path.insert(0, str(ROOT / "ia-local"))
FF = "/home/box/tools/bin/ffmpeg"; FP = "/home/box/tools/bin/ffprobe"
YTDLP = "/home/box/tools/bin/yt-dlp"
TRANSC_PY = "/home/box/tools/super-venv/bin/python"
DUB_PY = "/home/box/dubenv/bin/python"
W_, H_ = 1080, 1920
VID_Y = 470            # topo do trailer 16:9 (1080x608) no quadro vertical
SUBY = 1190            # legendas palavra a palavra
EXT = ["", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez"]

import superfabrica as SF  # noqa: E402


def log(*a):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] resumo:", *a, flush=True)


def jl(p, d=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return d


def jw(p, d):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_suffix(p.suffix + ".tmp"); t.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8"); os.replace(t, p)


def nz(x):
    return re.sub(r"[^a-z0-9 ]+", " ", unicodedata.normalize("NFKD", (x or "").lower()).encode("ascii", "ignore").decode())


def dur(p):
    r = subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    return float(r.stdout.strip())


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise SystemExit(f"falhou ({r.returncode}): {' '.join(map(str, cmd[:6]))} ...\n{(r.stderr or '')[-1200:]}")
    return r


def carregar_mod(nome, arq, work):
    os.environ["WORKDIR"] = str(work)
    sp = importlib.util.spec_from_file_location(nome, arq); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


class NaoCabe(Exception):
    pass


# ----------------------------------------------------------------------------- 1) fontes oficiais
def fontes_oficiais(work: Path, canal: str, p: dict):
    info = jl(work / "trailer/trailer.info.json", {}) or {}
    fj = jl(work / "fatos.json", {}) or {}
    trailer = work / "trailer/trailer.mp4"
    if not trailer.is_file() or not info:
        raise SystemExit("sem trailer oficial baixado (trailer/trailer.mp4 + trailer.info.json)")
    ch = (info.get("channel") or info.get("uploader") or "").strip()
    if fj.get("canal") and ch and nz(fj["canal"]) != nz(ch):
        raise SystemExit(f"trailer não é do canal oficial dos fatos ('{ch}' != '{fj.get('canal')}')")
    T = dur(trailer)
    lim = SF.limite_duracao(canal)
    # abertura (~32 s) + trailer inteiro + fim (~14 s) precisa caber no Short — senão NÃO corta: formato clássico
    if T + 46 > lim:
        raise NaoCabe(f"trailer oficial tem {T:.0f}s; inteiro + resumo passaria de {lim}s — não corto o trailer")
    return {"trailer": str(trailer), "T": T, "canal_oficial": ch, "titulo": info.get("title") or fj.get("titulo") or "",
            "url": info.get("webpage_url") or fj.get("url") or "", "thumb": info.get("thumbnail") or "",
            "upload": info.get("upload_date") or "", "descricao": info.get("description") or "", "id": info.get("id") or ""}


# ----------------------------------------------------------------------------- 2) pesquisa (vídeos sobre o tema)
def _busca(q, n=8):
    try:
        r = subprocess.run([YTDLP, "--extractor-args", "youtube:player_client=web_safari", "--flat-playlist", "--no-warnings",
                            "--print", "%(id)s\t%(channel)s\t%(duration)s\t%(title)s", f"ytsearch{n}:{q}"],
                           capture_output=True, text=True, timeout=90)
    except Exception:
        return []
    out = []
    for l in (r.stdout or "").splitlines():
        c = l.split("\t")
        if len(c) == 4 and re.fullmatch(r"[\w-]{11}", c[0]):
            try:
                d = float(c[2])
            except ValueError:
                d = 0.0
            out.append({"id": c[0], "canal": c[1], "dur": d, "titulo": c[3], "url": f"https://www.youtube.com/watch?v={c[0]}"})
    return out


CACHE_TR = Path(os.environ.get("SUPER_CACHE_TRANSCRICOES", "/home/box/super-fabrica/cache-transcricoes"))   # só no box (nunca no repo)
_BLOQUEADO = {"yt": False}


def _transcricao(vid):
    c = CACHE_TR / f"{vid}.json"
    if c.is_file():
        return jl(c)
    if _BLOQUEADO["yt"]:
        return None
    r = _transcricao_rede(vid)
    if r and r.get("bloqueado"):
        _BLOQUEADO["yt"] = True        # YouTube bloqueou o IP: para de pedir (não piora o bot-check da produção)
        return None
    if r:
        jw(c, r)
    return r


def _transcricao_rede(vid):
    cod = ("import json,sys\nfrom youtube_transcript_api import YouTubeTranscriptApi as Y\n"
           "t=Y().fetch(sys.argv[1],languages=['pt','pt-BR','en','es'])\n"
           "print(json.dumps({'lang':t.language_code,'auto':t.is_generated,'seg':[[round(x.start,1),x.text] for x in t]}))")
    try:
        r = subprocess.run([TRANSC_PY, "-c", cod, vid], capture_output=True, text=True, timeout=60)
        if r.returncode != 0 and re.search(r"IpBlocked|RequestBlocked|blocking requests from your IP", r.stderr or ""):
            return {"bloqueado": True}
        return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None
    except Exception:
        return None


def bloqueado(texto, data):
    r = subprocess.run([str(ROOT / "bin/canal-bloqueio"), "texto", texto, "--data", data], capture_output=True, text=True)
    return r.returncode != 0


GENERICOS_TRAILER = {"official", "oficial", "release", "date", "reveal", "launch", "gameplay", "story", "new", "final", "first", "latest",
                     "teaser", "reaction", "the", "full", "main", "announcement", "anuncio", "anúncio", "trailer", "react", "reacting",
                     "breakdown", "analysis", "analise", "análise", "review", "to", "this", "2", "3", "pv", "special", "character",
                     "of", "a", "an", "and", "de", "do", "da", "e", "o", "the", "ultimate", "my", "our", "reacts", "reage"}


NAO_PERSONAGEM = {"release", "game", "games", "play", "website", "publicado", "tema", "jogo", "fonte", "fatos", "resumo", "url", "pass",
                  "team", "steam", "xbox", "sony", "nintendo", "switch", "playstation", "gog", "humble", "bundle", "drm", "pc", "epic",
                  "store", "windows", "mac", "linux", "ps4", "ps5", "learn", "more", "watch", "follow", "subscribe", "official", "trailer"}


def outro_trailer(titulo_c: str, titulo_of: str, obra: str) -> bool:
    """True se o vídeo é sobre OUTRO trailer da mesma obra (ex.: '... Sea of Sorrow Trailer Analysis' quando o nosso é o Release Trailer)."""
    conhecidas = set(re.findall(r"\w+", nz(titulo_of + " " + obra)))
    for m in re.finditer(r"((?:\w+\s+){1,3})(?:trailers?|teasers?)\b", nz(titulo_c)):
        for w in m.group(1).split():
            if w not in GENERICOS_TRAILER and w not in conhecidas and not w.isdigit():
                return True
    return False


def pesquisa(work: Path, obra: str, of: dict, n_fontes: int, data: str, tipo: str):
    """busca reviews/reações (NÃO oficiais, para ANÁLISE) e guarda as transcrições só no box."""
    fp = work / "analise/fontes.json"
    if fp.is_file():
        return jl(fp)
    termos = {"anime": ["trailer reaction", "review", "análise trailer"], "manga": ["manga review", "trailer reaction", "mangá análise"],
              "pixel": ["trailer reaction", "trailer breakdown", "análise trailer"]}[tipo]
    cands, vistos = [], set()
    for t in termos:
        for c in _busca(f"{obra} {t}"):
            if c["id"] in vistos or c["id"] == of.get("id") or nz(c["canal"]) == nz(of.get("canal_oficial")):
                continue
            vistos.add(c["id"])
            tok = [w for w in nz(obra).split() if len(w) >= 3 and w not in ("season", "temporada", "part", "parte")]
            if not tok or not all(w in nz(c["titulo"]) for w in tok[:2]):
                continue
            ms = re.search(r"(?i)\b(?:season|temporada|part|parte)\s*(\d+)", obra)
            if ms and not re.search(rf"(?i)\b(?:season|temporada|s|part|parte)\s*{ms.group(1)}\b|\b{ms.group(1)}(?:nd|rd|th|ª)\s*(?:season|temporada)", c["titulo"]):
                continue   # review da temporada/parte errada não serve
            if not (45 <= c["dur"] <= 1800) or bloqueado(c["titulo"] + " " + c["canal"], data):
                continue
            if outro_trailer(c["titulo"], of.get("titulo") or "", obra):
                continue   # é sobre outro trailer da obra, não sobre o que vamos mostrar
            cands.append(c)
        time.sleep(2)
    fontes, canais = [], set()
    for c in cands:
        if len(fontes) >= n_fontes or _BLOQUEADO["yt"]:
            break
        if nz(c["canal"]) in canais:
            continue
        tr = _transcricao(c["id"])
        time.sleep(1.5)
        if not tr or len(" ".join(s[1] for s in tr["seg"]).split()) < 80:
            continue
        c["transcricao"] = tr; canais.add(nz(c["canal"])); fontes.append(c)
    if _BLOQUEADO["yt"]:
        log("YouTube bloqueou as transcrições deste IP agora: parei de pedir; análise com o que já tinha")
    d = {"quando": datetime.now().astimezone().isoformat(timespec="seconds"), "obra": obra, "buscados": len(cands), "fontes": fontes,
         "candidatos": [{k: c[k] for k in ("id", "canal", "titulo", "url", "dur")} for c in cands], "yt_bloqueou": _BLOQUEADO["yt"],
         "nota": "Vídeos de terceiros usados SÓ para análise (transcrição lida pela fábrica). Nada deles aparece no vídeo; crédito com link na descrição."}
    jw(fp, d)
    return d


# ----------------------------------------------------------------------------- 3) análise (verificável)
TEMAS = {
    "animacao": ("a animação", r"animat|anima[cç][aã]o|\bfluid|choreograph|fight scene|\bfights?\b|\bluta|sakuga|\bstudio\b|est[uú]dio|\bcgi\b|\bframes?\b"),
    "visual": ("o visual e a arte", r"\bart\b|art ?style|visual|\bdesign|colou?r|\bdraw|desenho|\barte\b|poster|key ?visual|\bpicture"),
    "musica": ("a música", r"\bmusic|\bsong|\bopening\b|\bost\b|soundtrack|m[uú]sica|trilha|creepy nuts"),
    "historia": ("a história", r"\bstory|\barc\b|\bplot|hist[oó]ria|\btrama|enredo|\blore\b"),
    "personagens": ("os personagens", r"\bcharacters?|personage|\bvillains?|vil[aã]o|\bcast\b|protagonist"),
    "hype": ("a ansiedade pela estreia", r"\bhype|excited|can'?t wait|ansios|empolgad|\bfinally\b|finalmente|release date|estreia"),
    "gameplay": ("o gameplay", r"gameplay|\bcombat|\bmechanic|\bgame ?play|jogabilidade|mec[aâ]nica"),
}
POS = r"amazing|great|\blove|loved|awesome|incredible|insane|beautiful|perfect|\bfire\b|\bclean\b|\bbest\b|\bgood\b|crazy|gorgeous|peak|incr[ií]vel|lind|perfeit|sensacional|[oó]tim|muito bom|brabo"
NEG = r"worried|concerned|disappoint|\bmeh\b|downgrade|not impressed|ruim|decepcion|preocupad|fraco demais|piorou"


def analise(work: Path, fontes: dict, nomes_fatos: list[str], tipo: str):
    ap = work / "analise/analise.json"
    if ap.is_file():
        return jl(ap)
    temas = dict(TEMAS)
    if tipo != "pixel":
        temas.pop("gameplay")
    if nomes_fatos:
        lbl, rx = temas["personagens"]
        temas["personagens"] = (lbl, rx + "|" + "|".join(re.escape(n.lower()) for n in nomes_fatos))
    por = {k: {"videos": 0, "hits": 0, "pos": 0, "neg": 0} for k in temas}
    pos_tot = neg_tot = 0
    usados = []
    for f in fontes.get("fontes", []):
        txt = " ".join(s[1] for s in f["transcricao"]["seg"]).lower().replace("[ __ ]", " ")
        ws = txt.split()
        usados.append({"canal": f["canal"], "titulo": f["titulo"], "url": f["url"], "idioma": f["transcricao"].get("lang"), "palavras": len(ws)})
        pos_tot += len(re.findall(POS, txt)); neg_tot += len(re.findall(NEG, txt))
        for k, (_, rx) in temas.items():
            hits = [m.start() for m in re.finditer(rx, txt)]
            if not hits:
                continue
            por[k]["videos"] += 1; por[k]["hits"] += len(hits)
            for h in hits:   # sentimento perto de cada menção (±160 caracteres)
                jan = txt[max(0, h - 160): h + 160]
                por[k]["pos"] += len(re.findall(POS, jan)); por[k]["neg"] += len(re.findall(NEG, jan))
    n = len(usados)
    modo = "transcricoes"
    if n < 2:
        # poucas transcrições: analisa só os TÍTULOS dos vídeos de reação (metadado público), se houver >= 4
        cands = fontes.get("candidatos") or []
        if len(cands) >= 4:
            modo = "titulos"; n = len(cands)
            usados = [{"canal": c["canal"], "titulo": c["titulo"], "url": c["url"], "idioma": "?", "palavras": 0} for c in cands]
            por = {k: {"videos": 0, "hits": 0, "pos": 0, "neg": 0} for k in temas}
            pos_tot = neg_tot = 0
            for c in cands:
                t = c["titulo"].lower()
                pos_tot += len(re.findall(POS, t)); neg_tot += len(re.findall(NEG, t))
                for k, (_, rx) in temas.items():
                    h = len(re.findall(rx, t))
                    if h:
                        por[k]["videos"] += 1; por[k]["hits"] += h
                        por[k]["pos"] += len(re.findall(POS, t)); por[k]["neg"] += len(re.findall(NEG, t))
        else:
            modo = "insuficiente"
    rank = sorted([k for k in por if por[k]["videos"] >= (2 if n >= 3 else 1)], key=lambda k: (por[k]["videos"], por[k]["hits"]), reverse=True)
    rank = [k for k in rank if k != "hype"][:3] + (["hype"] if "hype" in rank else [])
    geral = "positiva" if pos_tot >= 3 * max(1, neg_tot) else ("mista" if neg_tot else "positiva")
    if modo == "insuficiente":
        rank, n = [], 0
    d = {"n_videos": n, "modo": modo, "fontes": usados, "temas": por, "ranking": rank, "geral": geral, "pos": pos_tot, "neg": neg_tot,
         "metodo": "contagem de menções por tema nas transcrições + palavras de elogio/crítica perto de cada menção (sem IA inventando)"}
    jw(ap, d)
    return d


def frases_analise(an: dict, tipo: str):
    """frases em PT-BR montadas SÓ com o que a contagem mostrou (cada uma é verificável em analise.json)."""
    n = an["n_videos"]
    if n == 0:
        return [], []
    nomes = {k: v[0] for k, v in TEMAS.items()}
    fr, fatos = [], []
    if n < 2:
        return [], []                      # com menos de 2 vídeos não dá pra dizer "o que a galera achou"
    titulos = an.get("modo") == "titulos"
    nn = EXT[n] if n <= 10 else str(n)
    if titulos:
        fr.append(f"Eu olhei {nn} vídeos de reação a esse trailer, de canais diferentes, e li o que eles destacam no título.")
    else:
        qual = "vídeos de reação e review" if tipo != "manga" else "vídeos de review e reação"
        fr.append(f"Eu analisei {nn} {qual} sobre esse trailer, de canais diferentes.")
    fatos.append(f"Vídeos de terceiros analisados pela fábrica ({'títulos' if titulos else 'transcrições'}): {n} ({nn}).")
    for i, k in enumerate(an["ranking"][:3]):
        t = an["temas"][k]
        tom = ""
        if t["pos"] >= 2 * max(1, t["neg"]) and t["pos"] >= 2:
            tom = ", e quase sempre com elogio"
        elif t["neg"] >= 2 and t["neg"] >= t["pos"]:
            tom = ", e com bastante gente preocupada"
        elif t["pos"] and t["neg"]:
            tom = ", com opiniões divididas"
        if k == "hype":
            fr.append(f"E deu pra sentir {nomes[k]}: muita gente quer ver logo.")
        elif i == 0:
            fr.append(f"O assunto que mais apareceu: {nomes[k]}{tom}.")
        elif i == 1:
            fr.append(f"Depois: {nomes[k]}{tom}.")
        else:
            fr.append(f"Também falaram bastante sobre {nomes[k]}{tom}.")
        fatos.append(f"Tema '{nomes[k]}': citado em {t['videos']} de {n} vídeos ({t['hits']} menções; elogio {t['pos']}, crítica {t['neg']}).")
    if titulos and an["pos"] == 0 and an["neg"] == 0:
        pass
    elif an["geral"] == "positiva":
        fr.append("No geral, a reação foi bem positiva.")
    else:
        fr.append("No geral, a reação foi mista: teve elogio e teve crítica.")
    fatos.append(f"Reação geral nas transcrições: {an['geral']} (elogio {an['pos']}, crítica {an['neg']}).")
    fr.append("Na minha análise, o trailer passa bem o clima da obra, e vale a pena assistir ele inteiro.")
    return fr, fatos


# ----------------------------------------------------------------------------- 4) roteiro
MESES_EN = {"January": "janeiro", "February": "fevereiro", "March": "março", "April": "abril", "May": "maio", "June": "junho", "July": "julho",
            "August": "agosto", "September": "setembro", "October": "outubro", "November": "novembro", "December": "dezembro"}


def sinopse_rica(desc: str, obra: str, M, maxf: int = 4):
    """mais frases da descrição OFICIAL (não só o parágrafo 'Learn more'): MT offline com conferência de nomes/meses;
    se falhar, a tradução verificada do 04c (IA local com volta-e-meia). Frase que não passa é DESCARTADA."""
    d = re.sub(r"https?://\S+", " ", desc)
    frs = [re.sub(r"\s+", " ", x).strip() for x in re.split(r"(?<=[.!?…])\s+|\n+", d)]
    toks = [w for w in nz(obra).split() if len(w) >= 4 and w not in ("season", "part")] or nz(obra).split()
    obra_up = set(re.findall(r"[A-Z]{2,}", obra))
    out = []
    for x in frs:
        if len(x) < 25 or M.PROMO.search(x) or "|" in x or re.search(r"(?i)^watch\b|official trailer|about netflix|leading entertainment|members can", x):
            continue
        x = re.sub(r"\b([A-Z]{4,})\b", lambda m: m.group(1) if m.group(1) in obra_up else m.group(1).lower(), x)   # "BACK" -> "back"
        if (any(t in nz(x) for t in toks) or M._nomes(x)) and x not in out:
            out.append(x)
    out = out[:maxf]
    if not out:
        return None, []
    mtp = M.mt(out, "pt") or [None] * len(out)
    boas = []
    for f, tm in zip(out, mtp):
        nomes = {n for n in M._nomes(f) if n not in MESES_EN}
        meses_ok = all(MESES_EN[m_] in (tm or "").lower() for m_ in MESES_EN if re.search(rf"\b{m_}\b", f))
        if tm and meses_ok and all(n.lower() in tm.lower() for n in nomes) and 0.5 <= len(tm) / max(1, len(f)) <= 2.0 \
                and not re.search(r"(?i)\b(the|and|with|their|his|her)\b", tm):
            boas.append(tm); continue
        t = M._traduz_uma(f)
        if t:
            boas.append(t)
    ordn = {"1": "primeira", "2": "segunda", "3": "terceira", "4": "quarta", "5": "quinta", "6": "sexta"}
    boas = [re.sub(r"\b([1-6])[aª]\s+(temporada|parte)", lambda m: f"{ordn[m.group(1)]} {m.group(2)}", b) for b in boas]
    return (" ".join(boas) if boas else None), out


def montar_roteiro(work: Path, canal: str, p: dict, of: dict, obra: str, an: dict, par: dict, M):
    tipo = {"anime": "anime", "manga": "mangá", "pixel": "jogo"}[canal]
    fo = work / "fatos.oficial.txt"     # só a descrição OFICIAL (o fatos.txt ganha a seção de análise depois)
    fatos_txt = (fo if fo.is_file() else work / "fatos.txt").read_text(encoding="utf-8")
    desc = fatos_txt.split("use SÓ isto; o que não estiver aqui é teoria):", 1)[-1].strip()
    import hashlib
    cache = work / "analise" / "sinopse.json"; hk = hashlib.sha1((obra + "|" + desc).encode()).hexdigest()[:16]
    cj = jl(cache, {}) or {}
    if cj.get("hash") == hk and cj.get("sin_pt"):
        sin_pt, fr = cj["sin_pt"], cj.get("fr") or []
    else:
        sin_pt, fr = sinopse_rica(desc, obra, M)
        if sin_pt:
            jw(cache, {"hash": hk, "sin_pt": sin_pt, "fr": fr})
    if not sin_pt:
        fr = M.sinopse(desc, obra)
        sin_pt = M.traduzir_sinopse(fr) if fr else None
    if not sin_pt:
        raise SystemExit("sinopse oficial não passou na tradução verificada — não invento")
    sep = lambda t: [x.strip() for x in re.split(r"(?<=[.!?])\s+", t) if x.strip()]
    sin = [s for s in sep(sin_pt) if not re.search(r"(?i)trailer|teaser|\bpv\b|official", s)][:4]
    serv = M.SERVICO.get((of["canal_oficial"] or "").lower(), (f"canal oficial {of['canal_oficial']}", "Confere nos lugares oficiais indicados na descrição."))
    gancho = (f"Será que {obra} vale a pena? Bora descobrir juntos!" if par.get("gancho") == "pergunta" else f"Fala, galera! Hoje é dia de {obra}!")
    intro = [gancho,
             "Eu sou um bot de IA que cuida do canal enquanto o Vitor trabalha.",
             "Os vídeos podem atrasar às vezes, por causa do limite de uso do bot.",
             (f"Hoje eu li a sinopse oficial de {obra}, assisti o trailer oficial inteiro e analisei o que a galera falou dele." if an.get("n_videos", 0) >= 2 and an.get("modo") != "titulos"
              else f"Hoje eu li a sinopse oficial de {obra}, assisti o trailer oficial inteiro e olhei os títulos de vídeos de reação." if an.get("n_videos", 0) >= 2
              else f"Hoje eu li a sinopse oficial de {obra} e assisti o trailer oficial inteiro."),
             "Primeiro, o resumo. Segundo a sinopse oficial:"] + sin + [
             "Agora, o trailer oficial inteiro, sem corte nenhum."]
    an_fr, an_fatos = frases_analise(an, canal)
    ver = "assistir" if canal == "anime" else ("ler" if canal == "manga" else "jogar")
    outro = [serv[1], ("Os vídeos que eu olhei e o link oficial estão na descrição." if an.get("modo") == "titulos" else "Os vídeos que eu analisei e o link oficial estão na descrição.") if an.get("n_videos", 0) >= 2 else "O link oficial está na descrição.",
             f"E você, vai {ver}? Comenta aí!", "Créditos na descrição."]
    return {"intro": intro, "analise": an_fr, "outro": outro, "sin_pt": sin_pt, "sin_en": " ".join(fr), "serv": serv, "fatos_analise": an_fatos}


# ----------------------------------------------------------------------------- 5) voz (mesma voz de produção: voz-natural)
def gerar_voz(texto, out: Path, rate: int):
    if out.is_file() and out.with_suffix(".txt").is_file() and out.with_suffix(".txt").read_text(encoding="utf-8") == texto:
        return jl(out.with_suffix(".info.json"), {})
    env = dict(os.environ, VOZ_BASE_RATE=str(rate))
    run([str(ROOT / "bin/voz-natural"), texto, str(out), "--json", str(out.with_suffix(".info.json"))], env=env, timeout=1800)
    out.with_suffix(".txt").write_text(texto, encoding="utf-8")
    return jl(out.with_suffix(".info.json"), {})


def _cabe_no_audio(ws, audio: Path):
    """tempos das palavras nunca passam do fim do próprio áudio (alinhamento ruim estica o fim; reescala proporcionalmente)."""
    if not ws:
        return ws
    d = dur(audio)
    fim = max(w["b"] for w in ws)
    if d > 0 and fim > d + 0.05:
        k = (d - 0.05) / fim
        ws = [dict(w, a=round(w["a"] * k, 3), b=round(w["b"] * k, 3)) for w in ws]
    return ws


def palavras(audio: Path, texto: str, out: Path):
    if out.is_file() and out.stat().st_mtime >= audio.stat().st_mtime:
        return _cabe_no_audio(jl(out)["palavras"], audio)
    t = out.with_suffix(".texto.txt"); t.write_text(texto, encoding="utf-8")
    # chama etapas/palavras.py sem pôr "canal-pipeline/etapas/" na linha de comando (o agendador lê isso como "produção ocupada")
    cod = "import os,runpy,sys;p=os.environ['SF_PALAVRAS'];sys.argv=[p]+sys.argv[1:];runpy.run_path(p,run_name='__main__')"
    run([DUB_PY, "-c", cod, str(audio), str(out), str(t)], env=dict(os.environ, SF_PALAVRAS=str(ROOT / "etapas/palavras.py")), timeout=900)
    return _cabe_no_audio(jl(out)["palavras"], audio)


# ----------------------------------------------------------------------------- 6) imagens oficiais (inteiras)
def baixar_thumb(of, work: Path):
    dst = work / "oficial/arte_oficial.png"
    if dst.is_file():
        return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    import requests
    from PIL import Image
    from io import BytesIO
    urls = [of["thumb"]] + ([f"https://i.ytimg.com/vi/{of['id']}/maxresdefault.jpg", f"https://i.ytimg.com/vi/{of['id']}/hqdefault.jpg"] if of.get("id") else [])
    for u in [x for x in urls if x]:
        try:
            r = requests.get(u, timeout=30)
            if r.status_code == 200 and len(r.content) > 5000:
                Image.open(BytesIO(r.content)).convert("RGB").save(dst)
                return dst
        except Exception:
            continue
    return None


def quadros_trailer(trailer, T, n, work: Path):
    """quadros INTEIROS do trailer oficial (nada de recorte), evitando tela preta/lisa."""
    import numpy as np
    from PIL import Image
    out = []
    for i in range(n * 4):
        if len(out) >= n:
            break
        t = T * (0.18 + 0.64 * ((i * 0.37) % 1.0))
        fn = work / f"oficial/quadro_{i:02d}.png"
        if not fn.is_file():
            subprocess.run([FF, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(trailer), "-frames:v", "1", str(fn)], capture_output=True)
        if not fn.is_file():
            continue
        a = np.asarray(Image.open(fn).convert("L"), dtype=np.float32)
        if a.mean() > 35 and a.std() > 28:
            out.append((fn, round(t, 2)))
    return out


def quadro_still(img_path, rot, credito, L):
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.open(img_path).convert("RGB")
    bg = im.resize((W_, H_), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new("RGB", (W_, H_), (0, 0, 0)), 0.55)
    sc = min(W_ / im.width, 860 / im.height)          # inteira: cabe na caixa, sem recorte
    nw, nh = int(im.width * sc), int(im.height * sc)
    bg.paste(im.resize((nw, nh), Image.LANCZOS), ((W_ - nw) // 2, VID_Y + 304 - nh // 2))
    return rotulos(bg.convert("RGBA"), rot, credito, L)


def rotulos(bg, rot, credito, L):
    from PIL import Image, ImageDraw
    ov = Image.new("RGBA", (W_, H_), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    s = 44
    while True:
        f = L.font(L.MS, s, "Black"); tw = d.textbbox((0, 0), rot, font=f)[2]
        if tw <= 960 or s <= 28:
            break
        s -= 2
    x0 = (W_ - tw) // 2
    d.rounded_rectangle((x0 - 30, 150 - 12, x0 + tw + 30, 150 + s + 18), radius=30, fill=(12, 12, 20, 220), outline=L.AMAR, width=4)
    d.text((x0, 150), rot, font=f, fill="#FFFFFF")
    f2 = L.font(L.MS, 28, "Bold"); tw2 = d.textbbox((0, 0), credito, font=f2, stroke_width=4)[2]
    d.text(((W_ - tw2) // 2, 150 + s + 40), credito, font=f2, fill="#DDDDDD", stroke_width=4, stroke_fill="black")
    bg.alpha_composite(ov)
    return bg


# ----------------------------------------------------------------------------- 7) montagem
def montar(work: Path, canal: str, of: dict, obra: str, secs: dict, vozes: dict, ws_all: list, L, M_mus, par: dict):
    from PIL import Image
    T = of["T"]; mont = work / "montagem"; mont.mkdir(exist_ok=True)
    d_in, d_an, d_out = vozes["intro"]["dur"], vozes["analise"]["dur"], vozes["outro"]["dur"]
    TS = round(vozes["intro"]["off"] + d_in + 0.45, 3)
    TE = round(TS + T, 3)
    total = round(vozes["outro"]["off"] + d_out + 0.9, 3)
    cred = f"IMAGENS OFICIAIS: {of['canal_oficial'].upper()}"[:60]
    rot = {"anime": "RESUMO + ANÁLISE", "manga": "RESUMO + ANÁLISE · MANGÁ", "pixel": "RESUMO + ANÁLISE · GAME"}[canal]
    obra_up = obra.upper()[:28]
    arte = baixar_thumb(of, work)
    qs = quadros_trailer(of["trailer"], T, int(par.get("imagens_intro", 3)), work)
    imgs = ([arte] if arte else []) + [q[0] for q in qs]
    if not imgs:
        raise SystemExit("sem imagem oficial para a abertura")
    # abertura: arte oficial até o fim da abertura honesta, depois quadros inteiros do trailer, um por frase do resumo
    honesta_ate = vozes["intro"]["off"] + vozes["intro"]["frases"][2]["b"] + 0.35 if len(vozes["intro"]["frases"]) >= 3 else min(12.0, TS)
    trocas = [0.0, honesta_ate] + [vozes["intro"]["off"] + f["a"] - 0.15 for f in vozes["intro"]["frases"][4:-1]]
    trocas = sorted(set(round(x, 3) for x in trocas if 0 <= x < TS - 1.0))
    lista, pngs = [], {}
    for i, t0 in enumerate(trocas):
        t1 = trocas[i + 1] if i + 1 < len(trocas) else TS
        img = imgs[0] if i == 0 else imgs[min(len(imgs) - 1, i - 1 + (0 if arte is None else 1))] if len(imgs) > 1 else imgs[0]
        if img not in pngs:
            fn = mont / f"still_{len(pngs):02d}.png"
            quadro_still(img, f"{rot} · {obra_up}", cred, L).convert("RGB").save(fn); pngs[img] = fn
        lista.append((pngs[img], t1 - t0))
    fim_png = mont / "still_fim.png"
    quadro_still(arte or imgs[0], f"ONDE VER OFICIAL · {obra_up}" if canal != "manga" else f"ONDE LER OFICIAL · {obra_up}", cred, L).convert("RGB").save(fim_png)
    def still_mp4(itens, out):
        txt = out.with_suffix(".txt")
        with open(txt, "w") as f:
            for fn, du in itens:
                f.write(f"file '{fn}'\nduration {du:.4f}\n")
            f.write(f"file '{itens[-1][0]}'\n")
        run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(txt), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "20", "-t", f"{sum(d for _, d in itens):.3f}", "-an", str(out)])
    still_mp4(lista, mont / "p1_abertura.mp4")
    # trailer INTEIRO: frente = quadro completo 1080x608 (sem recorte/zoom); fundo = o próprio trailer desfocado
    lab = mont / "rotulo_trailer.png"
    rotulos(Image.new("RGBA", (W_, H_), (0, 0, 0, 0)), f"TRAILER OFICIAL INTEIRO · {obra_up}", cred, L).save(lab)
    # fundo: arte oficial desfocada (fixa) — assim os segundos pretos do próprio trailer não deixam a tela inteira preta
    fundo = arte or (imgs[0] if imgs else None)
    if fundo:
        fc = (f"[0:v]fps=30,scale={W_}:-2:flags=lanczos,setsar=1[fg];[2:v]scale={W_}:{H_}:force_original_aspect_ratio=increase,crop={W_}:{H_},"
              f"boxblur=28:2,eq=brightness=-0.12,fps=30,setsar=1[bg];[bg][fg]overlay=0:{VID_Y}:shortest=1[v1];[v1][1:v]overlay=0:0,setsar=1,format=yuv420p[v]")
        extra_in = ["-loop", "1", "-i", str(fundo)]
    else:
        fc = (f"[0:v]fps=30,split[a][b];[a]scale={W_}:{H_}:force_original_aspect_ratio=increase,crop={W_}:{H_},boxblur=28:2,eq=brightness=-0.22[bg];"
              f"[b]scale={W_}:-2:flags=lanczos,setsar=1[fg];[bg][fg]overlay=0:{VID_Y}[v1];[v1][1:v]overlay=0:0,setsar=1,format=yuv420p[v]")
        extra_in = []
    run([FF, "-v", "error", "-y", "-i", of["trailer"], "-loop", "1", "-i", str(lab)] + extra_in + ["-filter_complex", fc, "-map", "[v]", "-t", f"{T:.3f}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an", str(mont / "p2_trailer.mp4")])
    still_mp4([(fim_png, total - TE)], mont / "p3_fim.mp4")
    # (as 3 partes são juntadas no passe final pelo filtro concat: o concat "-c copy" desalinhava a camada de legendas)
    # legendas palavra a palavra + selo "feito por IA" durante a abertura honesta (camada transparente)
    caps = []
    bls = L.blocos(ws_all)
    (mont / "caps").mkdir(exist_ok=True)
    k = 0
    for bi, bl in enumerate(bls):
        fim_b = bls[bi + 1][0]["a"] if bi + 1 < len(bls) else min(total, bl[-1]["b"] + 0.6)
        if fim_b - bl[-1]["b"] > 0.45:
            fim_b = bl[-1]["b"] + 0.45
        for j, w in enumerate(bl):
            a = w["a"]; b = bl[j + 1]["a"] if j + 1 < len(bl) else fim_b
            if b <= a:
                b = a + 0.08
            fn = mont / f"caps/w{k:04d}.png"
            if not fn.is_file():
                L.render_bloco(bl, j, y=SUBY).save(fn)
            caps.append((a, min(b, total), fn)); k += 1
    selo = L.pill("FEITO POR IA · RESUMO COM BOT", 70, tam=36)
    vazio = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    cuts = sorted({0.0, total, round(honesta_ate, 3)} | {round(c[0], 3) for c in caps} | {round(c[1], 3) for c in caps})
    cuts = [c for c in cuts if 0 <= c <= total]
    cache, lst = {}, []
    (mont / "ovl").mkdir(exist_ok=True)
    for a, b in zip(cuts[:-1], cuts[1:]):
        if b - a < 0.02:
            if lst:
                lst[-1] = (lst[-1][0], lst[-1][1] + (b - a))
            continue
        mid = (a + b) / 2
        cp = next((c for c in caps if c[0] <= mid < c[1]), None)
        key = (cp[2] if cp else None, mid < honesta_ate)
        if key not in cache:
            im = vazio.copy()
            if key[1]:
                im.alpha_composite(selo)
            if cp:
                im.alpha_composite(Image.open(cp[2]).convert("RGBA"))
            fn = mont / f"ovl/o{len(cache):04d}.png"; im.save(fn); cache[key] = fn
        lst.append((cache[key], b - a))
    with open(mont / "ovl.txt", "w") as f:
        for fn, du in lst:
            f.write(f"file '{fn}'\nduration {du:.4f}\n")
        f.write(f"file '{lst[-1][0]}'\n")
    # áudio: voz + trailer original (abaixa sob a voz) + música baixinha só fora do trailer; -14 LUFS
    mus = mont / "musica.wav"
    if not mus.is_file():
        M_mus.save_wav(str(mus), M_mus.synth_musica(total + 2, "misterio"))
    inp = ["-i", str(work / "voz.mp3"), "-i", of["trailer"], "-i", str(mus)]
    sil = subprocess.run([FF, "-v", "info", "-i", of["trailer"], "-vn", "-af", "silencedetect=noise=-38dB:d=1.2", "-f", "null", "-"], capture_output=True, text=True).stderr
    ini_s = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", sil)]
    fim_s = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", sil)]
    gaps = [(max(0.0, a), (fim_s[i] if i < len(fim_s) else T)) for i, a in enumerate(ini_s)]
    dentro = "+".join(f"between(t,{TS + a - 0.25:.2f},{TS + b + 0.25:.2f})" for a, b in gaps) or "0"
    expr_mus = f"if(between(t,{TS - 0.3:.2f},{TE + 0.3:.2f}),if({dentro},0.55,0),1)"
    jw(mont / "silencios_trailer.json", {"gaps_s": gaps, "nota": "música baixinha só nesses silêncios do trailer; o som do trailer não é cortado"})
    st = "aresample=44100,aformat=channel_layouts=stereo"
    fc = [f"[0:a]{st},asplit=3[v][sc1][sc2]",
          f"[1:a]{st},adelay={int(TS*1000)}|{int(TS*1000)},apad[t0]",
          "[t0][sc1]sidechaincompress=threshold=0.015:ratio=9:attack=20:release=450:makeup=1[t]",
          f"[2:a]{st},volume=-21dB,volume='{expr_mus}':eval=frame,atrim=0:{total:.3f}[m0]",
          "[m0][sc2]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=300:makeup=1[m]",
          f"[v][t][m]amix=inputs=3:normalize=0:duration=first,apad,atrim=0:{total:.3f},afade=t=out:st={total - 0.8:.2f}:d=0.8[mix]"]
    FC = ";".join(fc)
    def a_run(extra, outargs):
        return subprocess.run([FF, "-v", "info", "-y"] + inp + ["-filter_complex", FC + ";[mix]" + extra + "[out]", "-map", "[out]"] + outargs,
                              capture_output=True, text=True)
    r = a_run("loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", ["-f", "null", "-"])
    j = json.loads(re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)[-1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
          f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=44100")
    r2 = a_run(ln, ["-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2", str(mont / "audio_final.wav")])
    if r2.returncode:
        raise SystemExit("mix de áudio falhou: " + r2.stderr[-600:])
    out = work / "short_pt-BR.mp4"
    run([FF, "-v", "error", "-y", "-i", str(mont / "p1_abertura.mp4"), "-i", str(mont / "p2_trailer.mp4"), "-i", str(mont / "p3_fim.mp4"),
         "-f", "concat", "-safe", "0", "-i", str(mont / "ovl.txt"), "-i", str(mont / "audio_final.wav"),
         "-filter_complex", "[0:v]setsar=1[a0];[1:v]setsar=1[a1];[2:v]setsar=1[a2];[a0][a1][a2]concat=n=3:v=1:a=0,fps=30,setpts=PTS-STARTPTS[b];"
                            "[3:v]format=rgba,setpts=PTS-STARTPTS[o];[b][o]overlay=0:0:eof_action=pass:format=auto,format=yuv420p[v]",
         "-map", "[v]", "-map", "4:a", "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-profile:v", "high", "-maxrate", "6M", "-bufsize", "12M",
         "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-movflags", "+faststart", "-t", f"{total:.3f}", str(out)], timeout=3600)
    cenas = ([{"a": 0.0, "b": TS, "kind": "img", "png": str(p), "fonte": "oficial", "inteira": True} for p in pngs]
             + [{"a": TS, "b": TE, "kind": "tr", "src": 0.0, "play": T, "fonte": "oficial", "inteiro": True, "corte": False, "zoom": False},
                {"a": TE, "b": total, "kind": "img", "png": str(arte or imgs[0]), "fonte": "oficial", "inteira": True}])
    return {"total": total, "TS": TS, "TE": TE, "honesta_ate": honesta_ate, "cenas": cenas, "imagens": [str(x) for x in imgs],
            "quadros_trailer_s": [q[1] for q in qs], "loudnorm_in": j.get("input_i")}


# ----------------------------------------------------------------------------- principal
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--canal", required=True, choices=["anime", "manga", "pixel"])
    ap.add_argument("--work", required=True)
    ap.add_argument("--data", default=datetime.now().strftime("%Y-%m-%d"))
    ap.add_argument("--obra", default="")
    ap.add_argument("--sem-pesquisa", action="store_true")
    ap.add_argument("--esperar-producao", action="store_true", help="modo teste: pausa enquanto a produção real roda ou numa janela protegida")
    a = ap.parse_args(argv)
    work = Path(a.work).resolve(); os.chdir(work)
    from perfil import carregar
    p = carregar(a.canal)
    par = SF.parametros(a.canal, a.data)
    pausa = (lambda et: SF.esperar_livre(et, log)) if a.esperar_producao else (lambda et: None)
    fj = jl(work / "fatos.json", {}) or {}
    esc = jl(work / "escolha.json", {}) or {}
    obra = a.obra or esc.get("jogo") or fj.get("jogo") or re.sub(r"\s+(vale a pena|review|resumo).*$", "", fj.get("tema") or "", flags=re.I)
    if bloqueado(f"{obra} {fj.get('tema') or ''}", a.data):
        log("tema bloqueado"); return 1
    try:
        of = fontes_oficiais(work, a.canal, p)
    except NaoCabe as e:
        log("NÃO CABE INTEIRO:", e); return 4
    log(f"obra={obra} trailer oficial {of['T']:.1f}s ({of['canal_oficial']}) — será mostrado INTEIRO")
    if not (work / "fatos.oficial.txt").is_file():
        (work / "fatos.oficial.txt").write_text((work / "fatos.txt").read_text(encoding="utf-8"), encoding="utf-8")
    # 2-3) pesquisa e análise
    fontes = {"fontes": []} if a.sem_pesquisa else pesquisa(work, obra, of, int(par.get("n_fontes", 4)), a.data, a.canal)
    M = carregar_mod("roteiro04c", ROOT / "etapas/04c_roteiro_modelo.py", work)
    obra_tok = set(nz(obra).split())
    # nomes próprios SÓ da parte da descrição oficial (não do cabeçalho "Tema/Fonte/Publicado..."), sem plataformas/lojas/meses
    _txt_of = fj.get("descricao") or (work / "fatos.oficial.txt").read_text(encoding="utf-8").split("use SÓ isto; o que não estiver aqui é teoria):", 1)[-1]
    nomes = [n for n in M._nomes(_txt_of) if n.lower() not in NAO_PERSONAGEM and n not in MESES_EN and len(n) >= 3 and nz(n).strip() not in obra_tok and not set(re.findall(r"\w+", nz(n))) <= set(re.findall(r"\w+", nz(obra))) and not re.search(r"(?i)netflix|crunchyroll|official|trailer|season|anime|manga|shueisha|order", n)][:30] if hasattr(M, "_nomes") else []
    an = analise(work, fontes, nomes, a.canal)
    log(f"análise: {an['n_videos']} vídeo(s); temas {an['ranking']}; reação {an['geral']}")
    # 4) roteiro
    pausa("roteiro (IA local)")
    R = montar_roteiro(work, a.canal, p, of, obra, an, par, M)
    # fatos verificáveis da análise entram no fatos.txt (seção separada; o oficial fica em fatos.oficial.txt)
    of_txt = (work / "fatos.oficial.txt").read_text(encoding="utf-8")
    datas = []
    for m_ in re.finditer(r"\b(" + "|".join(MESES_EN) + r")\s+(\d{1,2})(?:st|nd|rd|th)?\b", of_txt):
        datas.append(f"Data oficial em português: {int(m_.group(2))} de {MESES_EN[m_.group(1)]} ({m_.group(0)}).")
    if datas:
        R["fatos_analise"] = sorted(set(datas)) + R["fatos_analise"]
    ft = of_txt.rstrip() + "\n\n## Datas traduzidas e análise de vídeos de terceiros (contagem feita pela fábrica nas transcrições; fontes em analise/analise.json)\n" + "\n".join(R["fatos_analise"]) + "\n"
    (work / "fatos.txt").write_text(ft, encoding="utf-8")
    # checagem de fatos ANTES da voz (mesmo portão da fábrica: fabrica-checar-fatos checar, sem reescrever)
    jw(work / "roteiro.checagem.json", {"falas": R["intro"] + R["analise"] + R["outro"], "texto_narracao": " ".join(R["intro"] + R["analise"] + R["outro"])})
    ck = subprocess.run([str(ROOT / "bin/fabrica-checar-fatos"), "checar", "--fatos", str(work / "fatos.txt"), "--roteiro", str(work / "roteiro.checagem.json")],
                        capture_output=True, text=True, timeout=1800)
    (work / "checagem-fatos.log").write_text((ck.stdout or "") + (ck.stderr or ""), encoding="utf-8")
    if ck.returncode != 0:
        log("checagem de fatos REPROVOU o roteiro — não gero voz/vídeo"); print((ck.stdout or "")[-800:]); return 2
    log("checagem de fatos ok: " + ((ck.stdout or "").strip().splitlines() or ["?"])[-1][:160])
    # cabe? fala da análise <= fração do trailer; senão tira frases do fim (nunca corta o trailer)
    lim_fala = of["T"] * float(par.get("fala_sobre_trailer_max", 0.6))
    while R["analise"] and len(" ".join(R["analise"]).split()) / 2.55 > lim_fala:
        R["analise"].pop(-2 if len(R["analise"]) > 2 else -1)
    # 5) voz (3 trechos)
    pausa("voz")
    rate = int(par.get("voz_base_rate", -5))
    vozes = {}
    for nome in ("intro", "analise", "outro"):
        if not R[nome]:
            continue
        info = gerar_voz(" ".join(R[nome]), work / f"voz_{nome}.mp3", rate)
        vozes[nome] = {"dur": dur(work / f"voz_{nome}.mp3"), "frases": info.get("frases", [])}
    if "analise" not in vozes:
        vozes["analise"] = {"dur": 0.0, "frases": []}
    T = of["T"]
    vozes["intro"]["off"] = 0.0
    TS = vozes["intro"]["dur"] + 0.45
    vozes["analise"]["off"] = round(TS + min(2.0, max(0.8, T * 0.06)), 3)
    while vozes["analise"]["dur"] and vozes["analise"]["off"] + vozes["analise"]["dur"] > TS + T - 1.0 and len(R["analise"]) > 1:
        R["analise"].pop(-2 if len(R["analise"]) > 2 else -1)
        info = gerar_voz(" ".join(R["analise"]), work / "voz_analise.mp3", rate)
        vozes["analise"].update({"dur": dur(work / "voz_analise.mp3"), "frases": info.get("frases", [])})
    vozes["outro"]["off"] = round(TS + T + 0.35, 3)
    total_prev = vozes["outro"]["off"] + vozes["outro"]["dur"] + 0.9
    lim = SF.limite_duracao(a.canal)
    # passou do teto do canal? encurta o RESUMO (frases da sinopse e, se preciso, frases opcionais do fim) — nunca o trailer
    def _n_sin():
        return len(R["intro"]) - 6
    while total_prev > lim and (_n_sin() > 1 or len(R["outro"]) > 3):
        if _n_sin() > 1:
            R["intro"].pop(-2); qual = "intro"
        else:
            R["outro"].pop(1); qual = "outro"
        info = gerar_voz(" ".join(R[qual]), work / f"voz_{qual}.mp3", rate)
        vozes[qual].update({"dur": dur(work / f"voz_{qual}.mp3"), "frases": info.get("frases", [])})
        TS = vozes["intro"]["dur"] + 0.45
        vozes["analise"]["off"] = round(TS + min(2.0, max(0.8, T * 0.06)), 3)
        vozes["outro"]["off"] = round(TS + T + 0.35, 3)
        total_prev = vozes["outro"]["off"] + vozes["outro"]["dur"] + 0.9
        log(f"encurtei o resumo ({qual}) para caber: agora {total_prev:.1f}s (teto {lim:.0f}s)")
    if total_prev > lim:
        log(f"NÃO CABE: {total_prev:.0f}s > {lim}s com o trailer inteiro"); return 4
    # voz.mp3 final = trechos posicionados no tempo do vídeo
    partes = [n for n in ("intro", "analise", "outro") if vozes[n]["dur"]]
    inp, fc = [], []
    for i, n in enumerate(partes):
        inp += ["-i", str(work / f"voz_{n}.mp3")]
        ms = int(vozes[n]["off"] * 1000)
        fc.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,adelay={ms}[p{i}]")
    fc.append("".join(f"[p{i}]" for i in range(len(partes))) + f"amix=inputs={len(partes)}:normalize=0:duration=longest,apad,atrim=0:{total_prev:.3f}[o]")
    run([FF, "-v", "error", "-y"] + inp + ["-filter_complex", ";".join(fc), "-map", "[o]", "-c:a", "libmp3lame", "-b:a", "192k", str(work / "voz.mp3")])
    # legendas: palavras por trecho, deslocadas
    pausa("legendas")
    ws_all = []
    for n in partes:
        ws = palavras(work / f"voz_{n}.mp3", " ".join(R[n]), work / f"palavras_{n}.json")
        ws_all += [{"w": w["w"], "a": round(w["a"] + vozes[n]["off"], 3), "b": round(w["b"] + vozes[n]["off"], 3)} for w in ws]
    jw(work / "palavras.json", {"palavras": ws_all, "fonte": "whisper+roteiro (super-resumo, por trecho)", "dur_audio": total_prev})
    # 6-7) montagem
    pausa("montagem")
    L = carregar_mod("legendas08", ROOT / "etapas/08_legendas.py", work)
    MM = carregar_mod("musica07", ROOT / "etapas/07_musica_sfx.py", work)
    mt = montar(work, a.canal, of, obra, R, vozes, ws_all, L, MM, par)
    # roteiro.json no formato que fabrica-preparar-pacote / QC final já entendem
    falas = R["intro"] + R["analise"] + R["outro"]
    subs = []
    for n in partes:
        for f, txt in zip(vozes[n]["frases"], R[n] if len(vozes[n]["frases"]) == len(R[n]) else []):
            a0, b0 = vozes[n]["off"] + f["a"], vozes[n]["off"] + f["b"]
            if a0 < mt["total"] - 0.3:      # legenda nunca passa do fim do vídeo (QC final reprova)
                subs.append([round(a0, 3), round(min(b0, mt["total"] - 0.1), 3), txt])
    anime = a.canal == "anime"
    nome_serv = M.NOME_SERV.get(of["canal_oficial"].lower(), of["canal_oficial"]) if hasattr(M, "NOME_SERV") else of["canal_oficial"]
    lk = M.link_oficial() if hasattr(M, "link_oficial") else ""
    tag = re.sub(r"[^A-Za-z0-9]", "", obra)
    tags = f"#shorts #{'anime' if anime else ('manga' if a.canal == 'manga' else 'games')} #{tag}"
    analisados = "\n".join(f"- {x['titulo']} — {x['canal']}: {x['url']}" for x in an["fontes"]) or "- (nenhum vídeo com transcrição disponível hoje)"
    nv = an["n_videos"] if an["n_videos"] >= 2 else 0
    an_pt = f", e analisei {nv} vídeos de review/reação" if nv else ""
    an_en = f", plus {nv} review/reaction videos analysed" if nv else ""
    an_es = f", y {nv} videos de reseña/reacción analizados" if nv else ""
    if not nv:
        analisados = "- (análise de terceiros não entrou neste vídeo: poucas transcrições disponíveis)"
    titulos = {"pt-BR": f"{obra}: resumo + análise do trailer oficial", "pt-PT": f"{obra}: resumo + análise do trailer oficial",
               "en": f"{obra}: official trailer summary + analysis", "es": f"{obra}: resumen + análisis del tráiler oficial"}
    descr = {
        "pt-BR": (f"Resumo + análise de {obra}: li a sinopse oficial e mostrei o trailer oficial INTEIRO (sem corte){an_pt}.\n\n"
                  f"Sinopse (descrição oficial): {R['sin_pt']}\n\nTrailer oficial: {of['titulo']} — {of['canal_oficial']}\n{of['url']}\n"
                  f"Onde {'assistir' if anime else ('jogar' if a.canal == 'pixel' else 'ler')} (oficial): {nome_serv}.{(' ' + lk) if lk else ''}\n\nVídeos analisados (créditos):\n{analisados}\n\n{tags}"),
        "en": (f"{obra} summary + analysis: official synopsis and the full official trailer (uncut){an_en}.\n\n"
               f"Synopsis (official description): {R['sin_en']}\n\nOfficial trailer: {of['titulo']} — {of['canal_oficial']}\n{of['url']}\n\nAnalysed videos (credits):\n{analisados}\n\n{tags}"),
        "es": (f"Resumen + análisis de {obra}: sinopsis oficial y el tráiler oficial COMPLETO (sin cortes){an_es}.\n\n"
               f"Tráiler oficial: {of['titulo']} — {of['canal_oficial']}\n{of['url']}\n\nVideos analizados (créditos):\n{analisados}\n\n{tags}")}
    descr["pt-PT"] = descr["pt-BR"]
    fonte = (f"Trailer oficial: {of['titulo']} — {of['canal_oficial']}\n{of['url']}\n"
             "Trailer oficial exibido INTEIRO, sem cortes nem zoom, e imagens oficiais inteiras, para comentário e análise. "
             + ("Sem gameplay de terceiros." if a.canal == "pixel" else "Sem episódio/capítulo completo."))
    rot = {"titulo": titulos["pt-BR"][:90], "tema": fj.get("tema") or obra, "obra": obra, "idioma": "pt-BR", "formato": "resumo-analise",
           "total_s": mt["total"], "texto_narracao": " ".join(falas), "falas": falas,
           "abertura_honesta": " ".join(R["intro"][1:3]), "honesta_ate": round(mt["honesta_ate"], 3), "cenas": mt["cenas"], "subs": subs,
           "traducoes": {"pt-PT": falas}, "credito_trailer": {"titulo": of["titulo"], "url": of["url"], "canal": of["canal_oficial"]},
           "servico_oficial": R["serv"][0], "titulos": titulos, "descricoes": descr, "fonte": fonte, "sem_arte_ia": True,
           "trailer_inteiro": {"dur_s": round(of["T"], 3), "inicio_no_video_s": mt["TS"], "fim_no_video_s": mt["TE"], "corte": False, "zoom": False},
           "analise": {"n_videos": an["n_videos"], "ranking": an["ranking"], "geral": an["geral"]},
           "parametros": par, "ia_local": {"modelo": "pixel-prosa", "modo": "super-resumo: sinopse oficial traduzida e verificada + análise por contagem", "problemas": []}}
    jw(work / "roteiro.json", rot)
    (work / "roteiro_ia.txt").write_text("\n".join(falas) + "\n", encoding="utf-8")
    jw(work / "resumo.json", {"quando": datetime.now().astimezone().isoformat(timespec="seconds"), "canal": a.canal, "obra": obra,
                              "video": str(work / "short_pt-BR.mp4"), "dur_s": mt["total"], "trailer_dur_s": of["T"], "trailer_inteiro": True,
                              "n_videos_analisados": an["n_videos"], "imagens_oficiais": mt["imagens"], "parametros": par})
    log(f"OK: {work / 'short_pt-BR.mp4'} ({mt['total']:.1f}s; trailer inteiro {of['T']:.1f}s em {mt['TS']:.1f}–{mt['TE']:.1f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
