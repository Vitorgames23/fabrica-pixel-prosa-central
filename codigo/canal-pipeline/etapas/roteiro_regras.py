#!/usr/bin/env python3
"""Regras de roteiro da fábrica: corta metadados/preenchimento e exige
conteúdo de jogo ou teoria depois da abertura honesta.

Usado por ialocal, 04b_ia_local, fabrica-checar-fatos, fabrica-autonoma
e a revisão automática antes da voz. Só biblioteca padrão.
"""
from __future__ import annotations
import re

# Linhas que o modelo costuma LER de fatos.txt / do próprio prompt.
RE_METADADO = re.compile(
    r"(?i)^("
    r"tema\s+do\s+dia\s*:"
    r"|jogo\s*:"
    r"|fonte\s+oficial\s*:"
    r"|url\s*:"
    r"|publicado\s+em\s*:"
    r"|dura[cç][aã]o(\s+do\s+v[ií]deo[-\s]*fonte)?\s*:"
    r"|song\s*:"
    r"|artist\s*:"
    r"|written\s+by\b"
    r"|published\s+by\b"
    r"|courtesy\s+of\b"
    r"|channel\s*:"
    r"|canal\s*:"
    r"|t[ií]tulo\s*:"
    r"|upload(\s+date)?\s*:"
    r"|\d{1,3}([.\s]?\d{3})*\s*(views|visualiza[cç][oõ]es|inscritos)\b"
    r"|https?://"
    r"|[uú]ltimas\s+falas\s+j[aá]\s+escritas\s*:"
    r"|fatos\s+extra[ií]dos\b"
    r"|use\s+s[oó]\s+isto\b"
    r")"
)

# Créditos legais / lixo de descrição que nunca deve ser falado.
RE_LEGAL = re.compile(
    r"(?i)("
    r"\bASCAP\b|\bGMR\b|\bBMI\b|\bUMG\b"
    r"|Universal Music (Works|Enterprises|Publishing)"
    r"|Wixen Music"
    r"|NotoriousJBP"
    r"|Wild Gator Music"
    r"|Gone Gator Music"
    r"|on behalf of"
    r"|a Division of"
    r"|Recordings,\s*Inc"
    r")"
)

RE_ISO_DATA = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")
RE_CAMPO = re.compile(r"(?i)^(publicado|fonte|tema|jogo|url|dura[cç][aã]o|song|artist|canal|channel|t[ií]tulo)\s*:")

# Palavras de jogo/teoria — se a linha (depois da abertura) não tiver nenhuma
# e também não for mini-gancho/CTA, é preenchimento.
RE_JOGO_OU_TEORIA = re.compile(
    r"(?i)("
    r"jogo|game|trailer|clipe|cena|imagem|gameplay|mapa|personagem|npc"
    r"|trilha|m[uú]sica|can[cç][aã]o|letra|faixa|som|est[uú]dio|dev"
    r"|rockstar|minecraft|roblox|gta|pokemon|pokémon|clash|brawl"
    r"|teoria|palpite|acho que|ser[aá] que|ningu[eé]m confirmou"
    r"|oficial|lan[cç]amento|edição|update|season|temporada|boss"
    r"|anime|mang[aá]|manhwa|manhua|epis[oó]dio|cap[ií]tulo|obra"
    r"|premissa|anima[cç][aã]o|spoiler|nota|recomendo"
    r")"
)
RE_MINI_OU_CTA = re.compile(
    r"(?i)("
    r"segura a[ií]|n[aã]o para por a[ií]|ningu[eé]m t[aá] vendo"
    r"|aten[cç][aã]o:|s[oó] teoria|daqui pra frente"
    r"|comenta a[ií]|e a[ií]\b|o que (voc[eê]|acharam|acham)"
    r"|repito:|palpite|ningu[eé]m confirmou"
    r")"
)
RE_ABERTURA = re.compile(
    r"(?i)("
    r"sou a ia\b|bot de ia\b|enquanto o vitor"
    r"|atrasou\??|limite do bot|cuidando do canal"
    r"|esse review [eé] feito|esse resumo [eé] feito"
    r")"
)

# Headlines de tela que nunca devem aparecer.
RE_HEAD_PROIBIDO = re.compile(
    r"(?i)("
    r"publicado|2023\d{4}|20\d{6}|dura[cç][aã]o|v[ií]deo-fonte"
    r"|atrasou|limite|bora\b|fonte oficial|tema do dia"
    r"|ascap|courtesy|written|views|visualiza"
    r"|[uú]ltimas falas|jogo fonte"
    r")"
)

HEAD_STOP = {
    "aqui", "isso", "esse", "essa", "este", "esta", "mano", "cara", "olha", "porque",
    "quando", "entao", "então", "tipo", "agora", "tambem", "também", "ainda", "muito",
    "pra", "para", "com", "uma", "uns", "umas", "pelo", "pela", "como", "depois",
    "antes", "sobre", "entre", "pode", "podem", "deve", "foi", "vai", "vão", "ser",
    "tem", "têm", "ter", "está", "estão", "isso", "aquele", "ninguém", "ninguem",
    "você", "voces", "vocês", "dele", "dela", "desse", "nessa", "neste", "oficial",
    "fonte", "tema", "dia", "jogo", "trailer",  # 'trailer' can be used if with game words; filtered by length/order
}


def e_metadado(frase: str) -> bool:
    t = (frase or "").strip()
    if not t:
        return False
    if RE_METADADO.search(t) or RE_CAMPO.match(t) or RE_LEGAL.search(t):
        return True
    if RE_ISO_DATA.search(t) and len(t) < 80:
        return True
    # linha que é só um rótulo + valor curto
    if re.match(r"(?i)^[A-Za-zÀ-ÿ0-9 _-]{2,24}:\s+\S+", t) and len(t.split()) <= 8:
        if re.match(r"(?i)^(tema|jogo|fonte|url|publicado|dura[cç][aã]o|song|artist|written|published|courtesy|canal|channel|t[ií]tulo)\b", t):
            return True
    return False


def e_abertura(frase: str) -> bool:
    return bool(RE_ABERTURA.search(frase or ""))


def e_gancho_curto(frase: str, i: int) -> bool:
    return i == 0 and len((frase or "").split()) <= 12


RE_ECO_PROMPT = re.compile(
    r"(?i)([uú]ltimas falas j[aá] escritas|responda s[oó] com|uma fala por linha|"
    r"sem t[ií]tulos nem marca|fatos confirmados \(use|escreva (s[oó]|a PRIMEIRA|a SEGUNDA))"
)


def e_conteudo(frase: str) -> bool:
    """True se a fala pode ficar depois da abertura (jogo, teoria, mini-gancho, CTA)."""
    t = frase or ""
    if e_metadado(t) or RE_ECO_PROMPT.search(t):
        return False
    if RE_MINI_OU_CTA.search(t) or RE_JOGO_OU_TEORIA.search(t):
        return True
    # nomes próprios / frases normais depois da abertura: assume conteúdo,
    # a menos que seja eco de instrução ou linha vazia de sentido.
    if len(t.split()) >= 3 and not t.lower().startswith(("escreva ", "responda ", "use s")):
        return True
    return bool(t.strip())


def problemas_fala(frase: str, i: int, ja_passou_abertura: bool) -> list[str]:
    probs = []
    if e_metadado(frase):
        probs.append("metadado/rótulo cru (não pode ser lido em voz alta)")
    if ja_passou_abertura and not e_abertura(frase) and not e_conteudo(frase) and not e_gancho_curto(frase, i):
        if len((frase or "").split()) >= 2:
            probs.append("depois da abertura, a fala não é sobre o jogo nem sobre a teoria")
    return probs


def filtrar_falas(falas: list[str]) -> tuple[list[str], list[str]]:
    """Corta metadados/preenchimento. Mantém gancho + abertura, depois só jogo/teoria.

    Retorna (falas_limpas, motivos_de_corte).
    """
    out, cortes, passou = [], [], False
    for i, f in enumerate(falas):
        f = (f or "").strip()
        if not f:
            continue
        # o gancho (1ª fala curta) sempre passa, salvo se for metadado
        if e_metadado(f):
            cortes.append(f"corte metadado: {f[:120]}")
            if e_abertura(f):
                passou = True
            continue
        if e_abertura(f):
            out.append(f)
            passou = True
            continue
        if not passou and (e_gancho_curto(f, i) or i == 0):
            out.append(f)
            continue
        if passou and not e_conteudo(f):
            cortes.append(f"corte preenchimento: {f[:120]}")
            continue
        out.append(f)
    return out, cortes


def revisar(falas: list[str]) -> list[str]:
    """Revisão automática contra as regras do manual. Lista de problemas (vazia = ok)."""
    probs, passou, i_aberto = [], False, -1
    for i, f in enumerate(falas):
        if e_abertura(f):
            passou = True
            if i_aberto < 0:
                i_aberto = i
        for p in problemas_fala(f, i, passou and not e_abertura(f)):
            probs.append(f"[{i}] {p}: {f[:140]}")
    if not any(e_abertura(f) for f in falas):
        probs.append("sem abertura honesta (IA/bot) no começo")
    if not any(re.search(r"(?i)limite", f) for f in falas[:8]):
        probs.append("sem aviso de atraso pelo limite do bot no começo")
    # depois da abertura tem que haver conteúdo de jogo/teoria
    depois = [f for i, f in enumerate(falas) if i > (i_aberto if i_aberto >= 0 else 0) and not e_abertura(f)]
    if depois and not any(e_conteudo(f) for f in depois):
        probs.append("depois da abertura não há fala sobre o jogo ou a teoria")
    return probs


def headline(texto: str, tema: str = "", jogo: str = "") -> str:
    """2–4 palavras em CAPS para a tela, nunca metadado/abertura/preenchimento."""
    if RE_HEAD_PROIBIDO.search(texto or ""):
        texto = tema or jogo or ""
    pal = [re.sub(r"[^\wÀ-ÿ]", "", w) for w in (texto or "").split()]
    stop = HEAD_STOP | {"sou", "enquanto", "vitor", "trampa", "atrasou", "limite", "bora",
                        "cuidando", "canal", "pixel", "prosa"}
    fortes = [w for w in pal if len(w) > 3 and w.lower() not in stop]
    if not fortes:
        fortes = [w for w in re.findall(r"[A-Za-zÀ-ÿ0-9]{3,}", (jogo + " " + tema))][:3]
    head = " ".join(fortes[:3]).upper()[:28]
    if not head or RE_HEAD_PROIBIDO.search(head):
        head = (jogo or tema or "TEORIA").upper()[:28]
    return head or "TEORIA"


# --- idioma de títulos (não publicar título em PT no lugar de EN/ES) ---
_PT_MARCAS = re.compile(
    r"(?i)\b(os|as|dos|das|nos|nas|uma|pelo|pela|detalhes|escondidos|trailers? de|"
    r"teoria:|não|nao|você|voce|jogo|música|musica|também|tambem)\b"
)
_EN_MARCAS = re.compile(r"(?i)\b(the|and|of|for|with|this|that|hidden|details?|theory)\b")
_ES_MARCAS = re.compile(r"(?i)\b(los|las|del|una|teoría|teoria|detalles|escondidos|ocultos)\b")


def titulo_no_idioma(titulo: str, lang: str) -> bool:
    t = (titulo or "").strip()
    if not t:
        return False
    if lang in ("pt-BR", "pt-PT", "ptPT"):
        return True
    if lang == "en":
        if _PT_MARCAS.search(t) and not _EN_MARCAS.search(t):
            return False
        # título idêntico ao português, com "os/dos/de" típicos
        if re.search(r"(?i)\b(os|dos|das|nos|nas|escondidos|detalhes)\b", t):
            return False
        return True
    if lang == "es":
        if re.search(r"(?i)\b(os detalhes|nos trailers|escondidos nos)\b", t):
            return False
        if _PT_MARCAS.search(t) and not _ES_MARCAS.search(t):
            return False
        return True
    return True
