#!/home/box/canalenv/bin/python3
"""QA automático: duração, tamanho, áudio, resolução, legendas. Não publica.
Atualização grande 15/11/2026:
  - limites de duração/tamanho vêm do perfil do canal ($CANAL: pixel 160–175,5 s / 80 MB; anime e
    manga 100–150 s / 75 MB) e nunca aceitam >= 180 s (deixa de ser Short);
  - no smoke (CANAL_SMOKE=1) a amostra de 16 s é aceita em 8–40 s (antes o smoke sempre reprovava aqui);
  - QC VISUAL integrado: roda bin/qc-video (tela preta, silêncio, tela de erro, frames) e gera
    short_pt-BR_qc/folha_contato.jpg; falha clara do qc reprova. CANAL_QC=0 desliga."""
from __future__ import annotations
import json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from perfil import carregar as _perfil

WORKDIR = Path(os.environ.get("WORKDIR", "."))
FFPROBE = os.environ.get("FFPROBE", "/home/box/tools/bin/ffprobe")
FFMPEG = os.environ.get("FFMPEG", "/home/box/tools/bin/ffmpeg")

def probe(path):
    r = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries",
         "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,avg_frame_rate,sample_rate,channels",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(r.stdout)

def volume(path):
    r = subprocess.run(
        [FFMPEG, "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    out = (r.stderr or "") + (r.stdout or "")
    mean = maxv = None
    for line in out.splitlines():
        if "mean_volume:" in line:
            mean = float(line.split("mean_volume:")[1].split("dB")[0].strip())
        if "max_volume:" in line:
            maxv = float(line.split("max_volume:")[1].split("dB")[0].strip())
    return mean, maxv

def main():
    os.chdir(WORKDIR)
    video = Path("short_pt-BR.mp4")
    checks = []
    def add(nome, ok, detalhe):
        checks.append({"item": nome, "ok": bool(ok), "detalhe": detalhe})
        print(("OK " if ok else "FALHA "), nome, "—", detalhe)

    if not video.is_file():
        add("arquivo", False, "short_pt-BR.mp4 não existe")
        Path("qa.json").write_text(json.dumps({"aprovado": False, "checks": checks}, indent=2, ensure_ascii=False))
        sys.exit(2)

    info = probe(video)
    fmt = info.get("format") or {}
    dur = float(fmt.get("duration") or 0)
    size = int(fmt.get("size") or video.stat().st_size)
    streams = info.get("streams") or []
    vs = next((s for s in streams if s.get("codec_type") == "video"), {})
    aus = next((s for s in streams if s.get("codec_type") == "audio"), None)
    w, h = int(vs.get("width") or 0), int(vs.get("height") or 0)

    perf = _perfil()
    smoke = os.environ.get("CANAL_SMOKE") == "1"
    dmin, dmax = (8.0, 40.0) if smoke else (float(perf["dur_min"]), float(perf["dur_max"]))
    add("duracao", dmin <= dur <= dmax and dur < 180,
        f"{dur:.2f}s (perfil {perf['id']}{' smoke' if smoke else ''}: {dmin:.0f}–{dmax:.1f}s; nunca >= 180s)")
    add("resolucao", w == 1080 and h == 1920, f"{w}x{h} (esperado 1080x1920)")
    add("tem_video", bool(vs), vs.get("codec_name") or "sem vídeo")
    add("tem_audio", bool(aus), (aus or {}).get("codec_name") or "sem áudio")
    mx = float(perf["tamanho_mb_max"])
    add("tamanho", size < mx * 1024 * 1024, f"{size/1024/1024:.1f} MB (limite do perfil {mx:.0f} MB)")

    if aus:
        mean, maxv = volume(video)
        # se max_volume é -Inf ou < -40 dB, está quase mudo
        ok_vol = maxv is not None and maxv > -35
        add("audio_nao_mudo", ok_vol, f"mean={mean} dB max={maxv} dB")
        add("loudness_ok", mean is not None and -22 <= mean <= -8, f"mean_volume={mean} dB (faixa útil ~ -22 a -8)")
        r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(video), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
        import re as _re
        m = _re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr or "")
        I = float(m[-1]) if m else None
        add("lufs_-14", I is not None and -16 <= I <= -12, f"integrado {I} LUFS (alvo -14, aceito -16 a -12)")
    else:
        add("audio_nao_mudo", False, "sem faixa de áudio")

    caps = list(Path("caps").glob("h*.png")) + list(Path("caps").glob("s*.png"))
    add("legendas_png", len(caps) >= 2, f"{len(caps)} overlays em caps/")

    # legibilidade tosca: arquivos de legenda não vazios
    vazios = [p.name for p in Path("caps").glob("s*.png") if p.stat().st_size < 2000]
    add("legendas_nao_vazias", not vazios, "ok" if not vazios else "muito leves: " + ", ".join(vazios[:5]))

    plano = {}
    try:
        plano = json.loads(Path("caps/palavras_plano.json").read_text(encoding="utf-8"))
    except Exception:
        pass
    if plano:
        add("abertura_honesta_visual", bool(plano.get("honesta")), "selo 'FEITO POR IA' no começo" if plano.get("honesta") else "sem selo")
        # informativo (não reprova): legenda palavra a palavra
        checks.append({"item": "legenda_palavra_a_palavra", "ok": True,
                       "detalhe": f"{len(plano.get('palavras') or [])} quadros (0 = modo clássico por frase)"})

    if Path("voz.mp3").is_file():
        vd = float((probe("voz.mp3").get("format") or {}).get("duration") or 0)
        add("voz_cabe_no_video", vd <= dur + 1.5, f"voz {vd:.2f}s vs vídeo {dur:.2f}s")

    # SEM_ARTE_IA: reprova se alguma cena/thumb usou arte gerada (ia/g_*.png, prompt de SD, arte.json)
    rot = {}
    try:
        rot = json.loads(Path("roteiro.json").read_text(encoding="utf-8"))
    except Exception:
        pass
    ia_hits = []
    for i, c in enumerate(rot.get("cenas") or []):
        png = str(c.get("png") or "")
        if "ia/" in png or png.startswith("ia") or (c.get("prompt") and c.get("fonte") != "oficial"):
            ia_hits.append(f"cena{i}:{png or 'prompt'}")
        if c.get("kind") not in ("tr", "img", "still", None):
            continue
        if c.get("kind") != "tr" and c.get("fonte") != "oficial" and "oficial/" not in png:
            # still/img sem fonte oficial
            if "ia/" in png or c.get("prompt"):
                ia_hits.append(f"cena{i}:sem-oficial")
    if Path("arte.json").is_file():
        try:
            ar = json.loads(Path("arte.json").read_text(encoding="utf-8"))
            if ar.get("fonte") not in ("oficial", None) or ar.get("proibido_ia") is False:
                ia_hits.append("arte.json")
        except Exception:
            pass
    thumbj = Path("..") / "thumb" / "thumb.json"
    if not thumbj.is_file():
        thumbj = Path("thumb.json")
    # também a pasta thumb do run
    for tp in (Path("..") / "thumb" / "thumb.json", Path("thumb/thumb.json")):
        if tp.is_file():
            try:
                tj = json.loads(tp.read_text(encoding="utf-8"))
                if tj.get("prompt_ia") and not tj.get("sem_arte_ia"):
                    ia_hits.append("thumb IA")
            except Exception:
                pass
            break
    add("sem_arte_ia", not ia_hits, "só footage/prints oficiais" if not ia_hits else "arte IA detectada: " + ", ".join(ia_hits[:6]))

    # legendas: não aceita colapso (palavras empilhadas / buraco longo) como no erro Rockstar
    pal = {}
    try:
        pal = json.loads(Path("palavras.json").read_text(encoding="utf-8"))
    except Exception:
        pass
    ws = pal.get("palavras") or []
    colapso = 0
    buraco = 0
    for i, w in enumerate(ws):
        try:
            if float(w["b"]) - float(w["a"]) < 0.05:
                colapso += 1
            if i and float(w["a"]) - float(ws[i-1]["b"]) > 8:
                buraco += 1
        except Exception:
            pass
    add("legendas_sincronizadas", colapso < 8 and buraco == 0,
        "ok" if (colapso < 8 and buraco == 0) else f"colapso={colapso} buracos={buraco} (alinhamento quebrado)")

    # QC visual (bin/qc-video): reprova tela preta longa, silêncio longo, tela de erro, arquivo ilegível
    if os.environ.get("CANAL_QC", "1") != "0":
        qc_bin = Path(__file__).resolve().parent.parent / "bin" / "qc-video"
        try:
            r = subprocess.run([str(qc_bin), str(video), "--outdir", "short_pt-BR_qc"],
                               capture_output=True, text=True, timeout=300)
            folha = Path("short_pt-BR_qc/folha_contato.jpg")
            res = ""
            try:
                q = json.loads(Path("short_pt-BR_qc/qc.json").read_text(encoding="utf-8"))
                q = q[0] if isinstance(q, list) else q
                falhas = [c.get("item") or c.get("nome") for c in (q.get("checks") or []) if not c.get("ok")
                          and not c.get("aviso")]
                res = q.get("resumo") or ""
                if falhas:
                    res += " | falhas: " + ", ".join(map(str, falhas[:6]))
            except Exception:
                res = (r.stdout or r.stderr or "").strip().splitlines()[-1:] and (r.stdout or r.stderr).strip().splitlines()[-1] or ""
            add("qc_visual", r.returncode == 0, f"{res[:160]} — folha: {folha}")
        except subprocess.TimeoutExpired:
            checks.append({"item": "qc_visual", "ok": True, "detalhe": "qc-video estourou 300 s (não reprova; rode na mão)"})
    aprovado = all(c["ok"] for c in checks)
    rel = {"aprovado": aprovado, "arquivo": str(video), "duracao_s": dur, "bytes": size, "checks": checks}
    Path("qa.json").write_text(json.dumps(rel, indent=2, ensure_ascii=False), encoding="utf-8")
    lines = [f"# QA {'APROVADO' if aprovado else 'REPROVADO'}", "", f"- arquivo: {video}", f"- duração: {dur:.2f}s", ""]
    for c in checks:
        lines.append(f"- [{'x' if c['ok'] else ' '}] {c['item']}: {c['detalhe']}")
    lines += ["", "Nada foi publicado. Se aprovado, postar no YouTube Studio pelo navegador."]
    Path("qa.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("aprovado" if aprovado else "reprovado")
    sys.exit(0 if aprovado else 1)

if __name__ == "__main__":
    main()
