"""Revisão conjunta com campos de evidência. Não aprova, publica ou edita mídia."""
import argparse
import json
import re
import sys
from parecer_duplo import dupla

CANAIS=("pixel","anime","manga")
CHECKS={"fonte":"fonte_factual","direitos":"licenca_midias",
        "audio":"audio_final","duplicado":"historico"}
ESTADOS=("confirmado","problema","pendente")
LIMITE=16384
SHA=re.compile(r"[a-f0-9]{64}")
ID=re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,95}")


def objeto(pares):
    d={}
    for k,v in pares:
        if k in d: raise ValueError("campo repetido")
        d[k]=v
    return d


def valida(f):
    if type(f) is not dict or set(f)!={"id","canal","sha256","trecho","evidencias"}:
        raise ValueError("ficha inválida")
    if (not isinstance(f["id"],str) or not ID.fullmatch(f["id"]) or f["canal"] not in CANAIS
        or not isinstance(f["sha256"],str) or not SHA.fullmatch(f["sha256"])
        or not isinstance(f["trecho"],str) or not 1<=len(f["trecho"].strip())<=2000):
        raise ValueError("metadados inválidos")
    e=f["evidencias"]
    if type(e) is not dict or not set(e)<=set(CHECKS.values()):
        raise ValueError("evidências inválidas")
    for v in e.values():
        if type(v) is not dict or set(v)!={"estado","sha256_relatorio","sha256_versao"} or v["estado"] not in ESTADOS:
            raise ValueError("evidência inválida")
        if v["sha256_versao"]!=f["sha256"]:
            raise ValueError("evidência de outra versão")
        h=v["sha256_relatorio"]
        if v["estado"]=="pendente":
            if h is not None: raise ValueError("pendência com relatório não verificado")
        elif not isinstance(h,str) or not SHA.fullmatch(h):
            raise ValueError("relatório sem referência")
    hashes=[v["sha256_relatorio"] for v in e.values() if v["sha256_relatorio"] is not None]
    if len(hashes)!=len(set(hashes)):
        raise ValueError("relatório repetido entre verificações independentes")


def revisar(f,porta=21434,consultar=dupla):
    valida(f)
    estados={k:f["evidencias"].get(v,{}).get("estado","pendente") for k,v in CHECKS.items()}
    problemas=[k for k,v in estados.items() if v=="problema"]
    pendencias=[k for k,v in estados.items() if v=="pendente"]
    a=consultar(f["trecho"],porta)
    sugestao=a.get("categoria_sugerida")
    if problemas:
        status="problema_registrado"
    elif pendencias:
        status="evidencias_pendentes"
    else:
        status="parecer_para_conferencia"
    return {"id":f["id"],"canal":f["canal"],"sha256":f["sha256"],"status":status,
            "problemas_registrados":problemas,"evidencias_pendentes":pendencias,
            "sugestao_ia":sugestao,"estado_ia":a.get("estado"),
            "sugestao_conflita":bool(problemas and sugestao is not None and sugestao not in problemas),
            "pareceres":a.get("pareceres",{}),"evidencias":"declaradas_nao_autenticadas",
            "revisao_humana":True,"autorizado_publicar":False}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--porta",type=int,default=21434)
    a=p.parse_args()
    try:
        b=sys.stdin.buffer.read(LIMITE+1)
        if len(b)>LIMITE: raise ValueError("entrada excede o limite")
        f=json.loads(b,object_pairs_hook=objeto)
        r=revisar(f,a.porta)
    except (TypeError,ValueError,RecursionError):
        print("Ficha de revisão inválida; encaminhe para revisão humana.",file=sys.stderr)
        return 2
    print(json.dumps(r,ensure_ascii=False))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
