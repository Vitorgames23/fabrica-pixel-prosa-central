"""Validação offline da V16 R9. Não publica, não treina nem altera produção.
Uso: python validar_r9.py CHECKPOINT.zip REGRAS.py RELATORIO.json
Os dois arquivos de entrada devem ser obtidos pelo proprietário por canal privado.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ZIP_SHA = "0e804ee93f9e7c3a30fdd27d59a03912846b7921d7fe9635b5ba2d0759a41b2c"
RULES_SHA = "b7b35741faae29ff7a1ec5049108b49c679f46f46b1ae90e9166faf1f2eeef6f"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    bundle, rules, output = [Path(x).resolve() for x in sys.argv[1:]]
    if output.exists():
        raise SystemExit("Saída já existe: escolha um novo caminho.")
    if digest(bundle) != ZIP_SHA or digest(rules) != RULES_SHA:
        raise SystemExit("Integridade inválida: execução bloqueada.")
    with tempfile.TemporaryDirectory(prefix="pixel-r9-") as directory:
        root = Path(directory)
        with zipfile.ZipFile(bundle) as z:
            for item in z.infolist():
                dest = (root / item.filename).resolve()
                if not dest.is_relative_to(root):
                    raise SystemExit("Caminho inseguro no ZIP.")
                if (item.external_attr >> 16) & 0o170000 == 0o120000:
                    raise SystemExit("Link simbólico não permitido.")
            z.extractall(root)
        lab = root / "pixel-prosa-laboratorio-v16"
        result = root / "relatorio-novo.json"
        env = dict(os.environ, PYTHONPATH=str(lab), PYTHONDONTWRITEBYTECODE="1")
        subprocess.run([sys.executable, str(rules), str(result)], cwd=lab,
                       env=env, check=True, timeout=120)
        report = json.loads(result.read_text())
        for key, n in (("regressao", 532), ("avaliacao_original", 24)):
            stats = report["resultados"][key]["candidato"]
            if stats["total"] != n or stats["acertos"] != n or stats["falsos_aceites"] or stats["bloqueios_indevidos"]:
                raise SystemExit("Gate diagnóstico reprovado.")
        if not report["originais_inalterados"] or report["testes_100_reexecutados"]:
            raise SystemExit("Integridade ou escopo de execução inválido.")
        with output.open("x", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    print("556/556 casos conhecidos. Não autoriza produção ou publicação.")

if __name__ == "__main__":
    main()
