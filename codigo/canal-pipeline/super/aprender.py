# -*- coding: utf-8 -*-
"""AUTO-APRIMORAMENTO SEGURO da super-fábrica (NB-15, 29/11/2026).

Depois de cada vídeo (enviado, pronto ou dry-run):
  1) COLETA  — qc-final.json, qc-video, checagem-fatos.json, qa.json, duração, ritmo da voz (palavras/s),
               formato, análise, e métricas reais (views/likes do publicados.json, atualizadas pelo yt-metricas).
  2) APRENDE — chama o ia-local-aprender (lições curtas e filtradas no aprendizados.md da IA local).
  3) PROPÕE  — ajustes de PARÂMETROS (ritmo, gancho, duração, fala sobre o trailer, nº de imagens/fontes) por regras
               simples e explicáveis (nada de IA mexendo em número).
  4) VALIDA  — cada proposta precisa: estar dentro dos LIMITES de parametros.json, passar nos testes
               (testes/test_super_fabrica.py) e o vídeo que a motivou ter QC aprovado (com QC reprovado só se aceitam
               propostas que deixam o vídeo MAIS conservador). Só então é aplicada, valendo do DIA SEGUINTE.
  5) REGISTRA — tudo no diário (super-fabrica/diario.md) e em super-fabrica/propostas/.
Mudança de CÓDIGO nunca é aplicada aqui: vira uma nota em propostas/ para virar PR com testes.
Nunca afrouxa trava: regras.json, blocklist, QC, canal-dia, ATIVO.json e tokens não são tocados."""
from __future__ import annotations
import json, re, shutil, subprocess, sys
from datetime import date, datetime, timedelta
from pathlib import Path

import superfabrica as SF

ROOT = SF.ROOT
PY = "/home/box/canalenv/bin/python3"
TESTPY = "/home/box/tools/super-venv/bin/python"   # tem pytest; os testes só usam a biblioteca padrão


def coletar(pasta: Path, canal: str) -> dict:
    run = pasta.parent if pasta.name == "_trabalho" else pasta
    work = run / "_trabalho" if (run / "_trabalho").is_dir() else run
    qf = SF.jl(run / "qc-final.json", {}) or {}
    cf = SF.jl(work / "checagem-fatos.json", {}) or {}
    rot = SF.jl(work / "roteiro.json", {}) or {}
    res = SF.jl(work / "resumo.json", {}) or {}
    qcv = {}
    for c in list(run.glob("qc-autonomo/*.json")) + list(run.glob("qc*/qc.json")) + list(work.glob("short_pt-BR_qc/qc.json")):
        j = SF.jl(c, {})
        if isinstance(j, list) and j:
            j = j[0]
        if isinstance(j, dict) and ("ok" in j or "aprovado" in j or "checks" in j):
            qcv = j; break
    vid = next((p for p in (run / "short.mp4", work / "short_pt-BR.mp4") if p.is_file()), None)
    dur = None
    if vid:
        r = subprocess.run([SF.ROOT.parent / "bin/ffprobe" if False else "/home/box/tools/bin/ffprobe", "-v", "error", "-show_entries",
                            "format=duration", "-of", "csv=p=0", str(vid)], capture_output=True, text=True)
        try:
            dur = float(r.stdout.strip())
        except ValueError:
            pass
    palavras = len((rot.get("texto_narracao") or "").split())
    vi = SF.jl(work / "voz.info.json", {}) or {}
    fala_s = vi.get("dur_s") or sum((SF.jl(p, {}) or {}).get("dur_s", 0) for p in work.glob("voz_*.info.json")) or None
    pubs = SF.jl(Path(SF.SAIDA[canal]) / "publicados.json", {}) or {}
    m = next((v for v in pubs.get("videos", []) if v.get("data") == run.name), {}) if isinstance(pubs, dict) else {}
    return {"pasta": str(run), "canal": canal, "data": run.name, "formato": rot.get("formato") or "classico",
            "qc_final_ok": qf.get("ok"), "qc_graves": qf.get("graves", []), "qc_leves": qf.get("leves", []),
            "qc_video_ok": qcv.get("ok", qcv.get("aprovado")), "fatos_flags": len(cf.get("flags", [])), "fatos_hard": cf.get("hard_restantes"),
            "duracao_s": dur, "palavras": palavras, "ritmo_pps": round(palavras / fala_s, 2) if fala_s else None,
            "n_videos_analisados": (rot.get("analise") or {}).get("n_videos"), "trailer_inteiro": bool(rot.get("trailer_inteiro")),
            "parametros_usados": rot.get("parametros") or res.get("parametros"),
            "views": m.get("views"), "likes": m.get("likes"), "comentarios": m.get("comentarios")}


def propor(c: dict, par: dict, limites: dict) -> list[dict]:
    """regras simples e explicáveis -> lista de {chave, de, para, motivo, conservadora}."""
    out = []
    def p(k, novo, motivo, cons):
        if k not in par or novo == par[k]:
            return
        anterior = next((x for x in out if x["chave"] == k), None)
        if anterior is not None:
            if anterior["para"] == novo:
                anterior["motivo"] += "; " + motivo
                anterior["conservadora"] = anterior["conservadora"] and cons
            return
        out.append({"chave": k, "de": par[k], "para": novo, "motivo": motivo, "conservadora": cons})
    r = c.get("ritmo_pps")
    if r and r > 2.75:
        p("voz_base_rate", max(limites["voz_base_rate"][0], int(par.get("voz_base_rate", -5)) - 1), f"narração rápida ({r} palavras/s)", True)
    elif r and r < 2.15:
        p("voz_base_rate", min(limites["voz_base_rate"][1], int(par.get("voz_base_rate", -5)) + 1), f"narração lenta ({r} palavras/s)", False)
    d = c.get("duracao_s")
    if d and d > SF.LIMITE_SHORT - 4:
        p("fala_sobre_trailer_max", round(max(limites["fala_sobre_trailer_max"][0], par.get("fala_sobre_trailer_max", 0.6) - 0.05), 2),
          f"vídeo no limite do Short ({d:.0f}s)", True)
    if (c.get("fatos_flags") or 0) >= 3:
        p("n_fontes", min(limites["n_fontes"][1], int(par.get("n_fontes", 4)) + 1), f"{c['fatos_flags']} alerta(s) da checagem de fatos: mais fontes para cruzar", True)
    if c.get("n_videos_analisados") is not None and c["n_videos_analisados"] < 2:
        p("n_fontes", min(limites["n_fontes"][1], int(par.get("n_fontes", 4)) + 1), "poucas transcrições disponíveis", True)
    # Métrica de um único vídeo não é evidência suficiente de efeito do gancho.
    # Avaliar coortes maduras com publico_aprendizado antes de propor experimento.
    return out


def rodar_testes() -> tuple[bool, str]:
    t = ROOT / "testes/test_super_fabrica.py"
    if not t.is_file():
        return False, "sem testes/test_super_fabrica.py"
    r = subprocess.run([TESTPY, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(t)], capture_output=True, text=True, timeout=600, cwd=str(ROOT))
    return r.returncode == 0, (r.stdout or r.stderr or "")[-400:]


def aprender(pasta: str, canal: str, aplicar: bool = True, chamar_ia: bool = True) -> dict:
    pasta = Path(pasta).resolve()
    c = coletar(pasta, canal)
    d = SF.jl(SF.PAR, {}) or {}
    par = dict((d.get("valores") or {}).get(canal) or {})
    limites = d.get("limites") or {}
    props = propor(c, par, limites)
    qc_ok = c.get("qc_final_ok") is True
    aplicadas, recusadas = [], []
    testes_ok, testes_msg = (None, "")
    if props and aplicar:
        testes_ok, testes_msg = rodar_testes()
    for pr in props:
        motivo = None
        if not SF.dentro_dos_limites(pr["chave"], pr["para"], limites):
            motivo = "fora dos limites"
        elif not testes_ok:
            motivo = "testes não passaram" if aplicar else "só simulação"
        elif not qc_ok and not pr["conservadora"]:
            motivo = "QC do vídeo não aprovado: só aceito ajuste mais conservador"
        (recusadas if motivo else aplicadas).append(dict(pr, recusa=motivo) if motivo else pr)
    vale = (date.today() + timedelta(days=1)).isoformat()
    if aplicadas and aplicar:
        bak = SF.PAR.with_name(SF.PAR.name + f".bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(SF.PAR, bak)
        for pr in aplicadas:
            d["valores"][canal][pr["chave"]] = pr["para"]
        d.setdefault("historico", []).append({"quando": SF.agora().isoformat(timespec="seconds"), "canal": canal, "video": c["pasta"],
                                              "vale_a_partir_de": vale, "mudancas": aplicadas})
        d["historico"] = d["historico"][-200:]
        d["atualizado_em"] = SF.agora().isoformat(timespec="seconds")
        SF.jw(SF.PAR, d)
    ia_msg = ""
    if chamar_ia:
        try:
            r = subprocess.run([str(ROOT / "bin/ia-local-aprender"), "--canal", canal, "--dias", "3"], capture_output=True, text=True, timeout=1500)
            ia_msg = (r.stdout or "").strip().splitlines()[-1:] and (r.stdout or "").strip().splitlines()[-1][:200]
        except Exception as e:
            ia_msg = f"ia-local-aprender não rodou: {type(e).__name__}"
    reg = {"quando": SF.agora().isoformat(timespec="seconds"), "coleta": c, "propostas": props, "aplicadas": aplicadas,
           "recusadas": recusadas, "testes_ok": testes_ok, "testes": testes_msg, "vale_a_partir_de": vale if aplicadas else None, "ia_local": ia_msg}
    SF.jw(SF.SAIDA_SUPER / "propostas" / f"{c['data']}-{canal}.json", reg)
    SF.diario(f"aprender {canal} {c['data']} ({c['formato']}): QC final {'ok' if qc_ok else 'NÃO ok'}, {c.get('duracao_s') and round(c['duracao_s'])}s, "
              f"ritmo {c.get('ritmo_pps')} p/s; {len(props)} proposta(s), {len(aplicadas)} aplicada(s)"
              + (f" a partir de {vale}: " + ", ".join(f"{x['chave']} {x['de']}→{x['para']}" for x in aplicadas) if aplicadas else "")
              + (f"; recusadas: " + ", ".join(f"{x['chave']} ({x['recusa']})" for x in recusadas) if recusadas else ""))
    return reg


def pendentes(dias: int = 3) -> list[tuple[str, str]]:
    """vídeos recentes (enviados/prontos) ainda sem registro de aprendizado."""
    out = []
    for canal, base in SF.SAIDA.items():
        for k in range(dias):
            d = (date.today() - timedelta(days=k)).isoformat()
            run = Path(base) / d
            if not (run / "short.mp4").is_file() or not (run / "qc-final.json").is_file():
                continue
            if (SF.SAIDA_SUPER / "propostas" / f"{d}-{canal}.json").is_file():
                continue
            out.append((canal, str(run)))
    return out
