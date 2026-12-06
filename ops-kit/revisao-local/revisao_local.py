"""Ponte de triagem opcional. Não publica, executa comandos ou escreve na fila."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat


CANAIS = {"pixel_prosa", "vitor_games", "vitormax_tv"}
HASH = re.compile(r"[a-f0-9]{64}")
LIMITE = 64 * 1024
# O integrador publica apenas códigos conhecidos no terminal. Nunca ecoa
# texto do relatório, caminhos privados, referências de fontes ou nomes.
RETENCOES = {
    "CHECKPOINT_DESATUALIZADO", "FILA_NAO_CORRESPONDE_A_PREVIA",
    "FONTES_DO_KIT_DIVERGEM", "NENHUMA_MIDIA_ORIGINAL_CATALOGADA",
    "CAPTURA_DO_MOLDE_NAO_VINCULADA", "PAGINA_DO_MOLDE_NAO_VINCULADA",
    "MP4_MANGA_ABAIXO_DE_30_MIN", "VOZ_UNICA_NAO_COMPROVADA",
    "FALTA_PARECER_LOCAL_DA_VERSAO", "MIDIA_SEM_DIREITO_VINCULADO",
    "FONTE_SEM_REVISAO_VINCULADA", "FATO_SEM_REVISAO_DA_AFIRMACAO",
}


def resposta(estado, retencoes=()):
    return {"estado": estado, "retencoes": sorted(set(retencoes)),
            "privacidade": "private", "publicar_permitido": False,
            "alterar_fila_permitido": False}


def sem_duplicatas(pares):
    d = {}
    for k, v in pares:
        if k in d:
            raise ValueError("JSON ambíguo")
        d[k] = v
    return d


def ler(p):
    p = Path(p).absolute()
    if p.parent.resolve() != p.parent or p.parent.stat().st_uid != os.getuid() or p.parent.stat().st_mode & 0o077:
        raise ValueError("A pasta precisa ser privada, sem symlinks")
    fd = os.open(p, os.O_NOFOLLOW | os.O_RDONLY | os.O_NONBLOCK)
    try:
        s = os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid() or s.st_mode & 0o022:
            raise ValueError("Relatório não é arquivo regular protegido")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(LIMITE + 1)
        if not raw or len(raw) > LIMITE:
            raise ValueError("Tamanho do relatório inválido")
        return raw
    finally:
        os.close(fd)


def revisar(p, *, autorizado, canal, video_sha256, relatorio_sha256):
    if not autorizado:
        return resposta("NAO_ACIONADO")
    if canal not in CANAIS or not all(isinstance(h, str) and HASH.fullmatch(h)
                                     for h in (video_sha256, relatorio_sha256)):
        return resposta("RETER", ("PARAMETROS_INVALIDOS",))
    try:
        raw = ler(p)
        if hashlib.sha256(raw).hexdigest() != relatorio_sha256:
            return resposta("RETER", ("RELATORIO_DIVERGENTE",))
        r = json.loads(raw, object_pairs_hook=sem_duplicatas)
        if not isinstance(r, dict):
            raise ValueError("Relatório inválido")
        h = r.get("sha256_vinculo")
        if (r.get("canal") != canal or r.get("video_sha256") != video_sha256
                or r.get("privacidade") != "private" or r.get("publicar_permitido") is not False
                or r.get("alterar_fila_permitido") is not False
                or not isinstance(h, str) or not HASH.fullmatch(h)):
            return resposta("RETER", ("VINCULO_DIVERGENTE",))
        motivos = r.get("retencoes")
        if (not isinstance(motivos, list) or len(motivos) > 64
                or any(not isinstance(x, str) for x in motivos)):
            raise ValueError("Retenções inválidas")
        if motivos or r.get("estado") != "CONFERIDO_PARA_REVISAO_PRIVADA" or r.get("voz") != "pass":
            codigos = set(motivos) & RETENCOES
            if len(codigos) < len(set(motivos)) or not codigos:
                codigos.add("REVISAR_RELATORIO_PRIVADO")
            return resposta("RETER", codigos)
        return resposta("ENCAMINHAR_PARA_REVISAO_MANUAL")
    except (OSError, ValueError, RecursionError, TypeError):
        return resposta("RETER", ("RELATORIO_NAO_CONFERIDO",))


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--usar-revisao", action="store_true")
    a.add_argument("--relatorio")
    a.add_argument("--canal", choices=sorted(CANAIS))
    a.add_argument("--video-sha256")
    a.add_argument("--relatorio-sha256")
    p = a.parse_args()
    r = revisar(p.relatorio, autorizado=p.usar_revisao, canal=p.canal,
                video_sha256=p.video_sha256, relatorio_sha256=p.relatorio_sha256)
    print(json.dumps(r, ensure_ascii=False))
    return int(r["estado"] == "RETER")


if __name__ == "__main__":
    raise SystemExit(main())
