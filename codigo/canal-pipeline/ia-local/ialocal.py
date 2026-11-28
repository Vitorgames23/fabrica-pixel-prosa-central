"""Cliente da IA local (Ollama) da Fábrica. Usado por bin/ia-local, etapas/04b_ia_local.py e bin/ia-local-aprender.
Só fala com http://127.0.0.1:11434 (Ollama na própria máquina). Sem chaves, sem nuvem."""
from __future__ import annotations
import json, os, re, subprocess, sys, time, urllib.request
from pathlib import Path

DIR = Path(__file__).resolve().parent
K = DIR / "conhecimento"
HOST = os.environ.get("OLLAMA_HOST_URL", "http://127.0.0.1:11434")
MODELO = os.environ.get("IA_LOCAL_MODELO", "pixel-prosa")
SERVIR = "/home/box/tools/ollama/servir.sh"
sys.path.insert(0, str(DIR.parent / "etapas"))
from perfil import carregar  # noqa: E402
from roteiro_regras import filtrar_falas, revisar, e_metadado  # noqa: E402

PALAVRAS = {"pixel": (330, 390), "anime": (220, 320), "manga": (220, 320)}
LANGS = ["pt-BR", "pt-PT", "en", "es"]


def _post(path, body, timeout=900):
    req = urllib.request.Request(HOST + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def ligado():
    try:
        with urllib.request.urlopen(HOST + "/api/version", timeout=3) as r:
            return json.loads(r.read().decode()).get("version")
    except Exception:
        return None


def garantir():
    if ligado():
        return True
    subprocess.run([SERVIR], capture_output=True, timeout=60)
    return bool(ligado())


def ler(p):
    f = K / p
    return f.read_text(encoding="utf-8").strip() if f.is_file() else ""


def historico(cid, n=10):
    """últimos temas/títulos do canal (historico.md + publicados.json + agenda)."""
    p = carregar(cid)
    base = Path(p["saida"])
    linhas = []
    try:
        for ln in (base / "historico.md").read_text(encoding="utf-8").splitlines():
            if re.match(r"\|\s*\d{4}-\d{2}-\d{2}", ln):
                c = [x.strip() for x in ln.strip("|").split("|")]
                linhas.append(f"- {c[0]}: {c[1][:90]} — \"{c[2][:80]}\"")
    except Exception:
        pass
    try:
        for v in json.loads((base / "publicados.json").read_text(encoding="utf-8")).get("videos", [])[-n:]:
            extra = f" ({v['views']} views)" if v.get("views") else ""
            linhas.append(f"- {v.get('data')}: {v.get('tipo')} \"{v.get('titulo')}\"{extra}")
    except Exception:
        pass
    ag = []
    try:
        for d in json.loads((base / "agenda.json").read_text(encoding="utf-8")).get("dias", [])[:7]:
            ag.append(f"- {d.get('data')}: {d.get('tema')}")
    except Exception:
        pass
    out = "## Histórico recente do canal (não repetir)\n" + ("\n".join(dict.fromkeys(linhas[-n:])) or "- (vazio)")
    if ag:
        out += "\n\n## Agenda planejada\n" + "\n".join(ag)
    return out


def regras_vitor(cid):
    """21/11/2026: regras do Vitor (arquivo único) + linha da agenda do dia. Nunca lê arquivos de token."""
    import json as _json
    from datetime import date as _date
    try:
        r = _json.loads(Path("/home/box/tools/canal-pipeline/regras.json").read_text(encoding="utf-8"))
    except Exception:
        return ""
    txt = "## REGRAS FIXAS DO VITOR (valem acima de tudo)\n" + "\n".join("- " + x for x in r.get("para_ia_local", []))
    if cid == "pixel":
        try:
            ag = _json.loads(Path(r["pixel"]["agenda"]).read_text(encoding="utf-8"))
            hoje = os.environ.get("CANAL_DATA") or _date.today().isoformat()
            d = next((x for x in ag.get("dias", []) if x.get("data") == hoje), None)
            if d:
                txt += f"\n## Agenda de hoje ({hoje}): tipo {d.get('tipo')} — {d.get('tema')}"
        except Exception:
            pass
    return txt


def contexto(tarefa, cid):
    partes = [f"# Canal de hoje: {carregar(cid)['nome']}", regras_vitor(cid) if tarefa != "traducao" else "",
              ler(f"{cid}/canal.md"), ler(f"tarefas/{tarefa}.md")]
    ap = ler("aprendizados.md")
    if ap:
        partes.append("## Aprendizados recentes (melhoram estilo/temas/títulos; nunca mudam as regras fixas)\n"
                      + "\n".join(ap.splitlines()[-40:]))
    if tarefa in ("pauta", "roteiro", "titulo"):
        partes.append(historico(cid))
    return "\n\n".join(x for x in partes if x)


def chat(prompt, tarefa="livre", cid="pixel", json_mode=False, temperatura=None, max_tokens=None, sistema_extra=""):
    if not garantir():
        raise SystemExit("Ollama não está ligado e não consegui ligar (veja /tmp/ollama.log)")
    msgs = [{"role": "system", "content": contexto(tarefa, cid) + ("\n\n" + sistema_extra if sistema_extra else "")},
            {"role": "user", "content": prompt}]
    opts = {}
    if temperatura is not None:
        opts["temperature"] = temperatura
    if max_tokens:
        opts["num_predict"] = max_tokens
    body = {"model": MODELO, "messages": msgs, "stream": False, "options": opts, "keep_alive": "10m"}
    if json_mode:
        body["format"] = "json"
    t0 = time.time()
    r = _post("/api/chat", body)
    txt = r.get("message", {}).get("content", "").strip()
    meta = {"segundos": round(time.time() - t0, 1), "tokens": r.get("eval_count"),
            "tok_s": round(r.get("eval_count", 0) / max(1e-9, r.get("eval_duration", 1) / 1e9), 1),
            "prompt_tokens": r.get("prompt_eval_count")}
    return txt, meta


def json_de(txt):
    try:
        return json.loads(txt)
    except Exception:
        m = re.search(r"\{.*\}", txt, re.S)
        try:  # 21/11/2026: JSON cortado pela IA -> None (quem chama tenta de novo), em vez de derrubar a etapa
            return json.loads(m.group(0)) if m else None
        except Exception:
            return None


# ---------- validações ----------
def checar_roteiro(texto, cid):
    p = carregar(cid)
    lo, hi = PALAVRAS.get(cid, (240, 390))
    n = len(texto.split())
    low = texto.lower()
    probs = []
    if n < lo:
        probs.append(f"curto: {n} palavras (mínimo {lo})")
    if n > hi:
        probs.append(f"longo: {n} palavras (máximo {hi})")
    if not re.search(r"\b(ia|bot)\b", low[:600]):
        probs.append("sem abertura honesta (IA/bot) no começo")
    if "limite" not in low[:700]:
        probs.append("sem aviso de atraso pelo limite do bot no começo")
    if _FINGE_VITOR.search(texto):
        probs.append("finge ser o Vitor (proibido)")
    proib = [x for x in p.get("proibidos", []) if x in low]
    if proib:
        probs.append(f"termos proibidos: {proib}")
    if "?" not in texto[-400:]:
        probs.append("sem pergunta final")
    metas = [ln for ln in texto.splitlines() if e_metadado(ln)]
    if metas:
        probs.append(f"metadados no roteiro ({len(metas)} linha(s)): {metas[0][:80]}")
    return n, probs


_ECO = re.compile(r"(responda só|uma fala por linha|sem títulos|marcaç|umas? \d+ palavras|usando só os fatos|"
                  r"diga se é|explique a premissa|mini-ganchos? a cada|não repita|falas novas|instruç|escreva (só|a|o) )", re.I)


_FINGE_VITOR = re.compile(r"\b(vitor aqui|aqui é o vitor|eu sou o vitor|sou o vitor|eu, vitor)\b", re.I)


def limpar_falas(txt):
    out = []
    for ln in txt.splitlines():
        ln = re.sub(r"^\s*(\d+[\.\)]|[-*•]|\[.*?\]|\(.*?\)|narrador:|fala:)\s*", "", ln, flags=re.I).strip()
        ln = ln.strip('"“” ')
        ln = re.sub(r"^\**(gancho|mini-?gancho|aviso( honesto)?|fato( confirmado)?|teoria|premissa|tipo da obra|"
                    r"pergunta( final)?|cta|abertura|fechamento|nota)\**\s*:\s*", "", ln, flags=re.I).strip()
        if not ln or ln.startswith("#") or ln.lower().startswith(("título", "titulo", "cena", "roteiro")):
            continue
        if re.match(r"^\*+[^*]{0,60}:\*+", ln):  # rótulo markdown tipo '*Fatos concretos:**'
            ln = re.sub(r"^\*+[^*]{0,60}:\*+\s*", "", ln).strip()
        ln = ln.replace("**", "").strip("* ").strip()
        if _FINGE_VITOR.search(ln):
            continue  # regra fixa: o bot nunca finge ser o Vitor
        if not ln or _ECO.search(ln) or ln.endswith(":") or ln.endswith(","):
            continue  # o 3b às vezes repete a instrução do bloco
        out.append(ln)
    return "\n".join(out)


# ---------- roteiro por BLOCOS (o 3b escreve curto: cada bloco tem meta de palavras) ----------
FIXOS = {
    "pixel": {"abertura": "Sou a IA do Pixel Prosa, cuidando do canal enquanto o Vitor trampa.\nAtrasou? Foi o limite do bot. Bora!",
              "teoria": "Agora vem a parte que ninguém tá vendo.\nAtenção: daqui pra frente é teoria minha.\nSó teoria, hein?",
              "aviso": "Repito: ninguém confirmou nada disso.\nÉ só o meu palpite."},
    "anime": {"abertura": "Esse review é feito por um bot de IA que cuida do canal enquanto o Vitor trabalha.\nAtrasou? Foi o limite do bot.",
              "teoria": "", "aviso": "Essa é a minha opinião, tá? Sem spoiler pesado."},
    "manga": {"abertura": "Esse resumo é feito por um bot de IA que cuida do canal enquanto o Vitor trabalha.\nAtrasou? Foi o limite do bot.",
              "teoria": "", "aviso": "Lê sempre na versão oficial, que ajuda o autor."},
}
BLOCOS = {
    "pixel": [("gancho", 8, "Escreva SÓ o gancho: 1 ou 2 falas curtas (máximo 8 palavras no total) que já entram no assunto com um achado ou pergunta, usando SÓ fatos confirmados. Comece com 'Ae.' ou 'Olha só'. NÃO afirme evolução ('X evoluiu para Y') nem invente nomes de empresa."),
              ("fatos1", 95, "Escreva a PRIMEIRA parte dos FATOS com suas palavras (o que aconteceu no jogo/trailer). PROIBIDO dizer que um Pokémon evoluiu para outro ou que iniciais formam linha evolutiva, a menos que isso esteja explícito nos fatos. Nomes oficiais iguais aos dos fatos (Pokémon Company). NÃO copie rótulos (Tema do dia, Jogo, Fonte oficial, Publicado em, URL, Duração, Song, Artist) nem datas ISO, créditos legais (ASCAP, Published by, Courtesy of) nem 'Últimas falas já escritas'. Depois da abertura, cada fala é sobre o jogo ou a teoria. Umas {n} palavras, uma por linha. Termine com 'Mas segura aí.'"),
              ("fatos2", 95, "Escreva a SEGUNDA parte dos FATOS (outros detalhes dos fatos fornecidos, o que muda pra quem joga), umas {n} palavras, uma fala por linha. Comece com 'E não para por aí.' Não repita a primeira parte."),
              ("FIXO:teoria", 0, ""),
              ("teoria", 100, "Escreva a TEORIA (palpite seu, sem certeza: 'Eu acho que...', 'Será que...?'), seguindo os 5 passos: aponta o detalhe, o que parece, 'mas de perto...', a tese, empolgação. Umas {n} palavras, uma fala por linha. Não diga que é oficial."),
              ("FIXO:aviso", 0, ""),
              ("final", 25, "Escreva o FECHAMENTO: 2 a 4 falas com uma pergunta real para o público sobre a teoria, e termine com 'Comenta aí!'.")],
    "anime": [("gancho", 8, "Escreva SÓ o gancho: 1 ou 2 falas curtas (máx 8 palavras) que já dizem o anime e provocam (ex.: 'Esse anime é o hype do momento?')."),
              ("premissa", 70, "Explique a PREMISSA do anime sem spoiler grande, usando só os fatos fornecidos, umas {n} palavras, uma fala por linha."),
              ("fortes", 70, "Fale dos PONTOS FORTES (animação, personagens, ritmo, trilha), umas {n} palavras, uma fala por linha. Comece com um mini-gancho tipo 'Mas o que deixa ele bom?'."),
              ("fracos", 45, "Fale dos PONTOS FRACOS com sinceridade, umas {n} palavras, uma fala por linha."),
              ("nota", 45, "Dê a NOTA de 0 a 10 por extenso e diga PRA QUEM você recomenda, e onde assistir oficialmente (só se estiver nos fatos; senão 'confere nos serviços oficiais'). Umas {n} palavras."),
              ("FIXO:aviso", 0, ""),
              ("final", 20, "Escreva o FECHAMENTO: uma pergunta real para o público (ex.: que nota você dá?) e termine com 'Comenta aí!'.")],
    "manga": [("gancho", 8, "Escreva SÓ o gancho: 1 ou 2 falas curtas (máx 8 palavras) com o nome da obra e uma provocação."),
              ("premissa", 75, "Diga se é mangá, manhwa ou manhua e explique a PREMISSA sem spoiler pesado, usando só os fatos fornecidos, umas {n} palavras, uma fala por linha."),
              ("porque", 75, "Diga POR QUE VALE A PENA ler (arte, personagens, reviravoltas) e um ponto fraco sincero, umas {n} palavras, uma fala por linha. Comece com 'Mas segura aí.'"),
              ("praquem", 50, "Diga PRA QUEM é e ONDE LER OFICIALMENTE (só se estiver nos fatos; senão 'procura a versão oficial no app ou na editora'). Umas {n} palavras."),
              ("FIXO:aviso", 0, ""),
              ("final", 20, "Escreva o FECHAMENTO: uma pergunta real para o público e termine com 'Comenta aí!'.")],
}


def _n(l):
    return re.sub(r"[^\w]", "", l.lower())


def dedup(novas, ja):
    """tira falas repetidas (o 3b costuma ecoar o 'roteiro até aqui') e gagueira tipo 'Mas, Mas'."""
    vistos = {_n(x) for x in ja.splitlines() if x.strip()}
    out = []
    for l in novas.splitlines():
        l = re.sub(r"\b(\w+)[,.]?\s+\1\b", r"\1", l, flags=re.I).strip()
        k = _n(l)
        if not k or k in vistos or any(len(k) > 25 and (k in v or v in k) for v in vistos if len(v) > 25):
            continue
        vistos.add(k)
        out.append(l)
    return "\n".join(out)


def corrupcao_roteiro(texto, fatos=""):
    """Identifica padrões de saída quebrada; não substitui a checagem factual."""
    if re.search(r"[{}]", texto):
        return "marcacao de objeto no texto falado"
    if re.search(r"\b\d{3,}:\d{1,2}:\d{1,2}\b", texto):
        return "sequencia numerica malformada"
    for m in re.finditer(r"(?<!\d)(\d)\1{4,}(?!\d)", texto):
        if not re.search(r"(?<!\d)" + re.escape(m.group(0)) + r"(?!\d)", fatos):
            return "digitos repetidos sem fonte"
    return ""


def roteiro(cid, tema, fatos="", tentativas=2):
    """monta o roteiro em blocos, com abertura honesta e avisos FIXOS (não dependem do modelo)."""
    fixos, blocos = FIXOS.get(cid, FIXOS["pixel"]), BLOCOS.get(cid, BLOCOS["pixel"])
    base = (f"Tema do vídeo de hoje: {tema}\nFatos confirmados (use só estes como fato):\n"
            f"{fatos or '(nenhum fato extra: o que não for fato vira teoria/opinião)'}\n"
            "Regras: copie nomes oficiais exatamente (ex.: Pokémon Company; nunca invente 'Poképany' nem troque letras). "
            "Não afirme que um Pokémon evoluiu para outro, nem que iniciais formam uma linha evolutiva, "
            "a menos que isso esteja explícito nos fatos. O que não estiver nos fatos só entra como teoria, depois do aviso.\n\n")
    partes, hist, total = [], [], 0.0
    blocos_corrompidos = []
    for nome, n, instr in blocos:
        if nome.startswith("FIXO:"):
            partes.append(fixos[nome[5:]])
            if nome == "FIXO:teoria" or not partes:
                pass
            continue
        feito = "\n".join(partes)
        ult = "\n".join(feito.splitlines()[-3:])
        pedido = base + (f"Últimas falas já escritas (NÃO repita nada disso):\n{ult}\n\n" if ult else "") + instr.format(n=n) + \
            "\nResponda só com as falas novas, uma por linha, sem títulos nem marcações."
        melhor = ""
        rejeicoes = 0
        for k in range(tentativas):
            txt, meta = chat(pedido, "roteiro", cid, max_tokens=max(60, int(n * 2.6)), temperatura=0.45 if k == 0 else 0.25)
            total += meta["segundos"]
            erro = corrupcao_roteiro(txt, fatos)
            if erro:
                rejeicoes += 1
                hist.append({"bloco": nome, "rejeitado": erro, **meta})
                continue
            t = dedup(limpar_falas(txt), "\n".join(partes))
            if nome == "gancho":
                t = "\n".join(t.splitlines()[:2])
                if len(t.split()) > 12:
                    t = t.splitlines()[0]
            if nome == "final" and "comenta a" in t.lower():
                ls = t.splitlines()
                i = next(i for i, x in enumerate(ls) if "comenta a" in x.lower())
                t = "\n".join(ls[:i + 1])
            hist.append({"bloco": nome, "palavras": len(t.split()), "meta": n, **meta})
            if len(t.split()) > len(melhor.split()):
                melhor = t
            if len(t.split()) >= n * 0.75:
                break
        if rejeicoes and not melhor:
            blocos_corrompidos.append(nome)
        partes.append(melhor)
        if nome == "gancho":
            partes.append(fixos["abertura"])
    texto = "\n".join(x for x in partes if x.strip())
    lo, hi = PALAVRAS.get(cid, (240, 390))
    # curto demais: pede um complemento na parte de fatos
    for _rep in range(2):
      if len(texto.split()) >= lo:
        break
      if True:
        falta = lo - len(texto.split()) + 20
        txt, meta = chat(base + "Roteiro até aqui:\n" + texto + f"\n\nEscreva mais umas {falta} palavras de FATOS e detalhes "
                         "concretos (sem repetir) para entrar ANTES da teoria. Só as falas, uma por linha.", "roteiro", cid,
                         max_tokens=int(falta * 2.6), temperatura=0.3)
        total += meta["segundos"]
        erro = corrupcao_roteiro(txt, fatos)
        if erro:
            hist.append({"bloco": "complemento", "rejeitado": erro, **meta})
            continue
        extra = dedup(limpar_falas(txt), texto)
        hist.append({"bloco": "complemento", "palavras": len(extra.split()), **meta})
        marca = fixos["teoria"].split("\n")[0] if fixos["teoria"] else fixos["aviso"].split("\n")[0]
        texto = texto.replace(marca, extra + "\n" + marca, 1) if marca in texto else texto + "\n" + extra
    if "?" not in texto[-400:]:  # garante a pergunta final real (regra do canal)
        perg = {"pixel": "E aí, você acredita nessa teoria?", "anime": "E você, que nota dá pra esse anime?",
                "manga": "E você, já leu? Vale a pena?"}.get(cid, "E você, o que acha?")
        ls = texto.splitlines()
        i = next((i for i in range(len(ls) - 1, -1, -1) if "comenta a" in ls[i].lower()), len(ls))
        ls.insert(i, perg)
        if not any("comenta a" in x.lower() for x in ls):
            ls.append("Comenta aí!")
        texto = "\n".join(ls)
    falas = [ln.strip() for ln in texto.splitlines() if ln.strip()]
    falas, cortes = filtrar_falas(falas)
    if cortes:
        hist.append({"bloco": "filtro-metadado", "cortes": cortes[:20]})
    texto = "\n".join(falas)
    n, probs = checar_roteiro(texto, cid)
    probs = list(probs) + revisar(falas)
    erro_final = corrupcao_roteiro(texto, fatos)
    if erro_final:
        blocos_corrompidos.append("texto_final")
    if blocos_corrompidos:
        probs.append("corrupcao no roteiro: " + ", ".join(blocos_corrompidos))
    return texto, {"tentativas": hist, "segundos_total": round(total, 1), "ok": not probs, "problemas": probs, "palavras": n, "blocos_corrompidos": blocos_corrompidos}


def roteiro_livre(cid, tema, fatos="", tentativas=3):
    lo, hi = PALAVRAS.get(cid, (240, 390))
    alvo = (lo + hi) // 2
    pedido = (f"Escreva o roteiro falado completo do vídeo de hoje.\nTema: {tema}\n"
              f"Fatos confirmados (use só estes como fato):\n{fatos or '(nenhum fato extra: deixe claro o que é teoria)'}\n\n"
              f"Tamanho: cerca de {alvo} palavras ({lo}–{hi}). Uma fala por linha.")
    hist, total = [], 0.0
    texto, meta = "", {}
    for k in range(tentativas):
        txt, meta = chat(pedido if k == 0 else pedido + "\n\nCorrija estes problemas da versão anterior: "
                         + "; ".join(probs) + ("\nVersão anterior:\n" + texto if texto else ""),
                         "roteiro", cid, max_tokens=1400)
        total += meta["segundos"]
        texto = limpar_falas(txt)
        n, probs = checar_roteiro(texto, cid)
        hist.append({"tentativa": k + 1, "palavras": n, "problemas": probs, **meta})
        if not probs:
            break
    return texto, {"tentativas": hist, "segundos_total": round(total, 1), "ok": not probs, "problemas": probs}


def traduzir(falas, lang, tentativas=3):
    """traduz mantendo a contagem; recusa resposta que só devolve o português (o 3b faz isso às vezes)."""
    pedido_lang = {
        "pt-PT": ("Adapta cada frase para o português de Portugal, mantendo o mesmo sentido e o mesmo tamanho "
                  "(usa 'tu' e 'estás a fazer' em vez de 'você' e 'fazendo').", 0.0),
        "en": ("Translate these lines into natural American ENGLISH, short spoken style.", 0.5),
        "es": ("Traduce estas frases al ESPAÑOL latino neutro, estilo hablado y corto.", 0.5),
    }
    instr, max_igual = pedido_lang.get(lang, (f"Traduza para {lang}.", 0.5))
    out = []
    NB = int(os.environ.get("IA_TRAD_BLOCO", "14"))   # 28/11: anime/manga usam 5 (o 3b erra a contagem em listas longas)
    for i in range(0, len(falas), NB):  # blocos de 14 (o 3b erra a contagem em listas longas)
        bloco = falas[i:i + NB]
        res, motivo = None, ""
        for k in range(tentativas):
            txt, _m = chat(f"{instr} Devolva exatamente {len(bloco)} itens, na mesma ordem.\n"
                           + json.dumps({"falas": bloco}, ensure_ascii=False) + (f"\nATENÇÃO: {motivo}" if motivo else ""),
                           "traducao", "pixel", json_mode=True, temperatura=0.2 + 0.1 * k)
            d = json_de(txt) or {}
            f = d.get("falas") if isinstance(d, dict) else None
            if not (isinstance(f, list) and len(f) == len(bloco) and all(isinstance(x, str) and x.strip() for x in f)):
                motivo = f"a resposta anterior não tinha {len(bloco)} itens"
                continue
            iguais = sum(1 for x, y in zip(f, bloco) if _n(x) == _n(y) and len(_n(y)) > 6)
            longos = sum(1 for y in bloco if len(_n(y)) > 6) or 1
            if lang != "pt-PT" and iguais / longos > max_igual:
                motivo = "a resposta anterior ficou em português; traduza de verdade"
                continue
            if lang == "pt-PT":
                tok = lambda t: set(re.findall(r"\w{3,}", t.lower()))
                ruins = sum(1 for x, y in zip(f, bloco) if tok(y) and len(tok(x) & tok(y)) / len(tok(y)) < 0.25)
                if ruins > max(1, len(bloco) // 4):
                    motivo = "a resposta anterior mudou o sentido das frases; adapte cada frase, não invente"
                    continue
            res = [x.strip() for x in f]
            break
        if res is None:
            raise SystemExit(f"tradução {lang} falhou no bloco {i // 14 + 1}: {motivo}")
        out += res
    return out
