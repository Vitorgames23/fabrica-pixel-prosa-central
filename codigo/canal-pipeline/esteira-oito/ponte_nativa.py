"""Lê saídas nativas em modo sombra. Não chama produtores nem altera arquivos."""
import argparse
import json
from math import isfinite
from pathlib import Path

from derivados import mo
from esteira import HEX, checked_path, digest, inspect, load_json, require

SOURCES = {
    "central": ("short_pt-br.mp4", "qa.json"),
    "cloud": ("preview.mp4", "report.json"),
    "privada": ("preview.mp4", "report.json"),
}

def paths(root, origin):
    require(origin in SOURCES, "origem desconhecida")
    if origin == "central":
        # Compatibilidade explícita: o nome do original contém PT-BR maiúsculo.
        root = Path(root).absolute()
        require(root.is_dir() and not any(p.is_symlink() for p in (root, *root.parents)), "pasta nativa inválida")
        candidate = root / "short_pt-BR.mp4"
        require(not candidate.is_symlink() and candidate.is_file(), "short original ausente")
        return candidate, checked_path(root, "qa.json")
    root = Path(root).absolute()
    require(root.is_dir() and not any(p.is_symlink() for p in (root, *root.parents)), "pasta nativa inválida")
    return tuple(checked_path(root, filename) for filename in SOURCES[origin])

def finite_positive(x):
    require(type(x) in (int, float) and isfinite(x) and x > 0, "duração inválida no laudo")
    return x

def observe(root, origin):
    media, report_file = paths(root, origin)
    report = load_json(report_file)
    require(isinstance(report, dict), "laudo inválido")
    sha = digest(media)
    if origin == "central":
        require(report.get("arquivo") == "short_pt-BR.mp4", "QA de outro arquivo")
        require(type(report.get("bytes")) is int and report["bytes"] == media.stat().st_size, "tamanho divergente do QA")
        seconds = finite_positive(report.get("duracao_s"))
        checks = report.get("checks")
        require(isinstance(checks, list) and checks and all(isinstance(c, dict) for c in checks), "QA sem checagens")
        names = {c.get("item"): c for c in checks if isinstance(c.get("item"), str)}
        visual = names.get("qc_visual", {})
        reason = str(visual.get("detalhe", "")).lower()
        require(report.get("aprovado") is True and all(c.get("ok") is True for c in checks)
                and visual.get("ok") is True and bool(reason)
                and not any(x in reason for x in ("estourou", "timeout", "não encontrado")), "QA visual ausente, incompleto ou reprovado")
        eligible = True
        state = "qa_nativo_reportado"
    else:
        require(report.get("decode") == "passed", "sem evidência nativa de decodificação")
        seconds = finite_positive(report.get("duration"))
        if origin == "cloud":
            require(report.get("upload_allowed") is False and report.get("publication") == "not_attempted",
                    "relatório do Cloud não é de revisão")
            declared = report.get("sha256")
            require(isinstance(declared, str) and HEX.fullmatch(declared) and declared == sha, "MP4 do Cloud diverge do laudo")
            require(report.get("status") in ("TECHNICAL_TEST_PASSED", "REVIEW_REQUIRED"), "prévia técnica reprovada")
            state = "previa_tecnica_cloud"
        else:
            require(report.get("publish_allowed") is False and report.get("status") == "REVIEW_REQUIRED"
                    and report.get("channel") in ("pixel", "anime", "manga")
                    and type(report.get("synthetic")) is bool, "relatório privado inválido")
            state = "previa_privada_sintetica" if report["synthetic"] else "previa_privada_nao_selada"
        # Esses produtores só preparam prévias; não declaram o ativo final aprovado.
        eligible = False
    info = mo(media)
    actual = float(info["format"]["duration"])
    require(isfinite(actual) and abs(actual-seconds) <= .30, "duração diverge do laudo")
    kinds = [s.get("codec_type") for s in info["streams"]]
    require(kinds.count("video") == 1 and kinds.count("audio") == 1, "vídeo precisa de uma imagem e uma trilha")
    return {"origin": origin, "state": state, "video_sha256": sha, "report_sha256": digest(report_file),
            "duration_seconds": actual, "native_candidate_only": eligible, "upload_performed": False}

def assess(native, package=None, history=None):
    out = {"native": native, "ready_for_private_review": False, "upload_performed": False}
    if package is None or history is None:
        out["reason"] = "pacote selado e histórico original são obrigatórios"
        return out
    require(native["native_candidate_only"], "prévia técnica não pode entrar na agenda")
    package = Path(package)
    job = load_json(checked_path(package, "job.json"))
    result = inspect(package, job, history)
    meta = job.get("stages", {}).get("montagem", {})
    require(meta.get("sha256") == native["video_sha256"] and isinstance(meta.get("meta"), dict)
            and meta["meta"].get("native_report_sha256") == native["report_sha256"],
            "selo de montagem não vincula o MP4 e o laudo nativo atuais")
    out["review"] = result
    out["ready_for_private_review"] = result["ready_for_private_review"]
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("origin",choices=tuple(SOURCES));p.add_argument("output",type=Path)
    p.add_argument("--package",type=Path);p.add_argument("--history",type=Path)
    a=p.parse_args()
    try:
        require(bool(a.package)==bool(a.history), "passe pacote e histórico juntos")
        r=assess(observe(a.output,a.origin),a.package,load_json(a.history) if a.history else None)
    except (ValueError,OSError,KeyError,TypeError) as e:
        print(json.dumps({"error":str(e),"ready_for_private_review":False,"upload_performed":False},ensure_ascii=False))
        return 2
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return 0 if r["ready_for_private_review"] else 2

if __name__=="__main__": raise SystemExit(main())
