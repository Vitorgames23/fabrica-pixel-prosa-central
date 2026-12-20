#!/usr/bin/env python3
"""Monta o painel estático da fábrica para o GitHub Pages (sem segredos, sem Netlify).

  painel_dados.py --src netlify/fabrica-app --estado estado --out /tmp/painel

Lê agenda/histórico/publicados/status (retrato do box), estado/canal-dia e o
retrato unificado das duas fábricas (estado/handoff.json + ATIVO.json só consulta).
Recusa títulos de Roblox/GTA 6. Não imprime nem copia tokens, caminhos do box
ou IDs da lista privada. Não altera ATIVO.json nem workflows de produção.
"""
from __future__ import annotations
import argparse, json, re, shutil, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
import sys

BRT = timezone(timedelta(hours=-3))
BLOQ = re.compile(r"(?i)\broblox\b|\bgta[\s_-]*(6|vi)\b|grand\s+theft\s+auto[\s:_-]*(6|vi)\b")
YOUTUBE_RE = re.compile(r"https?://(?:www\.)?(?:youtube\.com|youtu\.be)/[^\s<>\"']+", re.I)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SKIP_DIR = {".git", ".netlify", "prints", "node_modules"}
SKIP_FILE = {".sync-stamp", ".sync.lock", ".deploy-bloqueado", ".deploy-stamp", ".site-id"}
PATH_RE = re.compile(r"(?:/workspace|/home/box|/root/|file://|[A-Za-z]:\\)")


def hoje():
    return datetime.now(BRT).strftime("%Y-%m-%d")


def agora():
    return datetime.now(BRT).isoformat(timespec="seconds")


def load(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return default


def clean(s, default=""):
    if s is None:
        return default
    s = str(s)
    if PATH_RE.search(s):
        return default
    return s.strip() or default


def status_box_fresco(st_box: dict, hoje_s: str) -> bool:
    """Só considera o retrato do box atual quando data e pulso são recentes."""
    try:
        ts = datetime.fromisoformat(str(st_box.get("quando") or ""))
        if ts.tzinfo is None:
            return False
        age = (datetime.now(BRT) - ts.astimezone(BRT)).total_seconds()
        return st_box.get("data") == hoje_s and 0 <= age <= 900
    except (TypeError, ValueError, OverflowError):
        return False


def vid_id(url: str) -> str:
    m = re.search(r"(?:shorts/|watch\?v=|youtu\.be/|live/|embed/)([A-Za-z0-9_-]{11})", url or "")
    return m.group(1) if m else ""


def pub_url(text: str) -> str:
    for m in YOUTUBE_RE.findall(text or ""):
        url = m.rstrip(").,];")
        if "studio.youtube.com" in url.lower():
            continue
        return url
    return ""


def bloqueado(titulo, url="") -> bool:
    return bool(BLOQ.search((titulo or "") + " " + (url or "")))


def copiar_static(src: Path, out: Path) -> None:
    if out.exists():
        for p in out.iterdir():
            if p.name == ".git":
                continue
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
    out.mkdir(parents=True, exist_ok=True)
    for p in src.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(src)
        if any(part in SKIP_DIR for part in rel.parts):
            continue
        if rel.name in SKIP_FILE or rel.name.startswith(".") and rel.name not in {".nojekyll"}:
            continue
        if rel.suffix.lower() in {".log", ".map"}:
            continue
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)
    (out / ".nojekyll").write_text("", encoding="utf-8")


def agenda(estado: Path, hoje_s: str) -> dict:
    raw = load(estado / "agenda.json", {}) or {}
    dias = []
    for d in raw.get("dias") or []:
        if (d.get("data") or "") < hoje_s:
            continue
        tema = clean(d.get("tema"), "")
        if bloqueado(tema):
            continue
        dias.append({
            "data": d.get("data") or "",
            "dia_semana": d.get("dia_semana") or "",
            "horario": d.get("horario") or "",
            "categoria": d.get("categoria") or d.get("tipo") or "",
            "tipo": d.get("tipo") or "",
            "tema": tema,
            "status": d.get("status") or "",
        })
        if len(dias) >= 7:
            break
    return {"canal": "@Pixel-Prosa", "dias": dias}


def historico(estado: Path, src_data: Path, out_data: Path) -> dict:
    vids = {}
    hist = (estado / "historico.md").read_text(encoding="utf-8") if (estado / "historico.md").is_file() else ""
    por_id = {}
    for ln in hist.splitlines():
        m = re.search(r"(20\d\d-\d\d-\d\d)", ln)
        url = pub_url(ln)
        if m and url:
            por_id[vid_id(url)] = m.group(1)
        cols = [c.strip() for c in ln.split("|")]
        if len(cols) >= 6 and re.match(r"20\d\d-\d\d-\d\d", cols[1] or ""):
            url = pub_url(cols[5])
            if url and not bloqueado(cols[3], url):
                vids[url] = {"data": cols[1], "tipo": "longo" if re.search(r"longo", cols[2] + cols[3], re.I) else "short",
                             "titulo": clean(cols[3], "—"), "url": url}
    pub = load(estado / "publicados.json", {}) or {}
    for v in pub.get("videos") or []:
        url = pub_url(v.get("url") or "")
        if not url or bloqueado(v.get("titulo") or "", url):
            continue
        data = v.get("data") or ""
        if not DATE_RE.fullmatch(str(data)):
            data = por_id.get(vid_id(url), "")
        prev = vids.get(url) or {}
        vids[url] = {"data": data or prev.get("data") or "",
                     "tipo": v.get("tipo") or prev.get("tipo") or "short",
                     "titulo": clean(v.get("titulo"), prev.get("titulo") or "—"),
                     "url": url}
    for v in list(vids.values()):
        if not DATE_RE.fullmatch(v.get("data") or ""):
            v["data"] = por_id.get(vid_id(v.get("url") or ""), "")
    ordem = sorted(vids.values(), key=lambda v: v["data"] or "0000-00-00", reverse=True)
    out, longo = [], None
    out_data.mkdir(parents=True, exist_ok=True)
    for i, v in enumerate(ordem[:7]):
        thumb = ""
        # reaproveita thumb já publicável (hist-N.jpg do app), nunca caminho do box
        cand = src_data / f"hist-{i}.jpg"
        # tenta achar pelo índice antigo se a ordem mudou: copia se existir um hist com mesmo... skip, use sequential
        if cand.is_file():
            shutil.copy2(cand, out_data / f"hist-{i}.jpg")
            thumb = f"data/hist-{i}.jpg"
        # if not, leave empty (don't invent)
        item = {"data": v["data"] if DATE_RE.fullmatch(v["data"]) else "", "tipo": v["tipo"],
                "titulo": v["titulo"], "url": v["url"], "thumb": thumb}
        out.append(item)
        if v["tipo"] == "longo" and longo is None:
            if (src_data / "ultimo-longo.jpg").is_file():
                shutil.copy2(src_data / "ultimo-longo.jpg", out_data / "ultimo-longo.jpg")
            longo = {**item, "thumb": "data/ultimo-longo.jpg" if (out_data / "ultimo-longo.jpg").is_file() else ""}
    # if thumbs ended up mismatched after reorder, try copying all hist-*.jpg anyway (already did by index)
    return {"videos": out, "ultimo_longo": longo}


def retrato(estado: Path, hoje_s: str, agenda_d: dict) -> dict:
    st_box = load(estado / "status.json", {}) or {}
    dia = next((x for x in agenda_d.get("dias") or [] if x.get("data") == hoje_s), {})
    titulo = dia.get("tema") or ""
    tipo = (dia.get("tipo") or dia.get("categoria") or "").lower()
    etapas = [{"id": i, "nome": n, "estado": "espera", "mensagem": "", "progresso": 0, "nota": "", "erro": ""}
              for i, n in (("pauta", "Pauta"), ("roteiro", "Roteiro"), ("narracao", "Narração"), ("cenas", "Cenas"),
                           ("montagem", "Montagem"), ("shorts", "Shorts"), ("thumbnail", "Thumbnail"), ("agenda", "Agenda"))]
    box_fresco = status_box_fresco(st_box, hoje_s)
    canais = []
    for c, hh in (("pixel", "15:00"), ("anime", "17:00"), ("manga", "19:00")):
        # prefer canal-dia do GitHub / canal-dia-box
        gh = load(estado / "canal-dia" / c / f"{hoje_s}.json", {}) or {}
        box = load(estado / "canal-dia-box" / f"{c}.json", {}) or {}
        item = next((x for x in (st_box.get("canais") or []) if x.get("canal") == c), {})
        if gh.get("status") == "publicado":
            est, cod, msg = "FEITO", 0, f"{c} {hoje_s}: publicado pelo GitHub"
        elif gh.get("status") in ("enviado_privado", "reprovado_privado", "produzindo"):
            est, cod, msg = "GITHUB", 5, f"{c} {hoje_s}: {gh.get('status')}"
        elif box.get("data") == hoje_s and box.get("ec") in (0, 3, 4):
            mapa = {0: "FEITO", 3: "PRONTO", 4: "PRIVADO"}
            est, cod, msg = mapa[box["ec"]], box["ec"], box.get("msg") or ""
        elif box_fresco and item:
            est, cod, msg = item.get("estado") or "PENDENTE", item.get("codigo", 1), item.get("mensagem") or ""
        elif box_fresco:
            est, cod, msg = "PENDENTE", 1, f"{c} {hoje_s}: PENDENTE"
        else:
            est, cod, msg = "NÃO CONFIRMADO", None, "sem pulso recente do executor"
        canais.append({"canal": c, "horario": hh, "codigo": cod, "estado": est, "mensagem": clean(msg, "")[:200]})
    loop_ok = bool((st_box.get("loop") or {}).get("rodando")) if box_fresco else None
    if not box_fresco:
        msg = "Estado remoto desatualizado; atividade atual dos loops e canais não confirmada."
    elif "teoria" in tipo:
        msg = f"Hoje é teoria: {titulo or 'o tema do dia'}. O box produz a partir das 13h."
    elif "gameplay" in tipo:
        msg = f"Hoje é gameplay: {titulo or 'o jogo do dia'}. Produção a partir das 13h (GitHub às 13:30 se o Pixel estiver ativo)."
    else:
        msg = f"Aguardando o vídeo de hoje ({titulo or 'agenda'}). Produção a partir das 13h."
    if box_fresco:
        msg += " Loops da fábrica rodando." if loop_ok else " AVISO: loop de produção parado."
    ev = [{"hora": datetime.now(BRT).strftime("%H:%M:%S"), "mesa": "", "estado": "espera", "msg": msg[:100]}]
    return {
        "canal": "@Pixel-Prosa", "data": hoje_s, "titulo": titulo,
        "estado_geral": "espera", "mensagem": msg, "atualizado": agora() if box_fresco else (st_box.get("quando") or ""),
        "etapa_atual": None, "inicio": "", "fim": "",
        "eventos": ev, "etapas": etapas, "canais": canais,
        "loops": {"producao": loop_ok},
    }


def status(estado: Path, src_data: Path, hoje_s: str, agenda_d: dict) -> dict:
    raw = load(src_data / "status.json", {}) or {}
    if raw.get("data") == hoje_s and raw.get("estado_geral") in ("trabalhando", "pronto", "erro"):
        # confere canais se faltarem
        if not raw.get("canais"):
            r = retrato(estado, hoje_s, agenda_d)
            raw["canais"] = r["canais"]
            raw.setdefault("loops", r.get("loops"))
        return raw
    return retrato(estado, hoje_s, agenda_d)


def retrato_unificado(estado: Path, hoje_s: str) -> dict:
    """Junta o estado das duas fábricas (original + auxiliar ChatGPT) para o painel."""
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "codigo/canal-pipeline/multiagente"))
    import unificacao  # noqa: E402
    return unificacao.retrato_fabricas(estado, hoje_s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="netlify/fabrica-app")
    ap.add_argument("--estado", default="estado")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    src, estado, out = Path(a.src), Path(a.estado), Path(a.out)
    if not (src / "index.html").is_file():
        raise SystemExit(f"sem index.html em {src}")
    copiar_static(src, out)
    hoje_s = hoje()
    ag = agenda(estado, hoje_s)
    data = out / "data"
    data.mkdir(parents=True, exist_ok=True)
    hist = historico(estado, src / "data", data)
    st = status(estado, src / "data", hoje_s, ag)
    (data / "status.json").write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (data / "agenda.json").write_text(json.dumps(ag, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (data / "historico.json").write_text(json.dumps(hist, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    notas = load(src / "data" / "notas.json", {}) or {}
    (data / "notas.json").write_text(json.dumps(notas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    v0 = (hist.get("videos") or [None])[0]
    ultimo = {"titulo": v0["titulo"], "data": v0["data"], "url": v0["url"], "thumb": v0.get("thumb") or "", "tipo": v0.get("tipo", "")} if v0 else {"titulo": "—", "data": "", "url": "", "thumb": ""}
    (data / "ultimo.json").write_text(json.dumps(ultimo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fab = retrato_unificado(estado, hoje_s)
    (data / "fabricas.json").write_text(json.dumps(fab, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # recusa se algum JSON tiver padrão de segredo óbvio
    scan = re.compile(r"ya29\.|1//[A-Za-z0-9_-]{20,}|GOCSPX-|github_pat_|gh[opsur]_[A-Za-z0-9]{30,}")
    for f in data.glob("*.json"):
        if scan.search(f.read_text(encoding="utf-8", errors="ignore")):
            raise SystemExit(f"padrão de segredo em {f.name} — abortando o painel")
    print(f"painel montado em {out} (hoje={hoje_s}, estado={st['estado_geral']}, ultimo={ultimo.get('titulo')}, fabricas=sim)")


if __name__ == "__main__":
    main()
