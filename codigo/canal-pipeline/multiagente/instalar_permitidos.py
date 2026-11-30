#!/usr/bin/env python3
"""Instalação específica e validada: só a lista fixa de pacotes oficiais.

Não afrouxa a trava genérica de 'install' do canal de comandos do ChatGPT.
Uso: box-instalar-permitidos apt|pip PACOTE [PACOTE...]
"""
from __future__ import annotations
import subprocess
import sys
from pathlib import Path

APT_PERMITIDOS = frozenset({
    "tesseract-ocr",
    "tesseract-ocr-por",
    "tesseract-ocr-eng",
})
PIP_PERMITIDOS = frozenset({
    "requests",
    "Pillow",
    "pytest",
})
# nomes simples, sem URL, flag, versão ou operador
PKG_OK = r"^[A-Za-z0-9][A-Za-z0-9._+-]*$"
VENV_PIP = Path("/opt/pixel-prosa-tools/venv/bin/pip")

def _pkg_ok(nome: str) -> bool:
    import re
    return bool(re.fullmatch(PKG_OK, nome))


def validar(gestor: str, pacotes: list[str]) -> str | None:
    """Retorna None se a operação é válida; senão o motivo da recusa."""
    if gestor not in ("apt", "pip"):
        return "gestor inválido (use apt ou pip)"
    if not pacotes:
        return "informe ao menos um pacote da lista permitida"
    allow = APT_PERMITIDOS if gestor == "apt" else PIP_PERMITIDOS
    vistos: set[str] = set()
    for p in pacotes:
        if not _pkg_ok(p):
            return f"nome de pacote inválido: {p!r}"
        if p not in allow:
            return f"pacote não está na lista permitida: {p}"
        if p in vistos:
            return f"pacote repetido: {p}"
        vistos.add(p)
    return None


def instalar(gestor: str, pacotes: list[str]) -> int:
    err = validar(gestor, pacotes)
    if err:
        print(err, file=sys.stderr)
        return 2
    if gestor == "apt":
        cmd = ["sudo", "-n", "apt-get", "install", "-y", "--no-install-recommends", "--", *pacotes]
    else:
        if not VENV_PIP.is_file():
            print("venv isolado ausente em /opt/pixel-prosa-tools/venv", file=sys.stderr)
            return 3
        cmd = [str(VENV_PIP), "install", "--no-cache-dir", "--", *pacotes]
    print("INSTALAR_PERMITIDOS", gestor, " ".join(pacotes), flush=True)
    return subprocess.run(cmd, check=False).returncode


def main(argv: list[str] | None = None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    if not a or a[0] in ("-h", "--help"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    return instalar(a[0], a[1:])


if __name__ == "__main__":
    raise SystemExit(main())
