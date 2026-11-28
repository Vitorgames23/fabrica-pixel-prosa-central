#!/home/box/canalenv/bin/python3
"""IA LOCAL no pipeline (IA=local canal-rodar). Farelo/Tinta sem o Grok Bot, com o Ollama da máquina.

  04b_ia_local.py roteiro   # antes da voz: escreve roteiro.json (texto falado + crédito + cena provisória)
  04b_ia_local.py ajustar   # depois da voz: tempos por palavra (faster-whisper), subs, cenas (trailer ≤ limite
                            # do perfil + artes IA), legendas de cena, traduções pt-PT/en/es, títulos/descrições.
Entradas que o orquestrador PODE dar (opcionais): escolha.json (tema/url/canal/titulo_trailer), fatos.txt,
$CANAL_TEMA. Sem elas usa a agenda do dia e a descrição do trailer oficial baixado.
Nada é publicado. O Selo (QA + canal-pacote validar) continua decidindo.
"""
from __future__ import annotations
import json, os, re, subprocess, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ia-local"))
sys.path.insert(0, str(ROOT / "etapas"))
import ialocal as ia  # noqa: E402
from perfil import carregar  # noqa: E402
from roteiro_regras import filtrar_falas, revisar, headline, titulo_no_idioma  # noqa: E402

W = Path(os.environ.get("WORKDIR", "."))
FFPROBE = os.environ.get("FFPROBE", "/home/box/tools/bin/ffprobe")
DUB_PY = os.environ.get("DUBENV_PY", "/home/box/dubenv/bin/python")
CORES = [["#FFFFFF", "#FFD23F"], ["#9FE8FF", "#FFFFFF"], ["#FFD23F", "#FFFFFF"], ["#FFFFFF", "#7CFF8A"]]


def jl(p, d=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return d


def info_trailer():
    for f in sorted((W / "trailer").glob("*.info.json")) if (W / "trailer").is_dir() else []:
        d = jl(f, {})
        if d:
            return d
    return {}


def tema_e_fatos(perf):
    esc = jl(W / "escolha.json", {}) or {}
    tema = os.environ.get("CANAL_TEMA") or esc.get("tema")
    if not tema:
        ag = jl(perf["agenda"], {}) or {}
        hoje = date.today().isoformat()
        tema = next((d.get("tema") for d in ag.get("dias", []) if d.get("data") == hoje), None)
    tema = tema or os.environ.get("CANAL_BUSCA", "novidades do jogo")
    fatos = (W / "fatos.txt").read_text(encoding="utf-8") if (W / "fatos.txt").is_file() else ""
    it = info_trailer()
    if not fatos and it.get("description"):
        desc = re.sub(r"https?://\S+", "", it["description"])
        desc = "\n".join(l for l in desc.splitlines() if l.strip() and not l.strip().startswith("#"))[:1400]
        fatos = f"Do vídeo oficial \"{it.get('title', '')}\" ({it.get('channel') or it.get('uploader', '')}):\n{desc}"
    cred = {"titulo": esc.get("titulo_trailer") or it.get("title") or "",
            "url": esc.get("url") or it.get("webpage_url") or "",
            "canal": esc.get("canal") or it.get("channel") or it.get("uploader") or ""}
    return tema, fatos, cred


def fase_roteiro():
    perf = carregar()
    tema, fatos, cred = tema_e_fatos(perf)
    print(f"IA local ({ia.MODELO}) — canal {perf['id']} — tema: {tema}", flush=True)
    texto, info = ia.roteiro(perf["id"], tema, fatos)
    falas = [l.strip() for l in texto.splitlines() if l.strip()]
    falas, cortes = filtrar_falas(falas)
    if cortes:
        print("filtro roteiro cortou", len(cortes), "fala(s) de metadado/preenchimento", flush=True)
        texto = "\n".join(falas)
        info = dict(info)
        info["cortes_filtro"] = cortes[:20]
        info["problemas"] = list(info.get("problemas") or []) + revisar(falas)
    print(f"roteiro: {len(texto.split())} palavras, {info['segundos_total']}s; problemas: {info['problemas'] or 'nenhum'}", flush=True)
    if info.get("blocos_corrompidos") or ia.corrupcao_roteiro(texto, fatos):
        import time
        diagnostico = W / f"roteiro-reprovado-{time.time_ns()}.json"
        diagnostico.write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
        print("Roteiro corrompido: bloqueado antes da voz; diagnóstico:", diagnostico, flush=True)
        sys.exit(2)
    (W / "roteiro_ia.txt").write_text(texto + "\n", encoding="utf-8")
    total = float(perf["dur_alvo"])
    rot = {
        "titulo": tema[:90], "tema": tema, "idioma": "pt-BR", "total_s": total,
        "texto_narracao": " ".join(falas), "falas": falas,
        "abertura_honesta": ia.FIXOS.get(perf["id"], ia.FIXOS["pixel"])["abertura"].replace("\n", " "),
        "cenas": [{"a": 0.0, "b": total, "kind": "img", "png": "oficial/f_00.png", "fonte": "oficial", "z": "in", "head": ["..."]}],
        "subs": [], "traducoes": {}, "credito_trailer": cred,
        "ia_local": {"modelo": ia.MODELO, "fase": "roteiro", **info},
    }
    (W / "roteiro.json").write_text(json.dumps(rot, ensure_ascii=False, indent=1), encoding="utf-8")
    if len(texto.split()) < 20:
        sys.exit(2)


def dur(p):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def tempos_palavras(texto):
    pj = W / "palavras.json"
    (W / "palavras_texto.txt").write_text(texto, encoding="utf-8")
    if not (pj.is_file() and pj.stat().st_mtime >= (W / "voz.mp3").stat().st_mtime):
        subprocess.run([DUB_PY, str(ROOT / "etapas/palavras.py"), str(W / "voz.mp3"), str(pj), str(W / "palavras_texto.txt")],
                       check=True, timeout=900)
    return jl(pj, {})["palavras"]


def fase_ajustar():
    perf = carregar()
    rot = jl(W / "roteiro.json")
    falas = rot.get("falas") or [x for x in re.split(r"(?<=[.!?…])\s+", rot["texto_narracao"]) if x.strip()]
    dv = dur(W / "voz.mp3")
    total = round(max(dv + 1.2, min(float(perf["dur_min"]) + 0.5, 175.0)), 2)  # 21/11: nunca abaixo do mínimo do perfil (trailer oficial completa o fim)
    if total > perf["dur_max"]:
        print(f"AVISO: voz {dv:.1f}s deixa o vídeo com {total:.1f}s (máx {perf['dur_max']}). Encurte o roteiro.", flush=True)
    ws = tempos_palavras(" ".join(falas))
    # subs: cada fala recebe o tempo da 1ª palavra até a 1ª palavra da próxima
    subs, k = [], 0
    for i, f in enumerate(falas):
        n = len(f.split())
        a = ws[min(k, len(ws) - 1)]["a"] if ws else i * dv / len(falas)
        k += n
        subs.append([round(a, 2), None, f])
    for i in range(len(subs)):
        subs[i][1] = round(subs[i + 1][0] if i + 1 < len(subs) else min(total, dv + 0.3), 2)
    subs[0][0] = 0.0
    ab_n = len(rot.get("abertura_honesta", "").split())
    honesta = None
    acc = 0
    for s in subs:
        acc += len(s[2].split())
        if acc >= ab_n + len(falas[0].split()) and ab_n:
            honesta = s[1]
            break
    # cenas: SOMENTE footage/frames oficiais (SEM_ARTE_IA). Clipe curto ou still do trailer.
    regras = perf.get("regras_imagem", {})
    clip_max = float(regras.get("clipe_max_s", 4))
    pct = float(regras.get("oficial_max_pct", 40)) / 100  # teto só dos CLIPES em movimento
    tr_ok = any((W / "trailer").glob("*.mp4")) if (W / "trailer").is_dir() else False
    if not tr_ok and not list((W / "oficial").glob("*.png")) if (W / "oficial").is_dir() else True:
        # sem fonte oficial não inventamos arte IA — a etapa arte / o QA reprovam
        print("AVISO: sem trailer oficial; cenas ainda serão marcadas como oficial (arte deve falhar se não houver frame)", flush=True)
    tcenas = jl(W / "trailer/cenas.json", []) or []
    tdur = max([c.get("end", 0) for c in tcenas] + [0])
    grupos, cur = [], []
    for s in subs:
        cur.append(s)
        if cur[-1][1] - cur[0][0] >= 4.0:
            grupos.append(cur); cur = []
    if cur:
        if grupos and cur[-1][1] - cur[0][0] < 2.5:
            grupos[-1] += cur
        else:
            grupos.append(cur)
    cenas, tr_tempo, ntr = [], 0.0, 0
    srcs = [c["start"] + 0.2 for c in tcenas if tdur and 0.06 * tdur < c["start"] < 0.92 * tdur and c.get("dur", 0) > 1.0]
    if not srcs and tdur:
        srcs = [max(0.5, tdur * x) for x in (0.12, 0.28, 0.45, 0.62, 0.78)]
    for gi, g in enumerate(grupos):
        a, b = g[0][0], g[-1][1]
        if gi == len(grupos) - 1:
            b = total
        d = b - a
        # abertura (gi==0) e blocos ímpares: clipe oficial se couber no teto de clipes
        querer_tr = tr_ok and srcs and (gi == 0 or gi % 2 == 1)
        usar_tr = querer_tr and tr_tempo + min(d, clip_max) <= max(pct, 0.55) * total
        if usar_tr:
            src = srcs[(ntr * 7) % len(srcs)]
            play = round(min(d, clip_max), 2)
            cenas.append({"a": round(a, 2), "b": round(b, 2), "kind": "tr", "src": round(src, 2),
                          "play": play, "cx": 0.5, "fonte": "oficial"})
            tr_tempo += play; ntr += 1
        else:
            src_t = srcs[gi % len(srcs)] if srcs else 1.0
            cenas.append({"a": round(a, 2), "b": round(b, 2), "kind": "img",
                          "png": f"oficial/f_{gi:02d}.png", "fonte": "oficial", "src_t": round(src_t, 2),
                          "z": "in" if gi % 2 == 0 else "out"})
    if len(cenas) == len(subs) and len(cenas) > 1:
        c = cenas.pop(); cenas[-1]["b"] = c["b"]
    pedidos = [" ".join(s[2] for s in g) for g in grupos][:len(cenas)]
    jogo = rot.get("jogo") or ""
    tema = rot.get("tema") or ""
    for i, c in enumerate(cenas):
        c["head"] = [headline(pedidos[i] if i < len(pedidos) else tema, tema, jogo)]
        c["hc"] = CORES[i % len(CORES)]
        c.pop("prompt", None)
    # traduções (a dublagem ancora nas falas)
    trad = {}
    for lang in ("pt-PT", "en", "es"):
        try:
            trad[lang] = ia.traduzir([s[2] for s in subs], lang)
            print(f"tradução {lang} ok ({len(trad[lang])} falas)", flush=True)
        except SystemExit as e:
            print(f"AVISO tradução {lang} falhou: {e}", flush=True)
    # títulos/descrições 4 línguas
    tit = {}
    try:
        txt, _m = ia.chat("Roteiro do vídeo:\n" + "\n".join(falas), "titulo", perf["id"], json_mode=True, temperatura=0.5)
        tit = ia.json_de(txt) or {}
    except Exception as e:
        print("AVISO títulos pela IA falharam:", e)
    cred = rot.get("credito_trailer") or {}
    fonte = ""
    if cred.get("url"):
        fonte = (f"Trailer: {cred.get('titulo', '')} — {cred.get('canal', '')}\n{cred['url']}\n"
                 "Clipes curtos do vídeo oficial usados para comentário e análise, sem o áudio original.")
    hashtags = tit.get("hashtags") or "#shorts"
    titulos_ok = {}
    for lang, val in (tit.get("titulos") or {}).items():
        if titulo_no_idioma(str(val), lang):
            titulos_ok[lang] = val
        else:
            print(f"AVISO título {lang} não está no idioma (não publico título em português no lugar): {val!r}", flush=True)
    rot.update({
        "total_s": total, "subs": subs, "cenas": cenas, "traducoes": trad,
        "honesta_ate": honesta, "titulos": titulos_ok,
        "descricoes": {l: ((tit.get("resumos") or {}).get(l, "") + "\n\n" + hashtags).strip() for l in ia.LANGS},
        "fonte": fonte, "thumb_texto": headline((cenas[0].get("head") or [""])[0] if cenas else "", rot.get("tema") or "", rot.get("jogo") or "") if cenas else (rot.get("titulo") or ""),
        "thumb_prompt": "", "sem_arte_ia": True,
    })
    if (rot["titulos"] or {}).get("pt-BR"):
        rot["titulo"] = rot["titulos"]["pt-BR"]
    rot.setdefault("ia_local", {})["fase"] = "ajustado"
    (W / "roteiro.json").write_text(json.dumps(rot, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ajustar ok: voz {dv:.1f}s, vídeo {total:.1f}s, {len(subs)} falas, {len(cenas)} cenas "
          f"({ntr} de trailer, {tr_tempo:.1f}s = {100 * tr_tempo / total:.0f}%), traduções {list(trad)}")


if __name__ == "__main__":
    os.chdir(W)
    {"roteiro": fase_roteiro, "ajustar": fase_ajustar}[sys.argv[1]]()
