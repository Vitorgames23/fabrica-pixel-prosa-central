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


def traduzir_sinopse(frases):
    """tradução pelo 3B só vale se passar: nomes preservados, tamanho, sem prefácio e VOLTA-E-MEIA (tradução de volta
    para o inglês precisa recuperar >= 45% das palavras de conteúdo). Reprovou = None (não inventa)."""
    manual = W / "sinopse_pt.txt"
    if manual.is_file() and manual.read_text(encoding="utf-8").strip():
        return re.sub(r"\s+", " ", manual.read_text(encoding="utf-8").strip())
    texto = " ".join(frases)
    nomes = {w for w in re.findall(r"\b[A-Z][a-zA-Z']{2,}\b", texto) if w not in ("The", "In", "As", "Every", "When", "After", "His", "Her", "They", "Their", "But", "And", "With", "For", "Season")}
    ult = ""
    for k in range(4):
        pedido = ("Traduza o texto abaixo para português do Brasil, fielmente, em 1 a 3 frases curtas, no estilo de fala. "
                  "NÃO acrescente nada, NÃO explique, NÃO comente. Mantenha os nomes próprios exatamente iguais. " + GLOSSARIO +
                  " Responda só com a tradução.\n\nTexto: " + texto + (f"\n(Tentativa anterior ruim: {ult})" if ult else ""))
        txt, _ = ia.chat(pedido, "traducao", "pixel", temperatura=0.1 + 0.1 * k, max_tokens=260)
        t = re.sub(r"\s+", " ", txt.strip().strip('"“”'))
        t = re.sub(r"^(Claro[!,.]?|Aqui está[^:]*:|Tradução:)\s*", "", t, flags=re.I).strip()
        ok = bool(t) and 0.55 <= len(t) / max(1, len(texto)) <= 1.9 and all(n.lower() in t.lower() for n in nomes) and not re.search(r"(?i)\b(the|and|with|their)\b", t)
        if ok:
            volta, _ = ia.chat("Translate this Portuguese text to English, literally. Answer only with the translation.\n\n" + t, "traducao", "pixel", temperatura=0.0, max_tokens=300)
            orig = _toks(re.sub(r"\b[A-Z][a-zA-Z']{2,}\b", " ", texto))
            rec = len(orig & _toks(volta)) / max(1, len(orig))
            print(f"volta-e-meia: {rec:.0%} das palavras de conteúdo recuperadas", flush=True)
            if rec >= 0.45:
                return t
            ult = "o sentido mudou na volta (palavras de conteúdo perdidas)"
        else:
            ult = "faltam nomes/ficou em inglês/tamanho fora"
    return None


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
    cred = {"titulo": fj.get("titulo") or "", "url": fj.get("url") or "", "canal": canal_of}
    total = float(perf["dur_alvo"])
    rot = {"titulo": f"{obra}: vale a pena? {'Review' if anime else 'Resumo'} sem spoiler"[:90], "tema": tema or obra, "obra": obra,
           "idioma": "pt-BR", "total_s": total, "texto_narracao": texto, "falas": falas, "abertura_honesta": abertura,
           "cenas": [{"a": 0.0, "b": total, "kind": "img", "png": "oficial/f_00.png", "fonte": "oficial", "z": "in", "head": ["..."]}],
           "subs": [], "traducoes": {}, "credito_trailer": cred, "servico_oficial": serv[0],
           "ia_local": {"modelo": ia.MODELO, "fase": "roteiro", "modo": "modelo-fixo+traducao-da-sinopse", "palavras": len(texto.split()), "problemas": []}}
    (W / "roteiro.json").write_text(json.dumps(rot, ensure_ascii=False, indent=1), encoding="utf-8")
    (W / "roteiro_ia.txt").write_text("\n".join(falas) + "\n", encoding="utf-8")
    print(f"roteiro por modelo: {len(texto.split())} palavras; sinopse: {sin_pt[:120]}")


if __name__ == "__main__":
    os.chdir(W)
    main()
