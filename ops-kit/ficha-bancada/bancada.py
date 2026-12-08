"""Emite uma ficha de edição em texto, de um mapa JSON local."""
import argparse
import json
from pathlib import Path
import sys

CANAIS = {"pixel": "Pixel Prosa", "anime": "Vitor Games", "manga": "Vitormax TV"}
VISUAIS = {
    "gameplay_real": "Gameplay real",
    "captura_propria": "Captura própria",
    "grafico_proprio": "Gráfico próprio",
    "cartela_3d": "Cartela 3D",
    "material_licenciado": "Material de terceiro",
}
DIREITOS = ("proprio", "licenciado", "pendente")
MAX_JSON = 4_000_000


def tempo(ms):
    s, mil = divmod(ms, 1000)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h:02}:{m:02}:{s:02}.{mil:03}"


def texto(x, teto, vazio=False):
    if not isinstance(x, str) or len(x) > teto:
        return False
    return (vazio and x == "") or (bool(x.strip()) and x.isprintable())


def ficha(d):
    if not isinstance(d, dict) or type(d.get("versao")) is not int or d["versao"] != 1:
        raise ValueError("Esperado mapa de cenas na versão 1.")
    canal, total = d.get("canal"), d.get("duracao_ms")
    if not isinstance(canal, str) or canal not in CANAIS:
        raise ValueError("Canal desconhecido.")
    if type(total) is not int or not 1 <= total <= 43_200_000:
        raise ValueError("Duração inválida.")
    cenas = d.get("cenas")
    if not isinstance(cenas, list) or not 1 <= len(cenas) <= 1500:
        raise ValueError("Esperadas de 1 a 1500 cenas.")
    anterior, pendentes, blocos = 0, 0, []
    for i, cena in enumerate(cenas, 1):
        if not isinstance(cena, dict):
            raise ValueError(f"Cena {i}: estrutura inválida.")
        a, b = cena.get("inicio_ms"), cena.get("fim_ms")
        if type(a) is not int or type(b) is not int or a != anterior or not a < b <= total:
            raise ValueError(f"Cena {i}: duração inválida, lacuna ou sobreposição.")
        visual, direitos = cena.get("visual"), cena.get("direitos_declarados")
        if not isinstance(visual, str) or visual not in VISUAIS:
            raise ValueError(f"Cena {i}: visual desconhecido.")
        if visual == "gameplay_real" and canal != "pixel":
            raise ValueError(f"Cena {i}: gameplay fora do canal de jogos.")
        if direitos not in DIREITOS:
            raise ValueError(f"Cena {i}: declaração de direitos inválida.")
        descricao, voz = cena.get("descricao"), cena.get("narracao")
        if not texto(descricao, 500) or not texto(voz, 1400, vazio=True):
            raise ValueError(f"Cena {i}: descrição ou voz inválida.")
        ref = cena.get("referencia")
        # Nunca exibir nem seguir a referência; alguém confere a prova no estúdio privado.
        incompat = visual == "material_licenciado" and direitos != "licenciado"
        pendente = direitos == "pendente" or incompat or not texto(ref, 240)
        pendentes += pendente
        blocos.append("\n".join([
            f"{i:02} | {tempo(a)} → {tempo(b)} | {VISUAIS[visual]}",
            f"    Imagem: {descricao}",
            f"    Voz: {voz or '(sem fala prevista)'}",
            "    Material: RETER para conferência" if pendente
            else "    Material: declaração informada; prova não verificada",
        ]))
        anterior = b
    if anterior != total:
        raise ValueError("O fim da última cena não coincide com o total.")
    estado = f"RETER {pendentes} cena(s)" if pendentes else "Pronto para planejar a edição"
    topo = (f"Ficha de edição | {CANAIS[canal]} | {tempo(total)}\n"
            f"{len(cenas)} cena(s) · {estado}\n"
            "Não é renderização, aprovação nem permissão de publicação.")
    return topo + "\n\n" + "\n\n".join(blocos), pendentes


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mapa", type=Path)
    args = p.parse_args()
    try:
        with args.mapa.open("rb") as f:
            dados = f.read(MAX_JSON + 1)
        if len(dados) > MAX_JSON:
            raise ValueError("O arquivo excede 4 MB.")
        out, pendentes = ficha(json.loads(dados))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Mapa inválido: {exc}", file=sys.stderr)
        return 2
    print(out)
    return 1 if pendentes else 0


if __name__ == "__main__":
    sys.exit(main())
