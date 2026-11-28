#!/home/box/canalenv/bin/python3
"""Busca trailers no YouTube via yt-dlp (só metadados, sem baixar)."""
import json, os, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

WORKDIR = Path(os.environ.get("WORKDIR", "."))
QUERY = os.environ.get("CANAL_BUSCA", "minecraft trailer")
YTDLP = os.environ.get("YTDLP", "/home/box/tools/bin/yt-dlp")
N = int(os.environ.get("CANAL_BUSCA_N", "8"))

cmd = [
    YTDLP,
    f"ytsearch{N}:{QUERY}",
    "--dump-json", "--no-download", "--skip-download",
    "--no-warnings", "--flat-playlist",
]
print("busca:", QUERY, flush=True)
p = subprocess.run(cmd, capture_output=True, text=True, timeout=170)
if p.returncode != 0 and not p.stdout.strip():
    print(p.stderr[-2000:], file=sys.stderr)
    sys.exit(p.returncode or 1)

itens = []
for line in p.stdout.splitlines():
    line = line.strip()
    if not line: continue
    try:
        d = json.loads(line)
    except json.JSONDecodeError:
        continue
    vid = d.get("id") or d.get("url")
    itens.append({
        "id": vid,
        "titulo": d.get("title"),
        "url": d.get("url") or (f"https://www.youtube.com/watch?v={vid}" if vid else None),
        "canal": d.get("channel") or d.get("uploader"),
        "duracao_s": d.get("duration"),
        "views": d.get("view_count") or d.get("views"),
        "data": d.get("upload_date") or d.get("release_date"),
    })

out = {
    "query": QUERY,
    "quando": datetime.now().astimezone().isoformat(),
    "itens": itens,
}
(WORKDIR / "pesquisa.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
lines = [f"# Briefing de pesquisa", f"", f"Busca: **{QUERY}**", f"Itens: {len(itens)}", ""]
for i, it in enumerate(itens, 1):
    lines.append(f"{i}. [{it.get('titulo')}]({it.get('url')}) — {it.get('canal')} — {it.get('duracao_s')}s")
(WORKDIR / "briefing.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"ok {len(itens)} itens -> pesquisa.json")
if not itens:
    sys.exit(1)
