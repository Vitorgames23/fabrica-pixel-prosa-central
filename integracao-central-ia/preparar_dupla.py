"""Prepara Ollama e os dois modelos fixos para a revisão local, sem sudo."""
import concurrent.futures
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PKG=("6145ff43ff5238ad5ff4ddec271f45ab87e6f068dd6be8c288b95417e78c4bc2",1681162041)
REG="https://registry.ollama.ai/v2/library/"
MODELOS=(
 ("qwen3.5","4b","a9d0a3e1d8c91732a3812becd31f8d4a8ff57414903f226306069f0437e2ac50",3500000000),
 ("deepseek-r1","1.5b","aabd4debf0c8f08881923f2c25fc0fdeed24435271c2b3e92c4af36704040dbc",1200000000),
)
BASE=Path(sys.argv[1]).resolve()
BASE.mkdir(mode=0o700,parents=True,exist_ok=True)
for a in ("models/blobs","home","runtime"):
 (BASE/a).mkdir(mode=0o700,parents=True,exist_ok=True)


def digest(f):
 with f.open("rb") as stream:
  return hashlib.file_digest(stream,"sha256").hexdigest()


def get(url,path,sha,size):
 if path.is_file() and not path.is_symlink() and path.stat().st_size==size and digest(path)==sha: return
 fd,tmp=tempfile.mkstemp(dir=BASE)
 os.close(fd)
 try:
  subprocess.run(["curl","--proto","=https","--proto-redir","=https","-fsSL",
                  "--connect-timeout","20","--retry","1","--max-time","360",
                  "--max-filesize",str(size),url,"-o",tmp],check=True)
  f=Path(tmp)
  if f.stat().st_size!=size or digest(f)!=sha: raise ValueError("integridade inválida")
  f.replace(path)
 finally:
  Path(tmp).unlink(missing_ok=True)


def ollama():
 arc=BASE/"ollama-0.40.22.tar.zst"
 get("https://github.com/ollama/ollama/releases/download/v0.40.22/ollama-linux-amd64.tar.zst",arc,*PKG)
 subprocess.run(["tar","--zstd","--no-same-owner","--no-same-permissions","--wildcards",
                 "-xf",str(arc),"-C",str(BASE/"runtime"),"bin/ollama",
                 "lib/ollama/llama-server","lib/ollama/*.so*"],check=True)
 if not (BASE/"runtime/lib/ollama/llama-server").is_file(): raise ValueError("faltou runner local")
 print("Pacote Ollama 0.40.22 verificado",flush=True)


def modelo(row):
 model,tag,h0,cap=row
 url=REG+model
 raw=subprocess.check_output(["curl","-fsS","--max-time","30","--retry","1","--max-filesize",
                              "16384",url+"/manifests/"+tag])
 m=json.loads(raw)
 items=[m["config"],*m["layers"]]
 if sum(x["size"] for x in items)>cap: raise ValueError("modelo maior que o limite")
 if not any(x["mediaType"]=="application/vnd.ollama.image.model" and x["digest"]=="sha256:"+h0 for x in items):
  raise ValueError("versão inesperada")
 for x in items:
  h=x["digest"]; n=x["size"]
  if not re.fullmatch("sha256:[0-9a-f]{64}",h) or type(n) is not int or n<1: raise ValueError("camada inválida")
  get(url+"/blobs/"+h,BASE/"models/blobs"/h.replace(":","-"),h[7:],n)
 target=BASE/"models/manifests/registry.ollama.ai/library"/model/tag
 target.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(dir=target.parent)
 with os.fdopen(fd,"wb") as f: f.write(raw)
 Path(tmp).replace(target)
 print(f"{model}:{tag} verificado",flush=True)

with concurrent.futures.ThreadPoolExecutor(max_workers=3) as p:
 tasks=[p.submit(ollama),*(p.submit(modelo,row) for row in MODELOS)]
 for job in tasks: job.result()
