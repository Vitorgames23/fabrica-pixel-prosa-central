#!/home/box/canalenv/bin/python3
"""Retomada robusta do canal-rodar (15/11/2026).

  retomada.py preparar DIR   # chamado pelo rodar.sh quando tem a trava exclusiva (ninguém mais no DIR)
  retomada.py marcar DIR     # depois de cada etapa ok: guarda o hash do roteiro (campos que mudam o vídeo)
  retomada.py estado DIR     # relatório: etapas ok/inválidas, tmp, órfãos, hash do roteiro

preparar:
  1) mata processos ÓRFÃOS de um run interrompido: comando da fábrica (ffmpeg, etapas, edge-tts, voz...)
     com cwd dentro do DIR, quando já temos a trava exclusiva (nenhum canal-rodar vivo ali);
  2) apaga restos incompletos: *.tmp.mp4/.mp3, *.fix.mp4, *.small.mp4, *2pass*, dub/**/*.tmp, *.part;
  3) confere cada .etapas/NOME.ok: se a saída daquela etapa sumiu ou está ilegível, apaga o .ok
     (a etapa e as seguintes que dependem dela refazem);
  4) se o roteiro.json mudou desde a última etapa ok (edição na mão / IA), apaga os .ok da voz em diante
     (voz e arte têm cache: só refazem o que mudou de verdade).
"""
from __future__ import annotations
import hashlib, json, os, signal, subprocess, sys, time
from pathlib import Path

FFPROBE = os.environ.get("FFPROBE", "/home/box/tools/bin/ffprobe")
ORDEM = ["pesquisar", "baixar", "cenas", "roteiro", "voz", "ajustar", "arte", "musica", "legendas",
         "montar", "dublar", "qa", "thumbnail", "agenda"]
DEPOIS_ROTEIRO = ORDEM[ORDEM.index("voz"):]
TMP_GLOBS = ["*.tmp.mp4", "*.tmp.mp3", "*.fix.mp4", "*.small.mp4", "*2pass*", "*.part", "dub/*.tmp",
             "dub/cache/*.tmp", "*.json.tmp"]


def valido(p: Path) -> bool:
    if not p.is_file() or p.stat().st_size < 1000:
        return False
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, timeout=30)
    try:
        return r.returncode == 0 and float(r.stdout.strip() or 0) > 0.5
    except ValueError:
        return False


def saidas_ok(d: Path, nome: str):
    """None = sem regra; True/False = saída presente e válida."""
    if nome == "baixar":
        return any(valido(p) for p in (d / "trailer").glob("*.mp4")) if (d / "trailer").is_dir() else False
    if nome == "cenas":
        return (d / "trailer/cenas.json").is_file()
    if nome == "roteiro":
        return (d / "roteiro.json").is_file()
    if nome == "voz":
        return valido(d / "voz.mp3")
    if nome == "musica":
        return (d / "musica.wav").is_file()
    if nome == "legendas":
        return (d / "caps").is_dir() and any((d / "caps").glob("*.png"))
    if nome == "montar":
        return valido(d / "short_pt-BR.mp4")
    if nome == "dublar":
        try:
            tr = json.loads((d / "roteiro.json").read_text(encoding="utf-8")).get("traducoes") or {}
        except Exception:
            tr = {}
        return all(valido(d / f"dub_{l}.m4a") for l in tr if tr.get(l))
    if nome == "qa":
        try:
            return bool(json.loads((d / "qa.json").read_text())["aprovado"])
        except Exception:
            return False
    return None


def sha_roteiro(d: Path):
    try:
        r = json.loads((d / "roteiro.json").read_text(encoding="utf-8"))
    except Exception:
        return None
    campos = {k: r.get(k) for k in ("texto_narracao", "cenas", "subs", "traducoes", "total_s", "honesta_ate")}
    return hashlib.sha1(json.dumps(campos, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


PADROES = ("ffmpeg", "ffprobe", "/canal-pipeline/", "edge_tts", "edge-tts", "palavras.py", "voz-natural",
           "openvoice", "gerar.sh", "scenedetect", "yt-dlp", "gerar-imagem", "qc-video")


def ancestrais():
    out, pid = set(), os.getpid()
    while pid > 1:
        out.add(pid)
        try:
            pid = int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[1])
        except Exception:
            break
    return out


def orfaos(d: Path):
    """processos da fábrica que ficaram rodando no DIR depois que o canal-rodar morreu.
    Só é chamado com a trava EXCLUSIVA (nenhum canal-rodar vivo neste DIR). Em vez de ppid==1 (aqui o
    pai adotivo é um subreaper, não o init), vale: cwd no DIR + comando da fábrica + não é ancestral nosso."""
    out = []
    anc = ancestrais()
    for pd in Path("/proc").glob("[0-9]*"):
        try:
            pid = int(pd.name)
            if pid in anc:
                continue
            cwd = os.readlink(pd / "cwd")
            if not (cwd == str(d) or cwd.startswith(str(d) + "/")):
                continue
            cmd = (pd / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
            if any(x in cmd for x in PADROES):
                out.append((pid, cmd[:120]))
        except Exception:
            continue
    return out


def preparar(d: Path):
    et = d / ".etapas"
    for pid, cmd in orfaos(d):
        print(f"retomada: matando órfão {pid}: {cmd}")
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    time.sleep(0.5)
    for pid, _ in orfaos(d):
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
    for g in TMP_GLOBS:
        for f in d.glob(g):
            if f.is_file():
                print(f"retomada: apagando resto incompleto {f.relative_to(d)}")
                f.unlink(missing_ok=True)
    primeira_invalida = None
    for nome in ORDEM:
        ok = et / f"{nome}.ok"
        if ok.is_file() and saidas_ok(d, nome) is False:
            print(f"retomada: {nome}.ok sem saída válida — vai refazer")
            ok.unlink()
            primeira_invalida = primeira_invalida or nome
    shaf = et / "roteiro.sha"
    atual = sha_roteiro(d)
    if atual and shaf.is_file() and shaf.read_text().strip() != atual:
        apagou = [n for n in DEPOIS_ROTEIRO if (et / f"{n}.ok").is_file()]
        for n in apagou:
            (et / f"{n}.ok").unlink()
        if apagou:
            print(f"retomada: roteiro.json mudou desde a última etapa — refazendo {', '.join(apagou)} (voz/arte com cache)")
    # .ok depois de uma etapa inválida também caem (dependem dela)
    if primeira_invalida:
        for n in ORDEM[ORDEM.index(primeira_invalida) + 1:]:
            if n in ("thumbnail", "agenda", "pesquisar"):
                continue
            if (et / f"{n}.ok").is_file() and n in DEPOIS_ROTEIRO and ORDEM.index(n) > ORDEM.index(primeira_invalida):
                (et / f"{n}.ok").unlink()
                print(f"retomada: {n} depende de {primeira_invalida} — vai refazer")


def marcar(d: Path):
    s = sha_roteiro(d)
    if s:
        (d / ".etapas/roteiro.sha").write_text(s)


def estado(d: Path):
    et = d / ".etapas"
    print(f"== estado de {d}")
    for nome in ORDEM:
        ok = (et / f"{nome}.ok").is_file()
        j = {}
        try:
            j = json.loads((et / f"{nome}.json").read_text())
        except Exception:
            pass
        v = saidas_ok(d, nome)
        print(f"  {nome:10} {'OK ' if ok else '-- '} saída={'?' if v is None else ('válida' if v else 'FALTA')}"
              f"{'  ' + str(j.get('duracao_s')) + 's' if j else ''}")
    tmps = [str(f.relative_to(d)) for g in TMP_GLOBS for f in d.glob(g)]
    print("  restos tmp:", tmps or "nenhum")
    print("  órfãos:", orfaos(d) or "nenhum")
    s, f = sha_roteiro(d), et / "roteiro.sha"
    print("  roteiro:", "sem roteiro.json" if not s else ("igual à última etapa" if f.is_file() and f.read_text().strip() == s else "MUDOU (ou nunca marcado)"))


if __name__ == "__main__":
    cmd, d = sys.argv[1], Path(sys.argv[2]).resolve()
    {"preparar": preparar, "marcar": marcar, "estado": estado}[cmd](d)
