"""Central de revisão editorial multiprovedor. Sem chamadas externas."""
import argparse
import hashlib
import json
import re
import shutil
import sqlite3
import sys

CANAIS = ("pixel", "anime", "manga")
PROVEDORES = {
    "chatgpt": ("pauta", "roteiro", "traducao", "thumbnail"),
    "grok": ("pauta", "fatos", "continuidade"),
    "ollama": ("roteiro", "narracao", "legendas", "continuidade"),
    "gemini": ("fatos", "traducao", "visual", "legendas"),
}
AREAS = frozenset().union(*map(set, PROVEDORES.values()))
BINARIOS = ("ffmpeg", "ffprobe", "git", "blender", "ollama", "espeak-ng")
ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,95}")
SHA = re.compile(r"[a-f0-9]{64}")
LIMITE = 256 * 1024


def relatorio():
    return {
        "modo": "observacao",
        "canais": list(CANAIS),
        "provedores": {p: {"papeis": list(areas), "conexao": "nao_verificada"}
                        for p, areas in PROVEDORES.items()},
        "ferramentas": {**{b: shutil.which(b) is not None for b in BINARIOS},
                        "sqlite": bool(sqlite3.sqlite_version)},
        "rede": False, "publicacao": False, "treino": False,
    }


def chaves(pares):
    d = {}
    for k, v in pares:
        if k in d:
            raise ValueError("chave JSON duplicada")
        d[k] = v
    return d


def sha(b):
    return hashlib.sha256(b).hexdigest()


def entrada(raw):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= LIMITE:
        raise ValueError("tamanho invalido")
    v = json.loads(raw.decode("utf-8"), object_pairs_hook=chaves)
    if type(v) is not dict:
        raise ValueError("objeto esperado")
    return v


def analisar(ficha, pareceres):
    if set(ficha) != {"id", "canal", "sha256", "areas"}:
        raise ValueError("ficha invalida")
    id_, canal, digest, areas = (ficha[k] for k in ("id", "canal", "sha256", "areas"))
    if (not isinstance(id_, str) or not ID.fullmatch(id_) or canal not in CANAIS
            or not isinstance(digest, str) or not SHA.fullmatch(digest)
            or type(areas) is not list or not 1 <= len(areas) <= len(AREAS)
            or any(not isinstance(a, str) or a not in AREAS for a in areas)
            or len(set(areas)) != len(areas)):
        raise ValueError("ficha invalida")
    if type(pareceres) is not list or len(pareceres) > 64:
        raise ValueError("pareceres invalidos")
    vistos = {}
    for p in pareceres:
        if type(p) is not dict or set(p) != {
                "id", "canal", "sha256", "area", "provedor", "resultado", "evidencia_sha256"}:
            raise ValueError("parecer invalido")
        prov, area, voto, evid = (p[k] for k in ("provedor", "area", "resultado", "evidencia_sha256"))
        if ((p["id"], p["canal"], p["sha256"]) != (id_, canal, digest)
                or not isinstance(prov, str) or prov not in PROVEDORES
                or not isinstance(area, str) or area not in areas or area not in PROVEDORES[prov]
                or voto not in ("ok", "corrigir", "sem_evidencia")
                or not isinstance(evid, str) or not SHA.fullmatch(evid)):
            raise ValueError("parecer fora do escopo")
        if (area, prov) in vistos:
            raise ValueError("parecer duplicado")
        vistos[area, prov] = (voto, evid)
    quadro = {}
    for area in areas:
        votos = [v for (a, _), v in vistos.items() if a == area]
        aptos = [p for p, papel in PROVEDORES.items() if area in papel]
        if any(v == "corrigir" for v, _ in votos):
            estado = "revisar_divergencia"
        elif len({h for v, h in votos if v == "ok"}) < 2:
            estado = "revisao_humana_necessaria"
        else:
            estado = "dupla_revisao_declarada"
        quadro[area] = {"estado": estado, "possiveis_provedores": aptos}
    return {"id": id_, "canal": canal, "sha256": digest, "areas": quadro,
            "autorizado_publicar": False, "evidencias": "declaradas_nao_autenticadas"}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("acao", choices=("diagnostico", "triagem"))
    args = p.parse_args(argv)
    try:
        if args.acao == "diagnostico":
            r = relatorio()
        else:
            v = entrada(sys.stdin.buffer.read(LIMITE + 1))
            if set(v) != {"ficha", "pareceres"} or type(v["ficha"]) is not dict:
                raise ValueError("entrada invalida")
            r = analisar(v["ficha"], v["pareceres"])
    except (ValueError, TypeError, RecursionError):
        print("Entrada de revisão inválida; nenhum dado foi gravado.", file=sys.stderr)
        return 2
    print(json.dumps(r, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
