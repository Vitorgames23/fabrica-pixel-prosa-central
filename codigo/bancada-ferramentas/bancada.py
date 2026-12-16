"""Entrada opt-in para a bancada Python da Fábrica. Nenhum comando da produção."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import venv

BASE = Path(__file__).resolve().parent
PERFIS = {"principal":"principal.txt", "licencas-pesado":"licencas-pesado.txt"}
PIN = re.compile(r"([A-Za-z0-9_.-]+)==([0-9][A-Za-z0-9_.+!-]*)")
NORM = lambda x: re.sub(r"[-_.]+","-",x).lower()


def ler(perfil):
    rows = (BASE/PERFIS[perfil]).read_text().splitlines()
    pins = {}
    for row in rows:
        if not row.strip() or row.lstrip().startswith("#"):
            continue
        m = PIN.fullmatch(row)
        if not m or NORM(m[1]) in pins:
            raise ValueError("Pino inválido ou duplicado")
        pins[NORM(m[1])] = m[2]
    if not pins:
        raise ValueError("Perfil vazio")
    return pins


def verificar(pins):
    result = {}
    for name, required in pins.items():
        try:
            current = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            current = None
        result[name] = {"esperado":required,"instalado":current,"ok":current==required}
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("acao", choices=("plano","verificar","preparar"), nargs="?", default="plano")
    p.add_argument("--perfil", choices=list(PERFIS), default="principal")
    p.add_argument("--destino",type=Path)
    p.add_argument("--wheelhouse",type=Path)
    args = p.parse_args(argv)
    pins = ler(args.perfil)
    if args.acao == "plano":
        print(json.dumps({"perfil":args.perfil,"pacotes":pins,"instala":False}))
        return 0
    if args.acao == "verificar":
        result = verificar(pins)
        print(json.dumps({"perfil":args.perfil,"pacotes":result}))
        return 0 if all(r["ok"] for r in result.values()) else 2
    if args.destino is None or args.wheelhouse is None:
        p.error("preparar exige --destino NOVO e --wheelhouse com wheels locais")
    wheels = args.wheelhouse.resolve()
    dest = args.destino.absolute()
    if not wheels.is_dir() or not any(wheels.glob("*.whl")):
        p.error("wheelhouse local sem wheels")
    if dest.exists() or dest.is_symlink() or dest.parent.resolve() != dest.parent:
        p.error("destino precisa ser novo, sem symlink, em pasta já existente")
    if Path(tempfile.gettempdir()).resolve() not in dest.parents:
        p.error("destino deve ficar na pasta temporária; não usar pastas de produção")
    dest.mkdir(mode=0o700, exist_ok=False)
    venv.EnvBuilder(with_pip=True).create(dest)
    py = dest/("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    # Pip isolado, sem configuração do usuário, sem índices nem builds de código.
    cmd = [str(py),"-m","pip","--isolated","--disable-pip-version-check","install",
           "--no-index","--only-binary",":all:","--find-links",str(wheels),
           "-r",str(BASE/PERFIS[args.perfil])]
    env = {k:v for k,v in os.environ.items() if not k.startswith("PIP_")}
    env["PIP_CONFIG_FILE"] = os.devnull
    if subprocess.run(cmd,check=False,env=env).returncode:
        print("Instalação incompleta na pasta de bancada nova, não ativada.",file=sys.stderr)
        return 2
    if subprocess.run([str(py),"-m","pip","--isolated","--disable-pip-version-check","check"],check=False,env=env).returncode:
        return 2
    return subprocess.run([str(py),str(Path(__file__).resolve()),"verificar","--perfil",args.perfil],check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
