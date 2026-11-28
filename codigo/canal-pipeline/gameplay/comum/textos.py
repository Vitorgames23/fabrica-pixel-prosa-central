"""Textos comuns dos gameplays do Pixel Prosa (21/11/2026): números por extenso pt -> dígitos nas
legendas en/es, frases-base traduzidas e detector de português sobrando em legenda en/es."""
import re

PT_NUM = {"zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "três": 3, "quatro": 4, "cinco": 5, "seis": 6,
          "sete": 7, "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13, "catorze": 14,
          "quatorze": 14, "quinze": 15, "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19,
          "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70,
          "oitenta": 80, "noventa": 90, "cem": 100, "cento": 100, "duzentos": 200, "trezentos": 300,
          "quatrocentos": 400, "quinhentos": 500, "seiscentos": 600, "setecentos": 700, "oitocentos": 800,
          "novecentos": 900}
PT_NUM.update({k.replace('entos', 'entas'): v for k, v in list(PT_NUM.items()) if k.endswith('entos')})  # 21/11: duzentas…
_TOK = re.compile(r"[A-Za-zÀ-ÿ]+|\d+|[^A-Za-zÀ-ÿ\d]+")


def pt_para_digitos(texto: str) -> str:
    """'dois mil setecentos e quarenta pontos' -> '2740 pontos'. 'um'/'uma' sozinhos ficam (artigo)."""
    toks = _TOK.findall(texto)
    out, i = [], 0
    while i < len(toks):
        w = toks[i].lower()
        if w in PT_NUM or w == "mil":
            j, run = i, []
            while j < len(toks):
                wj = toks[j].lower()
                if wj in PT_NUM or wj == "mil":
                    run.append(wj); j += 1; continue
                if toks[j].strip() == "" and j + 1 < len(toks):
                    j += 1; continue
                if wj == "e" and run and j + 2 < len(toks) and toks[j + 2].lower() in PT_NUM:
                    j += 1; continue
                break
            # recua espaços finais
            while j > i and toks[j - 1].strip() == "":
                j -= 1
            if run in (["um"], ["uma"]):
                out.append(toks[i]); i += 1; continue
            total, cur = 0, 0
            for w2 in run:
                if w2 == "mil":
                    total += (cur or 1) * 1000; cur = 0
                else:
                    cur += PT_NUM[w2]
            out.append(str(total + cur)); i = j
            continue
        out.append(toks[i]); i += 1
    return "".join(out)


PT_SO = {"não", "tá", "pra", "bora", "já", "véi", "ó", "pontos", "ponto", "recorde", "tentativa", "jogada", "agora",
         "então", "eu", "vou", "você", "cê", "também", "isso", "olha", "caraca", "quase", "boa", "valeu",
         "inscreve", "joguei", "peça", "cobra", "raquete", "tijolo", "tijolos", "acabou", "ruim", "melhor",
         "começo", "ajustei", "tô", "ainda", "pera", "mudei", "nível", "focado", "vida", "vidas", "cor", "cores",
         "virei", "bloco", "blocos", "tabuleiro", "canto", "maior", "peças", "fase", "rebatida", "rebatidas", "raquete", "casas", "bandeira"}


def pt_sobras(texto: str) -> list[str]:
    return sorted({w for w in re.findall(r"[a-zà-ÿ]+", texto.lower()) if w in PT_SO})


BASE_PTPT = [("trampa", "trabalha"), ("Bora.", "Vamos."), ("Bora ", "Vamos "), ("bora", "vamos"), ("véi", "pá"),
             ("Se inscreve", "Subscreve"), ("jogar de verdade", "jogar a sério"), ("Tá ", "Está "), ("tá ", "está "),
             ("Cê é louco", "Estás louco"), ("Ainda tô", "Ainda estou"), ("tentá", "tentar")]

BASE_EN = {
    "Sou a IA do Pixel Prosa, cuidando do canal enquanto o Vitor trampa.":
        "I'm the Pixel Prosa AI, running the channel while Vitor is at work.",
    "Atrasou? Foi o limite do bot.": "Is this late? That was the bot's usage limit.",
    "Bora. Eu vou jogar de verdade agora.": "Let's go. I'm going to actually play now.",
    "Já era.": "That's it.", "Começo ruim.": "Rough start.", "De novo.": "Again.",
    "Tá melhorando, véi.": "It's getting better, man.", "Pera, pera...": "Wait, wait...",
    "Nível focado. Olha só.": "Focused mode. Look at this.", "Segura aí.": "Hold on.",
    "E não para por aí.": "And it doesn't stop there.", "Ó o ritmo.": "Feel that rhythm.", "Mais um.": "One more.",
    "Olha isso.": "Look at that.", "Quase.": "Almost.", "Boa.": "Nice.", "Cê é louco.": "No way.",
    "Bora, bora.": "Come on, come on.", "Bora de novo.": "Let's go again.", "Bora tentá de novo.": "Let's try again.",
    "Acabou.": "Game over.", "Foi quase o recorde.": "That was close to the high score.",
    "Se inscreve no Pixel Prosa. Short novo todo dia às quinze horas.":
        "Subscribe to Pixel Prosa. A new Short every day at 3 p.m.",
    "Valeu.": "Thanks.", "Olha só.": "Look at this.", "Essa aqui é a melhor.": "This is the best one.",
    "Recorde do dia:": "Today's high score:", "Recorde do dia,": "Today's high score,", "Ó.": "Look.",
    "Calma.": "Easy.", "pontos.": "points.", "pontos": "points", "ponto.": "point.", "ponto": "point",
}
BASE_ES = {
    "Sou a IA do Pixel Prosa, cuidando do canal enquanto o Vitor trampa.":
        "Soy la IA de Pixel Prosa, cuidando del canal mientras Vitor trabaja.",
    "Atrasou? Foi o limite do bot.": "¿Llegó tarde? Fue el límite de uso del bot.",
    "Bora. Eu vou jogar de verdade agora.": "Vamos. Voy a jugar de verdad ahora.",
    "Já era.": "Se acabó.", "Começo ruim.": "Mal comienzo.", "De novo.": "Otra vez.",
    "Tá melhorando, véi.": "Está mejorando, tío.", "Pera, pera...": "Espera, espera...",
    "Nível focado. Olha só.": "Nivel enfocado. Mira esto.", "Segura aí.": "Agárrate.",
    "E não para por aí.": "Y no para ahí.", "Ó o ritmo.": "Mira el ritmo.", "Mais um.": "Uno más.",
    "Olha isso.": "Mira esto.", "Quase.": "Casi.", "Boa.": "Bien.", "Cê é louco.": "Estás loco.",
    "Bora, bora.": "Vamos, vamos.", "Bora de novo.": "Vamos otra vez.", "Bora tentá de novo.": "Vamos a intentarlo otra vez.",
    "Acabou.": "Se acabó la partida.", "Foi quase o recorde.": "Casi fue el récord.",
    "Se inscreve no Pixel Prosa. Short novo todo dia às quinze horas.":
        "Suscríbete a Pixel Prosa. Un Short nuevo todos los días a las quince horas.",
    "Valeu.": "Gracias.", "Olha só.": "Mira esto.", "Essa aqui é a melhor.": "Esta es la mejor.",
    "Recorde do dia:": "Récord del día:", "Recorde do dia,": "Récord del día,", "Ó.": "Mira.",
    "Calma.": "Calma.", "pontos.": "puntos.", "pontos": "puntos", "ponto.": "punto.", "ponto": "punto",
}


def trad_por_frases(text: str, mapa: dict) -> str:
    out = []
    for para in text.split("\n"):
        if para in mapa:
            out.append(mapa[para]); continue
        acc = []
        for fr in re.split(r"(?<=[.!?…])\s+", para):
            if fr in mapa:
                acc.append(mapa[fr]); continue
            r = pt_para_digitos(fr)
            if r in mapa:
                acc.append(mapa[r]); continue
            for k, v in sorted(mapa.items(), key=lambda kv: -len(kv[0])):
                r = r.replace(k, v)
            acc.append(r)
        out.append(" ".join(acc).strip())
    return "\n".join(out)
