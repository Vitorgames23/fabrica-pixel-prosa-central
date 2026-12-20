"""Derivados de um MP4 local: Short vertical e miniatura, sem serviço externo."""
import argparse
import json
import os
from decimal import Decimal, InvalidOperation
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from esteira import require

def run(argv):
    env = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL") if k in os.environ}
    result = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=180, env=env)
    if result.returncode:
        raise ValueError("mídia não processada; confira o MP4 ou o intervalo")
    return result.stdout

def mo(path):
    return json.loads(run(["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
                           "-show_entries", "stream=codec_type,width,height:format=duration",
                           "-of", "json", str(path)]))

def numero(value):
    n = Decimal(str(value))
    require(n.is_finite() and n >= 0, "tempo inválido")
    return n

def render(source, dest, start, duration, thumbnail):
    source, dest = Path(source).absolute(), Path(dest).absolute()
    require(source.is_file() and not any(p.is_symlink() for p in (source, *source.parents))
            and source.suffix.lower() == ".mp4", "use um MP4 local regular")
    require(dest.is_dir() and not any(p.is_symlink() for p in (dest, *dest.parents)), "pasta inválida")
    start, duration, thumbnail = [numero(x) for x in (start, duration, thumbnail)]
    info = mo(source)
    require([s["codec_type"] for s in info["streams"]].count("audio") == 1, "precisa de um áudio já revisado")
    total = numero(info["format"]["duration"])
    require(0 < duration <= 180 and start + duration <= total and thumbnail < total, "intervalo fora do MP4")
    final = [dest / "short.mp4", dest / "miniatura.jpg"]
    require(not any(os.path.lexists(p) for p in final), "não substitui saídas")
    with TemporaryDirectory(dir=dest) as folder:
        temp = [Path(folder) / p.name for p in final]
        ff = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-protocol_whitelist", "file,pipe"]
        run(ff + ["-ss", str(start), "-i", str(source), "-t", str(duration), "-map", "0:v:0", "-map", "0:a:0",
                  "-map_metadata", "-1", "-map_chapters", "-1", "-vf",
                  "scale=720:1280:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=720:1280:(ow-iw)/2:(oh-ih)/2",
                  "-r", "25", "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "21",
                  "-c:a", "aac", "-b:a", "112k", "-movflags", "+faststart", str(temp[0])])
        run(ff + ["-ss", str(thumbnail), "-i", str(source), "-map", "0:v:0", "-frames:v", "1", "-update", "1",
                  "-map_metadata", "-1", "-vf",
                  "scale=1280:720:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1280:720:(ow-iw)/2:(oh-ih)/2",
                  "-q:v", "3", str(temp[1])])
        streams = mo(temp[0])["streams"]
        require(any(s.get("width")==720 and s.get("height")==1280 for s in streams)
                and [s["codec_type"] for s in streams].count("audio")==1 and temp[1].stat().st_size>0,
                "saídas incompletas")
        for a, b in zip(temp, final):
            with a.open("rb") as src, b.open("xb") as dst:
                shutil.copyfileobj(src,dst)
    return {"short": final[0].name, "thumbnail": final[1].name, "review_required": True, "upload_performed": False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mp4");p.add_argument("pasta")
    p.add_argument("--inicio",required=True);p.add_argument("--duracao",required=True);p.add_argument("--quadro",required=True)
    a=p.parse_args()
    try:
        print(json.dumps(render(a.mp4,a.pasta,a.inicio,a.duracao,a.quadro)))
        return 0
    except (ValueError,OSError,InvalidOperation,subprocess.TimeoutExpired,KeyError) as e:
        print(json.dumps({"error":str(e),"upload_performed":False},ensure_ascii=False))
        return 2

if __name__=="__main__": raise SystemExit(main())
