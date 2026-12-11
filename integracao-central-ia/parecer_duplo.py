"""Uma revisão conjunta local, com dois pareceres independentes."""
import argparse
import http.client
import json
import sys
from comparar_modelos import MODELOS, CODIGOS, rodar

DUPLA = MODELOS[1:]


def consolidar(pareceres):
    q,d = (pareceres.get(m) for m in DUPLA)
    validos = all(type(v) is dict and v.get("modelo")==m and v.get("categoria") in CODIGOS
                 and isinstance(v.get("achado"),str) and 16<=len(v["achado"].strip())<=300
                 and v.get("autorizado_publicar") is False for m,v in zip(DUPLA,(q,d)))
    if not validos:
        estado, categoria = "parecer_incompleto", None
    elif q["categoria"] != d["categoria"]:
        estado, categoria = "parecer_divergente", None
    else:
        estado, categoria = "categoria_em_comum", q["categoria"]
    return {"estado":estado,"categoria_sugerida":categoria,
            "pareceres":pareceres,"revisao_humana":True,"autorizado_publicar":False}


def dupla(texto, porta=21434):
    if not isinstance(texto,str) or not 1<=len(texto.strip())<=2000:
        raise ValueError("texto inválido")
    respostas={}
    for m in DUPLA:
        try:
            respostas[m]=rodar(m,texto,porta)
        except (OSError,ValueError,TypeError,KeyError,http.client.HTTPException,RecursionError):
            respostas[m]=None
    return consolidar(respostas)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--porta",type=int,default=21434)
    args=p.parse_args()
    try:
        b=sys.stdin.buffer.read(8193)
        if len(b)>8192: raise ValueError("entrada acima do limite")
        r=dupla(b.decode("utf-8"),args.porta)
    except (ValueError,TypeError):
        print("Entrada inválida; nenhuma ação executada.",file=sys.stderr)
        return 2
    print(json.dumps(r,ensure_ascii=False))
    return 0 if r["estado"]=="categoria_em_comum" else 2

if __name__=="__main__":
    raise SystemExit(main())
