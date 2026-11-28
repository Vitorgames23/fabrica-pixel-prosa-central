#!/usr/bin/env bash
set -euo pipefail
source /home/box/tools/canal-pipeline/lib.sh
cd "$WORKDIR"
TR=trailer/trailer.mp4
[[ -f "$TR" ]] || { err "falta $TR"; exit 2; }
mkdir -p trailer/cenas
scenedetect -i "$TR" detect-adaptive list-scenes --output trailer --filename cenas.csv \
  save-images --output trailer/cenas --num-images 1
"$PYTHON" - << 'PY'
import csv, json
from pathlib import Path
rows=[]
p=Path("trailer/cenas.csv")
# o csv do scenedetect tem 2 cabeçalhos; pega o que começa com Scene Number
text=p.read_text(encoding="utf-8", errors="replace").splitlines()
start=0
for i,l in enumerate(text):
    if l.startswith("Scene Number"):
        start=i; break
import io
r=csv.DictReader(text[start:])
for row in r:
    try:
        rows.append({
            "n": int(row["Scene Number"]),
            "start": float(row["Start Time (seconds)"]),
            "end": float(row["End Time (seconds)"]),
            "dur": float(row["Length (seconds)"]),
        })
    except Exception:
        continue
Path("trailer/cenas.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
print(f"ok {len(rows)} cenas")
PY
ok "cenas detectadas"
