#!/home/box/canalenv/bin/python3
"""Preenche cenas kind=img com FRAMES OFICIAIS do trailer (ou prints em oficial/).
NÃO gera arte de IA. Sem fonte oficial, a etapa falha (o QA também reprova).
28/11/2026: com regras_imagem.mostrar_inteiro (anime/mangá), o frame é extraído INTEIRO,
sem recorte/zoom; a montagem enquadra em 9:16 por contain. Pixel segue com crop vertical.
"""
from __future__ import annotations
import json, os, subprocess, sys
from pathlib import Path

WORKDIR = Path(os.environ.get("WORKDIR", "."))
FFMPEG = os.environ.get("FFMPEG", "/home/box/tools/bin/ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "/home/box/tools/bin/ffprobe")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from perfil import carregar as _perfil  # noqa: E402


def dur(p: Path) -> float:
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip() or 0)
    except ValueError:
        return 0.0


def extrair(tr: Path, t: float, dest: Path, inteiro: bool = False) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if inteiro:
        # quadro oficial completo, sem recorte; a montagem faz o contain
        vf = "scale=1920:1920:force_original_aspect_ratio=decrease:flags=lanczos"
    else:
        # frame 1080x1920 (crop central vertical se o trailer for 16:9)
        vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,eq=saturation=1.08:contrast=1.04"
    r = subprocess.run(
        [FFMPEG, "-v", "error", "-y", "-ss", f"{max(0, t):.3f}", "-i", str(tr), "-frames:v", "1", "-vf", vf, str(dest)],
        timeout=60,
    )
    return r.returncode == 0 and dest.is_file() and dest.stat().st_size > 2000


def main():
    os.chdir(WORKDIR)
    perf = _perfil()
    regras = perf.get("regras_imagem") or {}
    inteiro = bool(regras.get("mostrar_inteiro") or regras.get("sem_recorte") or regras.get("sem_zoom"))
    roteiro = json.loads((WORKDIR / "roteiro.json").read_text(encoding="utf-8"))
    cenas = roteiro.get("cenas") or []
    trs = sorted((WORKDIR / "trailer").glob("*.mp4")) if (WORKDIR / "trailer").is_dir() else []
    tr = next((p for p in trs if p.name == "trailer.mp4"), trs[0] if trs else None)
    prontos = list((WORKDIR / "oficial").glob("*.png")) if (WORKDIR / "oficial").is_dir() else []
    if tr is None and not prontos:
        print("FALHA: sem trailer oficial nem prints em oficial/ — recuso gerar arte de IA", file=sys.stderr)
        sys.exit(2)
    tdur = dur(tr) if tr else 0.0
    usados = []
    n_img = 0
    for i, c in enumerate(cenas):
        if c.get("kind") not in (None, "img", "still"):
            continue
        if c.get("kind") == "tr":
            continue
        n_img += 1
        dest = Path(c.get("png") or f"oficial/f_{i:02d}.png")
        if not str(dest).startswith("oficial") and "ia/" in str(dest):
            dest = Path(f"oficial/f_{i:02d}.png")
            c["png"] = str(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and dest.stat().st_size > 2000 and not os.environ.get("REFAZER_ARTE"):
            print("já existe", dest)
            usados.append(str(dest))
            continue
        t = c.get("src_t") or c.get("src")
        if t is None and tdur:
            t = tdur * (0.12 + 0.7 * ((i * 5 + 3) % 10) / 10)
        t = float(t or 1.0)
        if tr is None or not extrair(tr, t, dest, inteiro=inteiro or (c.get("fit") == "contain")):
            # tenta um print oficial já existente
            if prontos:
                import shutil
                shutil.copy(prontos[i % len(prontos)], dest)
                print("print oficial", dest)
            else:
                print(f"FALHA: não extraí frame oficial em t={t} -> {dest}", file=sys.stderr)
                sys.exit(2)
        else:
            print("frame oficial", dest, f"t={t:.2f}")
        usados.append(str(dest))
        c["fonte"] = "oficial"
        c.pop("prompt", None)
    (WORKDIR / "roteiro.json").write_text(json.dumps(roteiro, ensure_ascii=False, indent=1), encoding="utf-8")
    info = {"fonte": "oficial", "proibido_ia": True, "trailer": str(tr) if tr else None, "arquivos": usados}
    (WORKDIR / "arte.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print("arte ok (somente oficial)", len(usados), "frames")


if __name__ == "__main__":
    main()
