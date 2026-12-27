"""Regra compartilhada de revisão da Super Fábrica. Não produz nem publica."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import stat
import sys

CHANNELS = ('pixel', 'anime', 'manga')

FONTES = ("grok", "historico_privado", "youtube_tres_canais")
LIMITE = 16*1024*1024
HASH = re.compile(r"[0-9a-f]{64}")
SEGMENTO = re.compile(r"[a-z0-9][a-z0-9:.-]{2,159}")


def hash_ok(v):
    return isinstance(v,str) and HASH.fullmatch(v) and v != "0"*64


def objeto(p, sha=None):
    p = Path(p).absolute()
    if p.resolve() != p or not stat.S_ISREG(p.lstat().st_mode):
        raise ValueError("Arquivo ausente ou inválido")
    with p.open("rb") as f:
        b = f.read(LIMITE+1)
    if len(b)>LIMITE or (sha is not None and hashlib.sha256(b).hexdigest()!=sha):
        raise ValueError("Conteúdo excedeu limite ou divergiu do hash esperado")
    def pares(items):
        d={}
        for k,v in items:
            if k in d:
                raise ValueError("Chave duplicada")
            d[k]=v
        return d
    result=json.loads(b,object_pairs_hook=pares)
    if not isinstance(result,dict):
        raise ValueError("Esperado objeto JSON")
    return result


def item(d, pre_render=False):
    if not isinstance(d,dict) or d.get("canal") not in CHANNELS:
        raise ValueError("Canal inválido")
    if not isinstance(d.get("segmento_id"),str) or not SEGMENTO.fullmatch(d["segmento_id"]):
        raise ValueError("Identidade de obra/trecho ausente")
    for k in ("roteiro_sha","origem_sha","mp4_sha"):
        if k == "mp4_sha" and pre_render and k not in d:
            continue
        if not hash_ok(d.get(k)):
            raise ValueError("Hash ausente ou inválido")
    return d


def snapshot(p, sha, fonte, agora):
    if not hash_ok(sha):
        raise ValueError("Hash esperado inválido")
    d=objeto(p,sha)
    if d.get("schema")!=1 or d.get("fonte")!=fonte or d.get("completo") is not True:
        raise ValueError("Fonte incompleta ou trocada")
    if set(d.get("canais") or [])!=set(CHANNELS):
        raise ValueError("Cobertura dos três canais ausente")
    stamp=datetime.fromisoformat(d["gerado_em"])
    if stamp.tzinfo is None or not agora-timedelta(hours=24)<=stamp<=agora:
        raise ValueError("Histórico vencido ou futuro")
    rows=d.get("videos")
    if not isinstance(rows,list):
        raise ValueError("Lista de vídeos inválida")
    return [item(v) for v in rows]


def avaliar(candidato, fontes, agora=None, *, pre_render=False):
    agora=agora or datetime.now(timezone.utc)
    candidato=item(candidato, pre_render)
    reasons=[]
    missing=[]
    for nome in FONTES:
        try:
            p,sha=fontes[nome]
            rows=snapshot(p,sha,nome,agora)
        except (KeyError,ValueError,OSError,TypeError):
            missing.append(nome)
            continue
        for k in ("segmento_id","origem_sha","roteiro_sha","mp4_sha"):
            if k in candidato and any(r[k]==candidato[k] for r in rows):
                reasons.append({"fonte":nome,"coincidencia":k})
    return {"estado":"RETIDO_REPETIDO" if reasons else "RETIDO_HISTORICO_INSUFICIENTE" if missing
            else "SEM_REPETICAO_NOS_REGISTROS_CONFERIDOS",
            "fontes_pendentes":missing,"repeticoes":reasons,"libera_producao":False,
            "publicar_permitido":False}



def fontes_cli(args):
    fontes={f:(arq,sha) for f,arq,sha in args}
    if len(fontes)!=len(args) or set(fontes)-set(FONTES):
        raise ValueError("Origem duplicada ou desconhecida")
    return fontes


def conferir_roteiro(data, script, fontes, *, short=False):
    prefixo="short_" if short else ""
    candidato={"canal":"pixel","segmento_id":data.get(prefixo+"segmento_id"),
               "origem_sha":data.get(prefixo+"origem_sha"),
               "roteiro_sha":hashlib.sha256(script.encode("utf-8")).hexdigest()}
    r=avaliar(candidato,fontes_cli(fontes),pre_render=True)
    if r["estado"] != "SEM_REPETICAO_NOS_REGISTROS_CONFERIDOS":
        raise ValueError(r["estado"])
    return r


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--candidato",required=True)
    p.add_argument("--fonte",nargs=3,action="append",default=[],metavar=("ORIGEM","ARQUIVO","SHA256"))
    a=p.parse_args(argv)
    try:
        r=avaliar(objeto(a.candidato),fontes_cli(a.fonte))
        print(json.dumps(r,ensure_ascii=False))
        return 0 if r["estado"]=="SEM_REPETICAO_NOS_REGISTROS_CONFERIDOS" else 2
    except (ValueError,OSError,TypeError):
        print("RETIDO_CANDIDATO_OU_FONTES_INVALIDAS",file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
