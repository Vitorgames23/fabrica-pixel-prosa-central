"""Fila local de oito etapas. Nunca publica ou inicia serviços externos."""
import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

ROLES = ("pauta", "roteiro", "narracao", "cenas", "montagem", "shorts", "thumbnail", "agenda")
DEP = {"pauta": (), "roteiro": ("pauta",), "narracao": ("roteiro",),
       "cenas": ("roteiro",), "montagem": ("narracao", "cenas"),
       "shorts": ("montagem",), "thumbnail": ("montagem",),
       "agenda": ("montagem", "shorts", "thumbnail")}
CHANNELS = {"pixel": {"jogo"}, "anime": {"anime"}, "manga": {"manga", "manhua", "manhwa"}}
HEX = re.compile(r"[0-9a-f]{64}", re.ASCII)
MAX_JSON = 256 * 1024

def require(predicate, reason):
    if not predicate:
        raise ValueError(reason)

def ident(v):
    return isinstance(v, str) and re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,79}", v, re.ASCII)

def checked_path(root, name):
    require(isinstance(name, str) and name and '\\' not in name, "caminho inválido")
    parts = name.split("/")
    require(all(ident(part) for part in parts), "caminho fora do pacote")
    p = root
    for part in parts:
        p /= part
        require(not p.is_symlink(), "link simbólico não permitido")
    require(p.is_file(), "artefato ausente")
    return p

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def distinct_strings(value):
    return isinstance(value, list) and value and all(isinstance(x, str) and x.strip() for x in value) and len(set(value)) == len(value)

def field_ok(role, m, job):
    if role == "pauta":
        require(m.get("topic_id") == job["topic_id"] and distinct_strings(m.get("sources")), "pauta sem fontes ou tema divergente")
    elif role == "roteiro":
        require(m.get("language") == "pt-BR" and m.get("type") in ("recap", "analise", "gameplay", "leitura"), "roteiro sem formato ou idioma")
    elif role == "narracao":
        require(m.get("voice_tracks") == 1 and type(m["voice_tracks"]) is int and m.get("overlaps") is False, "narração sobreposta ou sem laudo")
    elif role == "cenas":
        require(m.get("rights_checked") is True and distinct_strings(m.get("asset_ids")), "direitos ou inventário não confirmados")
        if job["kind"] == "jogo":
            require(ident(m.get("gameplay_id")), "gravação de origem não identificada")
    elif role == "montagem":
        require(m.get("quality_passed") is True, "montagem sem laudo aprovado")
    elif role == "shorts":
        require(m.get("vertical") is True and type(m.get("duration_ms")) is int and 0 < m["duration_ms"] <= 180000, "Short vertical sem duração válida")
    elif role == "thumbnail":
        require(m.get("rights_checked") is True and m.get("reviewed") is True, "miniatura sem revisão")
    elif role == "agenda":
        require(m.get("visibility") == "private" and m.get("job_id") == job["job_id"], "pedido fora da fila privada")
        at = m.get("scheduled_for")
        try:
            stamp = datetime.fromisoformat(at)
            require(stamp.utcoffset() is not None, "fuso horário ausente")
        except (TypeError, ValueError) as exc:
            raise ValueError("horário inválido ou sem fuso") from exc

def inspect(root, job, history):
    require(isinstance(job, dict) and isinstance(history, dict), "dados inválidos")
    require(all(ident(job.get(k)) for k in ("job_id", "topic_id", "channel", "kind")), "identificação inválida")
    require(job["kind"] in CHANNELS.get(job["channel"], ()), "tipo incompatível com canal")
    require(job.get("visibility") == "private", "só revisão privada")
    require(history.get("available") is True, "histórico indisponível; nada avança")
    for k in ("job_ids", "topic_keys", "gameplay_ids", "video_hashes"):
        require(type(history.get(k)) is list and all(isinstance(x, str) for x in history[k]), "histórico incompleto")
    require(job["job_id"] not in history["job_ids"], "execução repetida")
    require(f'{job["channel"]}:{job["topic_id"]}' not in history["topic_keys"], "tema repetido no canal")
    certs = job.get("stages")
    require(isinstance(certs, dict) and set(certs) <= set(ROLES), "etapa desconhecida")
    root = Path(root).absolute()
    require(root.is_dir() and not any(p.is_symlink() for p in (root, *root.parents)), "pasta do pacote inválida")
    results = {}
    keys = {}
    for s in ROLES:
        blocked = [d for d in DEP[s] if d not in keys]
        if blocked:
            results[s] = {"state": "bloqueada", "reason": "aguarda " + ", ".join(blocked)}
            continue
        if s not in certs:
            results[s] = {"state": "pendente"}
            continue
        try:
            c = certs[s]
            require(isinstance(c, dict) and c.get("job_id") == job["job_id"], "evidência de outra execução")
            require(c.get("inputs") == {d: keys[d] for d in DEP[s]}, "evidência obsoleta")
            declared = c.get("sha256")
            require(isinstance(declared, str) and HEX.fullmatch(declared), "SHA-256 inválido")
            require(digest(checked_path(root, c.get("file"))) == declared, "hash do arquivo divergente")
            meta = c.get("meta")
            require(isinstance(meta, dict), "laudo ausente")
            field_ok(s, meta, job)
            if s == "cenas":
                require(meta.get("gameplay_id") not in history["gameplay_ids"], "gameplay já usado")
            if s == "montagem":
                require(declared not in history["video_hashes"], "MP4 já registrado")
            payload = {"stage": s, "job": job["job_id"], "hash": declared, "meta": meta, "inputs": c["inputs"]}
            keys[s] = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=True, allow_nan=False).encode()).hexdigest()
            results[s] = {"state": "evidencia_verificada", "receipt": keys[s]}
        except (ValueError, OSError) as exc:
            results[s] = {"state": "bloqueada", "reason": str(exc)}
    return {"job_id": job["job_id"], "channel": job["channel"], "stages": results,
            "next": [s for s in ROLES if results[s]["state"] == "pendente"],
            "ready_for_private_review": len(keys) == len(ROLES), "upload_performed": False}

def load_json(p):
    with Path(p).open("rb") as f:
        data = f.read(MAX_JSON + 1)
    require(len(data) <= MAX_JSON, "JSON excede limite")
    return json.loads(data)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("history", type=Path)
    args = parser.parse_args()
    try:
        result = inspect(args.package, load_json(checked_path(args.package, "job.json")), load_json(args.history))
    except (ValueError, OSError) as exc:
        print(json.dumps({"ready_for_private_review": False, "upload_performed": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["ready_for_private_review"]:
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
