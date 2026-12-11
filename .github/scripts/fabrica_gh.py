#!/usr/bin/env python3
"""Orquestração da fábrica no GitHub Actions (fabrica-produzir / fabrica-publicar).

Subcomandos (todos sem imprimir segredos):
  decidir  --canal C --data D [--forcar] [--manual]   -> GITHUB_OUTPUT: produzir, motivo, tipo, jogo
  token    --canal C                                  -> grava o token do canal SÓ no runner (chmod 600), mascarado
  estado   --canal C --data D --status S [--video V] [--nota N] [--run-url U]
  portao   --canal C --pasta PK --rc RC               -> GITHUB_OUTPUT: aprovado, motivos, comentario, titulo
  video-id --pasta PK                                 -> imprime o video_id do publicar.json (vazio se não enviou)

Estados (estado/canal-dia/<canal>/<data>.json): produzindo · publicado · enviado_privado (passou nos portões mas a troca
para público falhou) · reprovado_privado (QC/fatos falhou: subiu PRIVADO p/ revisão) · bloqueado (lista de bloqueio:
NÃO sobe nada) · falhou (erro técnico: o box assume como reserva) · delegado_box (tipo do dia ainda não roda no GitHub).
"""
from __future__ import annotations
import json, os, re, subprocess, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

BRT = timezone(timedelta(hours=-3))
ROOT = Path(__file__).resolve().parents[2]
EST = ROOT / "estado" / "canal-dia"
ENV = {"pixel": "YOUTUBE_TOKEN_PIXEL", "anime": "YOUTUBE_TOKEN_ANIME", "manga": "YOUTUBE_TOKEN_MANGA"}
TERMINAIS = {"publicado", "enviado_privado", "reprovado_privado", "bloqueado"}


def opt(a, n, d=None):
    return a[a.index(n) + 1] if n in a and a.index(n) + 1 < len(a) else d


def saida(**kw):
    out = os.environ.get("GITHUB_OUTPUT")
    for k, v in kw.items():
        v = str(v).replace("\n", " ").replace("\r", " ")
        print(f"{k}={v}")
        if out:
            with open(out, "a", encoding="utf-8") as f:
                f.write(f"{k}={v}\n")


def mask(v):
    if isinstance(v, str) and len(v) >= 6:
        print(f"::add-mask::{v}", flush=True)


def ler_json(p, d=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return d


def agora():
    return datetime.now(BRT)


def canal_ativo(cfg, c, data):
    """true só se ATIVO[c] is True e a data >= a_partir_de[c] (quando esse campo existe).
    O portão de data vale também para disparo manual e --forcar: evita o agendamento das 13:30
    (e um clique acidental) produzir no dia 29/11, que fica com o box."""
    if not isinstance(cfg, dict) or cfg.get(c) is not True:
        return False
    desde = cfg.get("a_partir_de")
    desde = desde.get(c) if isinstance(desde, dict) else None
    if desde and str(data) < str(desde):
        return False
    return True


def decidir(a):
    c, data = opt(a, "--canal"), opt(a, "--data") or agora().strftime("%Y-%m-%d")
    forcar, manual = "--forcar" in a, "--manual" in a
    tipo, jogo = c, ""
    if c == "pixel":
        ag = ler_json(ROOT / "estado" / "agenda.json", {}) or {}
        dia = next((x for x in ag.get("dias", []) if x.get("data") == data), {})
        tipo = dia.get("tipo") or ("gameplay" if dia.get("jogo_id") else "")
        jogo = dia.get("jogo_id") or ""
        if not tipo:
            tipo, jogo = "gameplay", ""
    cfg = ler_json(EST / "ATIVO.json", {}) or {}
    ativo = canal_ativo(cfg, c, data)
    st = ler_json(EST / c / f"{data}.json", {}) or {}
    box = ler_json(ROOT / "estado" / "canal-dia-box" / f"{c}.json", {}) or {}
    motivo, produzir = "", True
    if not ativo:
        desde = cfg.get("a_partir_de")
        desde = desde.get(c) if isinstance(desde, dict) else None
        if cfg.get(c) is True and desde and str(data) < str(desde):
            produzir, motivo = False, (
                f"canal {c} só entra no GitHub a partir de {desde} — nesta data o box produz"
            )
        else:
            produzir, motivo = False, (
                f"canal {c} NÃO está ativo no GitHub (estado/canal-dia/ATIVO.json) — o box produz"
            )
    elif not forcar and st.get("status") in TERMINAIS:
        produzir, motivo = False, f"GitHub já fez {c} {data}: {st.get('status')} {st.get('video') or ''}"
    elif not forcar and st.get("status") == "produzindo":
        try:
            idade = (agora() - datetime.fromisoformat(st["quando"])).total_seconds()
        except Exception:
            idade = 1e9
        if idade < 4 * 3600:
            produzir, motivo = False, f"outro run já está produzindo {c} {data}"
    if produzir and not forcar and box.get("data") == data and (box.get("ec") in (0, 3, 4) or box.get("box_produzindo")):
        produzir, motivo = False, f"o BOX já cuidou/está cuidando de {c} {data} (ec={box.get('ec')}, produzindo={box.get('box_produzindo')})"
    if produzir and not manual and c == "pixel" and tipo == "gameplay":
        if not isinstance(jogo, str) or not jogo.strip():
            produzir, motivo = False, "Sem jogo na agenda: desativada a escolha automática de Dino."
        elif jogo.strip().casefold() == "dino":
            produzir, motivo = False, "Short do Dino pausado por Vitor nos envios agendados."
    blob = json.dumps({"tipo": tipo, "jogo": jogo})
    if re.search(r"(?i)roblox|gta\s*-?\s*(6|vi)\b|fa[ií]sca|free\s*fire", blob):
        produzir, motivo = False, f"BLOQUEADO pelas regras do Vitor: {blob}"
    if produzir and tipo not in ("gameplay",):
        motivo = (f"tipo '{tipo}' ainda não roda no GitHub (precisa de trailer oficial/IA local; ver docs) — delegado ao box")
        produzir = False
        saida(delegar="true")
    else:
        saida(delegar="false")
    saida(produzir=str(produzir).lower(), motivo=motivo or "ok", tipo=tipo, jogo=jogo, data=data, ativo=str(ativo).lower())


def token(a):
    c = opt(a, "--canal")
    raw = os.environ.get(ENV[c], "")
    if not raw.strip():
        print(f"::error::secret {ENV[c]} ausente"); sys.exit(1)
    info = json.loads(raw)
    for k in ("token", "refresh_token", "client_secret", "client_id"):
        mask(info.get(k))
    cs_raw = os.environ.get("YOUTUBE_CLIENT_SECRET", "")
    if cs_raw.strip():
        cs = json.loads(cs_raw); cs = cs.get("installed") or cs.get("web") or cs
        mask(cs.get("client_secret"))
        info.setdefault("client_id", cs.get("client_id"))
        if not info.get("client_secret"):
            info["client_secret"] = cs.get("client_secret")
        info.setdefault("token_uri", cs.get("token_uri", "https://oauth2.googleapis.com/token"))
    info.setdefault("token_uri", "https://oauth2.googleapis.com/token")
    d = Path("/workspace/entrega/youtube-api"); d.mkdir(parents=True, exist_ok=True); os.chmod(d, 0o700)
    p = d / f"token_{c}.json"
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(info, f)
    print(f"token do canal {c} pronto no runner (valores mascarados, nunca vão para artefato/commit)")


def estado(a):
    c, data, st = opt(a, "--canal"), opt(a, "--data"), opt(a, "--status")
    p = EST / c / f"{data}.json"; p.parent.mkdir(parents=True, exist_ok=True)
    d = {"canal": c, "data": data, "status": st, "video": opt(a, "--video") or None,
         "url": (f"https://youtube.com/shorts/{opt(a, '--video')}" if opt(a, "--video") else None),
         "nota": opt(a, "--nota") or "", "run_url": opt(a, "--run-url") or "",
         "quando": agora().isoformat(timespec="seconds"), "onde": "github-actions"}
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"estado {c} {data}: {st}")


def bloqueio(textos):
    exe = Path("/home/box/tools/canal-pipeline/bin/canal-bloqueio")
    blob = "\n".join(t for t in textos if t)
    if exe.exists():
        r = subprocess.run([str(exe), "texto", blob], capture_output=True, text=True)
        if r.returncode != 0:
            return (r.stdout or r.stderr or "bloqueio").strip()[:300]
    if re.search(r"(?i)roblox|gta\s*-?\s*(6|vi)\b|fa[ií]sca|free\s*fire", blob):
        return "termo bloqueado (Roblox/GTA 6/Faísca/Free Fire)"
    return None


def portao(a):
    c, pk, rc = opt(a, "--canal"), Path(opt(a, "--pasta")), int(opt(a, "--rc", "1"))
    motivos = []
    pj = ler_json(pk / "publicar.json", None)
    if pj is None:
        saida(aprovado="false", bloqueado="false", tem_pacote="false", motivos="sem pacote (publicar.json)", comentario="", titulo="")
        return
    if rc != 0:
        motivos.append(f"rodar-gameplay saiu com {rc} (2 = REPROVADO na checagem de narração/fatos/legendas)")
    qc = ler_json(pk / "qc-final.json", {}) or {}
    if not qc.get("ok"):
        motivos.append("qc-final reprovado: " + "; ".join(map(str, (qc.get("graves") or [])))[:200])
    titulo = pj.get("titulo_ptBR") or pj.get("titulo") or ""
    desc = pj.get("descricao_ptBR") or pj.get("descricao") or ""
    b = bloqueio([titulo, desc, json.dumps(pj.get("credito_jogo") or "", ensure_ascii=False)])
    if not desc.strip() or not titulo.strip():
        motivos.append("título/descrição vazios")
    if c == "pixel" and not (pj.get("credito_jogo") or re.search(r"(?i)cr[eé]dito|licen", desc)):
        motivos.append("sem linha de crédito/licença do jogo")
    if not re.search(r"(?i)\bIA\b|intelig[eê]ncia artificial|narra[cç][aã]o (sint|gerada)|voz sint", desc + titulo):
        motivos.append("sem linha de transparência (IA/voz sintética)")
    jogo = re.sub(r"(?i)^IA JOGA\s+|\s*\(.*$|\s*#.*$", "", titulo).strip() or "esse jogo"
    com = pj.get("comentario") or (f"Qual recorde vocês conseguem no {jogo}? Comenta aí!" if c == "pixel" else "")
    if b:
        saida(aprovado="false", bloqueado="true", tem_pacote="true", motivos="BLOQUEADO: " + b, comentario="", titulo=titulo)
        return
    saida(aprovado=str(not motivos).lower(), bloqueado="false", tem_pacote="true", motivos="; ".join(motivos) or "ok",
          comentario=com, titulo=titulo)


def video_id(a):
    pj = ler_json(Path(opt(a, "--pasta")) / "publicar.json", {}) or {}
    print((pj.get("youtube") or {}).get("video_id") or "")


if __name__ == "__main__":
    a = sys.argv[1:]
    cmds = {"decidir": decidir, "token": token, "estado": estado, "portao": portao, "video-id": video_id}
    if not a or a[0] not in cmds:
        print(__doc__); sys.exit(2)
    cmds[a[0]](a[1:])
