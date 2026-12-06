"""Inventário offline e portão de atualização. Não instala nem executa IA externa."""
import argparse
import importlib.metadata
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

COMANDOS = {
    "python": ("python3", "--version"),
    "ffmpeg": ("ffmpeg", "-version"),
    "ffprobe": ("ffprobe", "-version"),
    "node": ("node", "--version"),
    "npm": ("npm", "--version"),
    "git": ("git", "--version"),
    "tesseract": ("tesseract", "--version"),
    "blender": ("blender", "--version"),
    "chromium": ("chromium", "--version"),
    "ollama": ("ollama", "--version"),
    "espeak-ng": ("espeak-ng", "--version"),
}
PACOTES = {"piper": "piper-tts", "pillow": "pillow"}
ESSENCIAIS = ("python", "ffmpeg", "ffprobe", "piper")
IAS = {
    "chatgpt": "servico_gerenciado",
    "gemini": "servico_gerenciado",
    "grok": "executor_original_nao_verificado",
    "ollama": "modelo_exige_validacao_separada",
}
VERSAO = re.compile(r"(?<![A-Za-z0-9])v?(\d+\.\d+(?:\.\d+)?(?:[-+~][\w.+~:-]+)?)")
def executar(args, timeout=12):
    # Nenhum argumento vem de manifesto remoto; não use shell.
    return subprocess.run(args, capture_output=True, check=True, text=True, timeout=timeout)

def cli(args):
    if not shutil.which(args[0]):
        return {"estado": "ausente"}
    try:
        r = executar(args)
        # Não devolva a saída crua; alguns programas exibem o nome de caminhos/servidores.
        first = (r.stdout or r.stderr).splitlines()[0]
        m = VERSAO.search(first)
        return {"estado": "ok", "versao": m[1]} if m else {"estado": "versao_indeterminada"}
    except (OSError, subprocess.SubprocessError, IndexError):
        return {"estado": "falha_na_sondagem"}

def pacote(nome):
    try:
        return {"estado": "ok", "versao": importlib.metadata.version(nome)}
    except importlib.metadata.PackageNotFoundError:
        return {"estado": "ausente"}

def smoke():
    """Codifica tom de teste e quadro; valida a leitura. Não renderiza vídeos reais."""
    try:
        with tempfile.TemporaryDirectory(prefix="pixel-smoke-") as t:
            p = str(Path(t) / "smoke.mp4")
            executar(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
                "-f", "lavfi", "-i", "color=c=black:s=128x72:r=24",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                "-t", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ac", "1", p], 25)
            r = executar(["ffprobe", "-v", "error", "-show_streams",
                          "-show_format", "-of", "json", p])
            payload = json.loads(r.stdout)
            streams = payload["streams"]
            if len(streams) != 2:
                return False
            v, a = streams
            if (v["codec_name"], v["width"], v["height"], v["pix_fmt"]) != ("h264", 128, 72, "yuv420p"):
                return False
            if (a["codec_name"], a["channels"]) != ("aac", 1):
                return False
            if not .95 <= float(payload["format"]["duration"]) <= 1.1:
                return False
            executar(["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-xerror", "-i", p,
                      "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"])
            return True
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return False

def inventario(com_smoke=False):
    tools = {k: cli(v) for k, v in COMANDOS.items()}
    tools.update({k: pacote(v) for k, v in PACOTES.items()})
    return {"schema": 1, "ferramentas": tools, "ias": IAS,
            "smoke_render": smoke() if com_smoke else None}

def comparar(base, candidata):
    if type(base.get("schema")) is not int or type(candidata.get("schema")) is not int or base["schema"] != 1 or candidata["schema"] != 1:
        raise ValueError("schema")
    antes, depois = base["ferramentas"], candidata["ferramentas"]
    if not isinstance(antes, dict) or not isinstance(depois, dict):
        raise ValueError("ferramentas")
    problemas, mudancas = [], []
    for nome in sorted(set(antes) | set(depois) | set(ESSENCIAIS)):
        a, b = antes.get(nome, {}), depois.get(nome, {})
        if not isinstance(a, dict) or not isinstance(b, dict):
            raise ValueError("registro inválido")
        boa = b.get("estado") == "ok" and isinstance(b.get("versao"), str) and bool(b["versao"])
        if (nome in ESSENCIAIS or a.get("estado") == "ok") and not boa:
            problemas.append(nome + ":indisponivel")
        if a != b:
            mudancas.append(nome)
    if candidata.get("smoke_render") is not True:
        problemas.append("smoke_render:nao_passou")
    return {"estado": "RETIDO" if problemas else "PRONTO_PARA_REGRESSAO",
            "problemas": problemas, "mudancas": mudancas, "autoriza_producao": False}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--comparar", nargs=2, type=Path, metavar=("BASE", "CANDIDATA"))
    a = p.parse_args()
    if a.comparar:
        try:
            result = comparar(*(json.loads(f.read_text(encoding="utf-8")) for f in a.comparar))
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            p.error("inventário inválido")
    else:
        result = inventario(a.smoke)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result.get("estado") == "RETIDO" else 0

if __name__ == "__main__":
    raise SystemExit(main())
