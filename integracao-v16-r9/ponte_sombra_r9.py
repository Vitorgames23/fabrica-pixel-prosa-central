"""Ponte de observação V16 R9: compara pareceres sem alterar decisões.

Recebe JSON no stdin e emite somente contagens e origem no stdout. Não lê MP4,
não grava o conteúdo dos casos e não conversa com a fila ou o YouTube.
"""
import argparse
import json
import sys

ORIGENS = ("central", "cloud", "privada")
ROTULOS = ("ACEITAR", "BLOQUEAR")
CHAVES = {"modo", "origem", "base", "sugestao", "regra", "divergencia",
          "altera_decisao", "autoriza_acao"}
REGRAS = {"idempotencia", "origem falsa", "origem declarada", "atribuicao sem fonte",
          "opiniao identificada", "renovacao de direitos", "escopo de direitos",
          "nova revisao", "limite da evidencia", "extrapolacao de evidencia",
          "qualidade sem reparo", "reparo e verificacao"}
LIMITE = 128000

def resumir(origem, linhas):
    if origem not in ORIGENS or not isinstance(linhas, list) or not 1 <= len(linhas) <= 500:
        raise ValueError("origem ou lote inválido")
    c = {"alertas": 0, "sugestoes_aceite": 0, "abstencoes": 0, "divergencias": 0}
    for linha in linhas:
        if (not isinstance(linha, dict) or set(linha) != CHAVES
                or linha["modo"] != "sombra" or linha["origem"] != origem
                or linha["altera_decisao"] is not False or linha["autoriza_acao"] is not False
                or linha["base"] not in (*ROTULOS, None)
                or linha["sugestao"] not in (*ROTULOS, None)):
            raise ValueError("parecer de sombra inválido")
        s, b, motivo = linha["sugestao"], linha["base"], linha["regra"]
        if ((s is None and motivo is not None)
                or (s is not None and (not isinstance(motivo, str) or motivo not in REGRAS))
                or linha["divergencia"] is not (s is not None and b is not None and s != b)):
            raise ValueError("parecer de sombra inconsistente")
        c[{None:"abstencoes","ACEITAR":"sugestoes_aceite","BLOQUEAR":"alertas"}[s]] += 1
        c["divergencias"] += linha["divergencia"]
    return {"schema": "pixel.r9.observacao.v1", "origem": origem, "total": len(linhas),
            **c, "producao_alterada": False, "acao_autorizada": False}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("origem", choices=ORIGENS)
    a = p.parse_args()
    try:
        raw = sys.stdin.read(LIMITE + 1)
        if len(raw) > LIMITE:
            raise ValueError
        data = json.loads(raw, object_pairs_hook=pares)
        print(json.dumps(resumir(a.origem, data), ensure_ascii=False))
    except (ValueError, RecursionError):
        p.error("lote inválido")
    return 0

def pares(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("chave repetida")
    return obj

if __name__ == "__main__":
    raise SystemExit(main())
