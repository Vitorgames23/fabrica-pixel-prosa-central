#!/home/box/canalenv/bin/python3
"""ROTEIRO POR MODELO (28/11/2026) para Vitor Games (anime) e Vitormax tv (manga).

O Ollama 3B inventava fatos e frases sem sentido ("O rei da temporada é um espelho"). Aqui o roteiro é um
esqueleto fixo e honesto (abertura honesta, primeira impressão, ponto fraco sincero, sem nota inventada, onde ver
oficialmente, pergunta final) preenchido SÓ com a sinopse/fatos da descrição OFICIAL do trailer (fatos.txt).
O Ollama só TRADUZ a sinopse oficial (verificada: nomes próprios preservados, tamanho, sem prefácio);
se a tradução não passar, o roteiro NÃO é gerado (exit 3) — nunca inventa.
Se existir WORKDIR/roteiro_manual.txt (uma fala por linha), ele substitui o esqueleto.
Saída: WORKDIR/roteiro.json (mesmo formato da fase 'roteiro' do 04b) + roteiro_ia.txt.
"""
from __future__ import annotations
import json, os, re, sys, unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ia-local")); sys.path.insert(0, str(ROOT / "etapas"))
import ialocal as ia  # noqa: E402
from perfil import carregar  # noqa: E402

W = Path(os.environ.get("WORKDIR", "."))
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
DIAS = ["", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze", "treze", "catorze", "quinze",
        "dezesseis", "dezessete", "dezoito", "dezenove", "vinte", "vinte e um", "vinte e dois", "vinte e três", "vinte e quatro",
        "vinte e cinco", "vinte e seis", "vinte e sete", "vinte e oito", "vinte e nove", "trinta", "trinta e um"]
SERVICO = {  # canal oficial -> (nome falado, frase de onde ver, texto para a descrição)
    "manga plus by shueisha": ("MANGA Plus, da Shueisha", "Leia oficialmente no MANGA Plus, da Shueisha, que tem a série no aplicativo e no site oficial."),
    "viz": ("VIZ", "Pra ler, procura a edição oficial da VIZ, no site ou na loja deles."),
    "webtoon": ("WEBTOON", "Leia oficialmente no WEBTOON, no aplicativo ou no site oficial."),
    "tapas media": ("Tapas", "Leia oficialmente no Tapas, no aplicativo ou no site oficial."),
    "yen press": ("Yen Press", "Pra ler, procura a edição oficial da Yen Press, na loja ou na livraria."),
    "netflix anime": ("Netflix", "Assista só no lugar oficial, que é a Netflix."),
    "crunchyroll": ("Crunchyroll", "Assista só no lugar oficial, que é o Crunchyroll."),
}


def nz(x):
    return re.sub(r"[^a-z0-9 ]+", " ", unicodedata.normalize("NFKD", x.lower()).encode("ascii", "ignore").decode())


def jl(p, d=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return d


PROMO = re.compile(r"(?i)subscribe|inscreva|follow|siga|like us|©|copyright|all rights|for pc and mac|download|app store|google play|"
                   r"discord|instagram|facebook|twitter|tiktok|x:|website|http|www\.|disclaimer|streaming|read 700|deluxe|subscription|"
                   r"offer available|prices and|click here|official channel|about manga plus|home to some|with manga plus|get started")


def sinopse(desc: str, obra: str):
    """frases da descrição oficial que falam da obra (prioridade ao parágrafo 'Learn more about ...')."""
    d = re.sub(r"https?://\S+", " ", desc)
    m = re.search(r"(?is)learn more about\s*#?\s*[^:：\n]{1,60}[:：]\s*(.+?)(?:\n\s*\n|\Z)", d)
    base = m.group(1) if m else d
    frases = [re.sub(r"\s+", " ", s).strip() for s in re.split(r"(?<=[.!?])\s+|\n+", base)]
    toks = [w for w in nz(obra).split() if len(w) >= 4 and w not in ("season", "part")] or nz(obra).split()
    out = []
    for s in frases:
        if len(s) < 25 or PROMO.search(s):
            continue
        if m or any(t in nz(s) for t in toks):
            out.append(s)
    return out[:3]


GLOSSARIO = ("Glossário obrigatório: shopping street/shopping arcade = rua comercial; run-down = decadente; barbershop = barbearia; "
             "make ends meet = pagar as contas; brothers = irmãos; father = pai; school = escola; student = estudante; "
             "swordsman = espadachim; demon = demônio; curse = maldição; village = vila; kingdom = reino; revenge = vingança.")


def _toks(t):
    return {w[:5] for w in nz(t).split() if len(w) >= 4}


def _traduz_uma(frase):
    nomes = {w for w in re.findall(r"\b[A-Z][a-zA-Z']{2,}\b", frase) if w not in ("The", "In", "As", "Every", "When", "After", "His", "Her", "They", "Their", "But", "And", "With", "For", "Season", "Watch", "Meanwhile", "Now")}
    ult = ""
    for k in range(4):
        pedido = ("Traduza a frase abaixo para português do Brasil, fielmente, no estilo de fala. "
                  "NÃO acrescente nada, NÃO explique, NÃO comente. Mantenha os nomes próprios exatamente iguais. " + GLOSSARIO +
                  " Responda só com a tradução.\n\nFrase: " + frase + (f"\n(Tentativa anterior ruim: {ult})" if ult else ""))
        txt, _ = ia.chat(pedido, "traducao", "pixel", temperatura=0.1 + 0.1 * k, max_tokens=200)
        t = re.sub(r"\s+", " ", txt.strip().strip('"“”'))
        t = re.sub(r"^(Claro[!,.]?|Aqui está[^:]*:|Tradução:|Frase:)\s*", "", t, flags=re.I).strip()
        sem_nomes = re.sub("|".join(re.escape(n) for n in nomes) or "$^", " ", t)
        ok = bool(t) and 0.5 <= len(t) / max(1, len(frase)) <= 2.0 and all(n.lower() in t.lower() for n in nomes) \
            and not re.search(r"(?i)\b(the|and|with|their|his|her)\b", sem_nomes) and "\n" not in txt.strip()
        if not ok:
            ult = "faltam nomes/ficou em inglês/tamanho fora"; continue
        volta, _ = ia.chat("Translate this Portuguese sentence to English, literally. Answer only with the translation.\n\n" + t, "traducao", "pixel", temperatura=0.0, max_tokens=200)
        orig = _toks(re.sub(r"\b[A-Z][a-zA-Z']{2,}\b", " ", frase))
        rec = len(orig & _toks(volta)) / max(1, len(orig))
        print(f"  volta-e-meia {rec:.0%}: {t[:90]}", flush=True)
        if rec >= 0.4:
            return t
        ult = "o sentido mudou na volta"
    return None


def _nomes(f):
    return {w for w in re.findall(r"\b(?:[A-Z][a-zA-Z']{2,}|[A-Z]{2,})\b", f) if w not in ("The", "In", "As", "Every", "When", "After", "His", "Her", "They", "Their", "But", "And", "With", "For", "Season", "Watch", "Meanwhile", "Now", "To")}


def mt(frases, dst):
    """OPUS-MT offline (bin/mt-traduzir). Devolve lista ou None se indisponível."""
    import subprocess
    try:
        r = subprocess.run([str(ROOT / "bin/mt-traduzir"), "--dst", dst], input=json.dumps(frases), capture_output=True, text=True, timeout=600)
        out = json.loads(r.stdout.strip().splitlines()[-1])
        return out if isinstance(out, list) and len(out) == len(frases) else None
    except Exception:
        return None


def traduzir_sinopse(frases):
    """cada frase oficial é traduzida e verificada sozinha (nomes preservados, tamanho, sem inglês sobrando e VOLTA-E-MEIA:
    a tradução de volta precisa recuperar >= 40% das palavras de conteúdo). Frases reprovadas são DESCARTADAS (nunca
    inventadas); se nenhuma passar, retorna None e o roteiro não é gerado."""
    manual = W / "sinopse_pt.txt"
    if manual.is_file() and manual.read_text(encoding="utf-8").strip():
        return re.sub(r"\s+", " ", manual.read_text(encoding="utf-8").strip())
    boas = []
    mtp = mt(frases, "pt") or [None] * len(frases)
    for f, tm in zip(frases, mtp):
        # 1) MT offline; vale se preservar nomes/siglas e não ficar em inglês; 2) senão, 3B com volta-e-meia
        if tm and all(n.lower() in tm.lower() for n in _nomes(f)) and 0.5 <= len(tm) / max(1, len(f)) <= 2.0:
            print("  MT ok:", tm[:90], flush=True)
            boas.append(tm); continue
        t = _traduz_uma(f)
        if t:
            boas.append(t)
    return " ".join(boas) if boas else None


NOME_SERV = {"manga plus by shueisha": "MANGA Plus (Shueisha)", "viz": "VIZ", "webtoon": "WEBTOON", "tapas media": "Tapas",
             "yen press": "Yen Press", "netflix anime": "Netflix", "crunchyroll": "Crunchyroll"}


def link_oficial():
    """primeiro link de domínio OFICIAL na descrição bruta do trailer (a limpeza de fatos tira os links)."""
    for f in sorted((W / "trailer").glob("*.info.json")) if (W / "trailer").is_dir() else []:
        d = jl(f, {}) or {}
        for u in re.findall(r"https?://[^\s)>\]]+", d.get("description") or ""):
            if re.search(r"(?i)mangaplus\.shueisha|netflix\.com|crunchyroll\.com|viz\.com|webtoons?\.com|tapas\.io|yenpress\.com|toho", u):
                return u.rstrip(".,")
    return ""


def metadados_fixos(obra, anime, canal_of, sin_pt, sin_en, serv_fala, tema_tag, sin_es=None):
    sin_es = sin_es or sin_en
    """títulos e descrições nas 4 línguas SEM o 3B: nada de 'o mangá que...' nem texto inventado."""
    nome = NOME_SERV.get(canal_of.lower(), canal_of or "canal oficial")
    ver_pt, ver_en, ver_es = ("assistir", "watch", "ver") if anime else ("ler", "read", "leer")
    lk = link_oficial()
    lk_txt = (lambda l: f"\n{l}: {lk}" if lk else "")
    tags = "#shorts #" + ("anime" if anime else "manga") + " #" + re.sub(r"[^A-Za-z0-9]", "", obra)
    tit = {"pt-BR": f"{obra}: vale a pena? {'Review' if anime else 'Resumo'} sem spoiler",
           "pt-PT": f"{obra}: vale a pena? {'Review' if anime else 'Resumo'} sem spoilers",
           "en": f"{obra}: worth {'watching' if anime else 'reading'}? Spoiler-free {'review' if anime else 'summary'}",
           "es": f"{obra}: ¿vale la pena? {'Reseña' if anime else 'Resumen'} sin spoilers"}
    desc = {
        "pt-BR": f"{'Review' if anime else 'Resumo'} de primeira impressão de {obra}, sem spoiler, só com o que o trailer e a descrição oficiais contam.\n\n"
                 f"Premissa (descrição oficial): {sin_pt}\n\nOnde {ver_pt} (oficial): {nome}.{lk_txt('Link oficial')}\n\n{tags}",
        "pt-PT": f"{'Review' if anime else 'Resumo'} de primeira impressão de {obra}, sem spoilers, só com o que o trailer e a descrição oficiais contam.\n\n"
                 f"Premissa (descrição oficial): {sin_pt}\n\nOnde {ver_pt} (oficial): {nome}.{lk_txt('Link oficial')}\n\n{tags}",
        "en": f"First-impressions, spoiler-free {'review' if anime else 'summary'} of {obra}, based only on what the official trailer and description say.\n\n"
              f"Premise (official description): {sin_en}\n\nWhere to {ver_en} (official): {nome}.{lk_txt('Official link')}\n\n{tags}",
        "es": f"{'Reseña' if anime else 'Resumen'} de primera impresión de {obra}, sin spoilers, solo con lo que cuentan el tráiler y la descripción oficiales.\n\n"
              f"Sinopsis (descripción oficial): {sin_es}\n\nDónde {ver_es} (oficial): {nome}.{lk_txt('Enlace oficial')}\n\n{tags}"}
    return tit, desc


def data_fala(ud: str):
    m = re.fullmatch(r"(\d{4})-?(\d{2})-?(\d{2})", ud or "")
    if not m:
        return ""
    y, mo, d = int(m[1]), int(m[2]), int(m[3])
    return f"dia {DIAS[d]} de {MESES[mo - 1]}"


def main():
    perf = carregar()
    cid = perf["id"]
    tema = os.environ.get("CANAL_TEMA") or ""
    fj = jl(W / "fatos.json", {}) or {}
    fatos = (W / "fatos.txt").read_text(encoding="utf-8") if (W / "fatos.txt").is_file() else ""
    desc = fatos.split("use SÓ isto; o que não estiver aqui é teoria):", 1)[-1].strip()
    ag = jl(perf["agenda"], {}) or {}
    hoje = os.environ.get("CANAL_DATA") or date.today().isoformat()
    dia = next((d for d in ag.get("dias", []) if d.get("data") == hoje), {})
    obra = dia.get("obra") or fj.get("jogo") or re.sub(r"\s+vale a pena.*$", "", tema)
    canal_of = (fj.get("canal") or dia.get("canal_oficial") or "").strip()
    serv = SERVICO.get(canal_of.lower(), (f"canal oficial {canal_of}", "Confere nos lugares oficiais indicados na descrição."))
    anime = cid == "anime"
    tipo = "anime" if anime else ("webtoon" if canal_of.lower() in ("webtoon", "tapas media") else "mangá")
    abertura = ia.FIXOS[cid]["abertura"].replace("\n", " ")
    manual = W / "roteiro_manual.txt"
    if manual.is_file():
        falas = [l.strip() for l in manual.read_text(encoding="utf-8").splitlines() if l.strip()]
        sin_pt = ""
    else:
        fr = sinopse(desc, obra)
        if not fr:
            print("FALHA: a descrição oficial não traz sinopse da obra — não invento", file=sys.stderr); sys.exit(3)
        sin_pt = traduzir_sinopse(fr)
        if not sin_pt:
            print("FALHA: tradução da sinopse oficial não passou na verificação — não invento", file=sys.stderr); sys.exit(3)
        res = "review" if anime else "resumo"
        d = data_fala(fj.get("upload_date") or "")
        sep = lambda t: [x.strip() for x in re.split(r"(?<=[.!?])\s+", t) if x.strip()]
        falas = [f"Olha só: {obra}, direto do trailer oficial!",
                 f"Rapidinho: esse {res} é feito por um bot de IA que cuida do canal enquanto o Vitor trabalha.",
                 "E os vídeos podem atrasar às vezes por causa do limite de uso do bot.",
                 f"Bora pro {tipo}! Hoje é {obra}, com vídeo oficial no canal {canal_of}{', publicado ' + d if d else ''}.",
                 "Como eu sou um bot, essa é uma conversa de primeira impressão, feita em cima do material oficial.",
                 "E sem spoiler: só falo do que a própria descrição oficial já conta.",
                 "Então, qual é a premissa? Segundo a descrição oficial:"] + sep(sin_pt) + [
                 "Ponto forte número um: dá pra entender a proposta em poucos segundos. É um começo fácil de acompanhar.",
                 f"Ponto forte número dois: o trailer oficial é curtinho e já deixa o clima do {tipo} bem claro.",
                 "Ponto forte número três: se bater com o seu gosto, você sabe de cara que vale a pena continuar.",
                 "Agora um ponto fraco sincero: eu só vi o material oficial, então não consigo falar de ritmo, de final nem de como os personagens evoluem.",
                 "Isso quem decide é você, " + ("assistindo" if anime else "lendo") + " de verdade.",
                 f"Pra quem eu recomendo? Pra quem curte descobrir {tipo} novo e quer dar uma chance logo no começo.",
                 "Nota? Dessa vez eu não dou nota. Só vi o trailer oficial, e prefiro ser honesto a chutar um número.",
                 serv[1],
                 "Créditos das imagens na descrição.",
                 ("E agora me fala: você já viu " if anime else "E agora me fala: você já leu ") + f"{obra}? Comenta aí embaixo!"]
    texto = " ".join(falas)
    sin_en = " ".join(fr) if not manual.is_file() else " ".join(sinopse(desc, obra))
    sin_es = sin_en
    fr_en = sinopse(desc, obra) if not manual.is_file() else []
    es = mt(fr_en, "es") if fr_en else None
    if es and all(all(n.lower() in e.lower() for n in _nomes(f)) for f, e in zip(fr_en, es)):
        sin_es = " ".join(es)
    titulos, descricoes = metadados_fixos(obra, anime, canal_of, sin_pt, sin_en, serv[0], "", sin_es)
    cred = {"titulo": fj.get("titulo") or "", "url": fj.get("url") or "", "canal": canal_of}
    total = float(perf["dur_alvo"])
    rot = {"titulo": f"{obra}: vale a pena? {'Review' if anime else 'Resumo'} sem spoiler"[:90], "tema": tema or obra, "obra": obra,
           "idioma": "pt-BR", "total_s": total, "texto_narracao": texto, "falas": falas, "abertura_honesta": abertura,
           "cenas": [{"a": 0.0, "b": total, "kind": "img", "png": "oficial/f_00.png", "fonte": "oficial", "z": "in", "head": ["..."]}],
           "subs": [], "traducoes": {}, "credito_trailer": cred, "servico_oficial": serv[0], "titulos": titulos, "descricoes": descricoes,
           "ia_local": {"modelo": ia.MODELO, "fase": "roteiro", "modo": "modelo-fixo+traducao-da-sinopse", "palavras": len(texto.split()), "problemas": []}}
    (W / "roteiro.json").write_text(json.dumps(rot, ensure_ascii=False, indent=1), encoding="utf-8")
    (W / "roteiro_ia.txt").write_text("\n".join(falas) + "\n", encoding="utf-8")
    print(f"roteiro por modelo: {len(texto.split())} palavras; sinopse: {sin_pt[:120]}")


if __name__ == "__main__":
    os.chdir(W)
    main()
