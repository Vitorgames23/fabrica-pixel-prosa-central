#!/usr/bin/env python3
"""Unificação das duas fábricas no repo central (T-0012, dry-run/operacional).

Fonte única de agenda, tarefas, diário e estado de publicação:
  Vitorgames23/fabrica-pixel-prosa-central

Fábrica original (Grok / box, e GitHub Actions quando o canal está ativo):
  mantém sua rotina original de produção e publicação.

Fábrica do ChatGPT (cloud-studio no repo privado pixel-prosa-producao-privada):
  trabalha com revisão privada e publicação manual sob aprovação por vídeo.
  Fala com a original só por handoff de
  metadados sanitizados (caixa-de-entrada, acao=handoff). Sem mídia, sem
  credenciais, sem conteúdo do repo privado, sem MCP.

Nada neste módulo envia, publica ou lê tokens.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

BRT = timezone(timedelta(hours=-3))

SCHEMA_VERSAO = 1
CANAIS = ("pixel", "anime", "manga")
FORMATOS = ("short", "longo")
ORIGENS = ("cloud-studio", "box", "github-actions")
AGENTES = ("chatgpt", "vitor", "grok", "ollama", "sistema")
AGENTES_CAIXA = ("chatgpt", "vitor")
TIPOS = ("revisao", "teste", "status", "proposta", "bloqueio", "ocupacao")
TIPOS_PRODUCAO = frozenset({"proposta", "ocupacao"})
TIPOS_AUXILIARES = frozenset({"revisao", "teste", "status", "bloqueio"})
ESTADOS = (
    "proposto",
    "em_revisao",
    "revisado_ok",
    "revisado_bloqueado",
    "teste_ok",
    "teste_falhou",
    "ocupado",
    "ignorado_duplicata",
    "encerrado",
)
ESTADOS_TERMINAIS = frozenset({"ignorado_duplicata", "encerrado"})
# 0 FEITO · 3 PRONTO · 4 ENVIADO PRIVADO · 5 GitHub cuida — não começar outra produção
TRAVA_PRODUCAO = frozenset({0, 3, 4, 5})
EC_LEGENDA = {
    0: "FEITO",
    1: "PENDENTE",
    3: "PRONTO",
    4: "PRIVADO",
    5: "GITHUB",
}
HORARIO = {"pixel": "15:00", "anime": "17:00", "manga": "19:00"}
CANAL_NOME = {
    "pixel": "Pixel Prosa",
    "anime": "Vitor Games",
    "manga": "Vitormax tv",
}

CAMPOS = (
    "versao",
    "agente",
    "origem",
    "tipo",
    "canal",
    "data",
    "formato",
    "estado",
    "resumo",
    "tarefa",
    "evidencias",
    "bloqueios",
    "canal_dia",
    "criado_em",
    "id",
)

# recusa o handoff inteiro (não só redige) se achar isso no JSON
SEGREDO = re.compile(
    r"ya29\.[A-Za-z0-9._\-]+"
    r"|1//[A-Za-z0-9._\-]{20,}"
    r"|\bgh[opsur]_[A-Za-z0-9]{20,}\b"
    r"|\bgithub_pat_[A-Za-z0-9_]{20,}\b"
    r"|\bnf[cp]_[A-Za-z0-9._\-]{16,}\b"
    r"|\bsk-[A-Za-z0-9_\-]{20,}\b"
    r"|\bAIza[0-9A-Za-z_\-]{30,}\b"
    r"|GOCSPX-[A-Za-z0-9_\-]{10,}"
    r"|(?i:bearer\s+[A-Za-z0-9._\-]{16,})"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|(?i:(access_token|refresh_token|client_secret|NETLIFY_AUTH_TOKEN|YOUTUBE_TOKEN"
    r"|YOUTUBE_CLIENT_SECRET|IA_CHAT_SENHA)\s*[:=])"
)
BLOQ = re.compile(
    r"(?i)\broblox\b|\bgta[\s_-]*(6|vi)\b|grand\s+theft\s+auto[\s:_-]*(6|vi)\b"
)
PATH_PRIV = re.compile(
    r"(?:/workspace|/home/box|/root/|file://|[A-Za-z]:\\|"
    r"(?i:mcp_tokens)|/multiagente-segredos|"
    r"127\.0\.0\.1:8795|:8795/mcp)"
)
REPO_PRIVADO = re.compile(
    r"(?i)(?:https?://)?(?:www\.)?github\.com/Vitorgames23/"
    r"(?:pixel-prosa-producao-privada|fabrica-pixel-prosa)(?!-central)"
)
MEDIA = re.compile(
    r"(?i)data:(audio|video|image)/|\"(mp4|wav|mp3|ogg|webm|mkv|aac|png|jpe?g|webp)_base64\"|"
    r"-----BEGIN[^\n]*-----"
)
TAREFA_RE = re.compile(r"^T-\d{4,}$")
DATA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:[+-]\d{2}:\d{2}|Z)$")
HOSTS_OK = (
    "youtube.com",
    "www.youtube.com",
    "youtu.be",
    "m.youtube.com",
    "github.com",
    "vitorgames23.github.io",
    "fabrica-pixel-prosa.netlify.app",
)


def agora() -> str:
    return datetime.now(BRT).isoformat(timespec="seconds")


def hoje() -> str:
    return datetime.now(BRT).strftime("%Y-%m-%d")


def chave(canal: str, data: str, formato: str) -> str:
    return f"{canal}:{data}:{formato}"


def _texto(v: Any) -> str:
    if v is None:
        return ""
    return v if isinstance(v, str) else str(v)


def _scan(txt: str) -> list[str]:
    erros = []
    if SEGREDO.search(txt):
        erros.append("padrão de segredo — handoff recusado por inteiro")
    if PATH_PRIV.search(txt):
        erros.append("caminho ou serviço privado (box, workspace, MCP) — recusado")
    if REPO_PRIVADO.search(txt):
        erros.append("referência ao repo privado ou ao cloud-studio público antigo — recusado no corpo")
    if BLOQ.search(txt):
        erros.append("tema bloqueado (Roblox / GTA 6) — recusado")
    if MEDIA.search(txt):
        erros.append("mídia ou chave embutida — recusado")
    return erros


def _url_ok(url: str) -> str | None:
    u = (url or "").strip()
    if not u or len(u) > 300:
        return None
    if not u.startswith("https://"):
        return None
    if "studio.youtube.com" in u.lower():
        return None
    p = urlparse(u)
    host = (p.hostname or "").lower()
    if host not in HOSTS_OK:
        return None
    if host == "github.com":
        path = p.path or ""
        if not path.startswith("/Vitorgames23/fabrica-pixel-prosa-central"):
            return None
    if host == "vitorgames23.github.io":
        if not (p.path or "").startswith("/fabrica-pixel-prosa-central"):
            return None
    if any(_scan(u)):
        return None
    return u


def canal_ativo_gh(cfg: dict, canal: str, data: str) -> bool:
    """Lê ATIVO.json só para consulta. Não altera o arquivo."""
    if not isinstance(cfg, dict) or cfg.get(canal) is not True:
        return False
    desde = cfg.get("a_partir_de")
    desde = desde.get(canal) if isinstance(desde, dict) else None
    if desde and str(data) < str(desde):
        return False
    return True


def executor_do_dia(cfg: dict | None, canal: str, data: str) -> str:
    if canal_ativo_gh(cfg or {}, canal, data):
        return "github-actions"
    return "box"


def validar_handoff(d: Any) -> tuple[bool, list[str], dict | None]:
    """Valida e devolve um dicionário só com campos públicos permitidos."""
    erros: list[str] = []
    if not isinstance(d, dict):
        return False, ["handoff precisa ser um objeto JSON"], None
    if d.get("acao") == "handoff" and isinstance(d.get("handoff"), dict):
        meta = {k: v for k, v in d.items() if k in ("agente", "acao")}
        d = {**d["handoff"]}
        if "agente" not in d and "agente" in meta:
            d["agente"] = meta["agente"]
    brutos = json.dumps(d, ensure_ascii=False)
    erros.extend(_scan(brutos))
    if erros:
        return False, erros, None
    extra = [k for k in d.keys() if k not in CAMPOS and k not in {"acao", "chave"}]
    if extra:
        erros.append("campos não permitidos: " + ", ".join(sorted(extra)[:12]))
    versao = d.get("versao", SCHEMA_VERSAO)
    if versao != SCHEMA_VERSAO:
        erros.append(f"versao de schema inválida: {versao!r} (aceita {SCHEMA_VERSAO})")
    agente = _texto(d.get("agente")).strip().lower()
    if agente not in AGENTES:
        erros.append("agente inválido")
    origem = _texto(d.get("origem")).strip().lower() or "cloud-studio"
    if origem not in ORIGENS:
        erros.append("origem inválida")
    tipo = _texto(d.get("tipo")).strip().lower()
    if tipo not in TIPOS:
        erros.append("tipo inválido")
    canal = _texto(d.get("canal")).strip().lower()
    if canal not in CANAIS:
        erros.append("canal inválido")
    data = _texto(d.get("data")).strip()
    if not DATA_RE.fullmatch(data):
        erros.append("data inválida (use AAAA-MM-DD)")
    formato = _texto(d.get("formato")).strip().lower()
    if formato not in FORMATOS:
        erros.append("formato inválido (short ou longo)")
    estado = _texto(d.get("estado")).strip().lower() or ("proposto" if tipo in TIPOS_PRODUCAO else "em_revisao")
    if estado not in ESTADOS:
        erros.append("estado inválido")
    resumo = _texto(d.get("resumo")).strip()
    if not resumo:
        erros.append("resumo vazio")
    if len(resumo) > 400:
        resumo = resumo[:400].rstrip()
    tarefa = d.get("tarefa")
    if tarefa in ("", None):
        tarefa = None
    elif not (isinstance(tarefa, str) and TAREFA_RE.fullmatch(tarefa)):
        erros.append("tarefa inválida (use T-0000)")
    ev_in = d.get("evidencias") or []
    if ev_in and not isinstance(ev_in, list):
        erros.append("evidencias precisa ser uma lista")
        ev_in = []
    evidencias = []
    for item in ev_in[:8]:
        ok = _url_ok(_texto(item))
        if not ok:
            erros.append(f"evidencia recusada: {str(item)[:80]}")
        elif ok not in evidencias:
            evidencias.append(ok)
    bloq_in = d.get("bloqueios") or []
    if bloq_in and not isinstance(bloq_in, list):
        erros.append("bloqueios precisa ser uma lista")
        bloq_in = []
    bloqueios = []
    for item in bloq_in[:8]:
        s = _texto(item).strip()
        if not s:
            continue
        e2 = _scan(s)
        if e2:
            erros.extend(e2)
            continue
        bloqueios.append(s[:200])
    canal_dia = d.get("canal_dia")
    cd = None
    if canal_dia is not None:
        if not isinstance(canal_dia, dict):
            erros.append("canal_dia precisa ser um objeto {codigo, estado}")
        else:
            try:
                codigo = int(canal_dia.get("codigo"))
            except (TypeError, ValueError):
                erros.append("canal_dia.codigo inválido")
                codigo = None
            est = _texto(canal_dia.get("estado") or EC_LEGENDA.get(codigo, "")).strip()[:40]
            if codigo is not None:
                cd = {"codigo": codigo, "estado": est or EC_LEGENDA.get(codigo, str(codigo))}
    criado = _texto(d.get("criado_em")).strip() or agora()
    if not ISO_RE.fullmatch(criado):
        erros.append("criado_em inválido (ISO 8601)")
    hid = _texto(d.get("id")).strip()
    if hid and (len(hid) > 80 or not re.fullmatch(r"[A-Za-z0-9._:-]+", hid)):
        erros.append("id inválido")
    if erros:
        return False, erros, None
    out = {
        "versao": SCHEMA_VERSAO,
        "id": hid or f"H-{canal}-{data}-{formato}-{criado.replace(':', '').replace('+', 'p')[:20]}",
        "agente": agente,
        "origem": origem,
        "tipo": tipo,
        "canal": canal,
        "data": data,
        "formato": formato,
        "estado": estado,
        "resumo": resumo,
        "tarefa": tarefa,
        "evidencias": evidencias,
        "bloqueios": bloqueios,
        "canal_dia": cd,
        "criado_em": criado,
        "chave": chave(canal, data, formato),
    }
    # conferência final do objeto já sanitizado
    erros = _scan(json.dumps(out, ensure_ascii=False))
    if erros:
        return False, erros, None
    return True, [], out


def _indice(caminho: Path) -> list[dict]:
    if not caminho.is_file():
        return []
    out = []
    for ln in caminho.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            e = json.loads(ln)
        except Exception:
            continue
        if isinstance(e, dict):
            out.append(e)
    return out


def consultar_trava(canal: str, data: str, formato: str, ec: int | None,
                    existentes: list[dict], tipo: str) -> tuple[bool, str]:
    """Respeita a trava canal-dia e a deduplicação por canal/data/formato.

    Produção (proposta/ocupacao): bloqueada se canal-dia já trava o dia
    (FEITO, PRONTO, PRIVADO, GITHUB), para qualquer formato — a trava da
    fábrica é por canal+data. Também bloqueia se já houver proposta/ocupação
    aberta na mesma chave canal/data/formato.

    Auxiliar (revisao/teste/status/bloqueio): permitido mesmo com a trava,
    porque não produz nem publica. A deduplicação idêntica fica em pode_registrar.
    """
    if tipo not in TIPOS_PRODUCAO:
        return True, "ok: handoff auxiliar (não produz nem publica)"
    if ec in TRAVA_PRODUCAO:
        return False, (
            f"trava canal-dia: {canal} {data} já está "
            f"{EC_LEGENDA.get(ec, ec)} (ec={ec}) — não iniciar outra produção"
        )
    for e in existentes:
        if (
            e.get("canal") == canal
            and e.get("data") == data
            and e.get("formato") == formato
            and e.get("tipo") in TIPOS_PRODUCAO
            and e.get("estado") not in ESTADOS_TERMINAIS
        ):
            return False, (
                f"duplicata: já existe {e.get('tipo')} "
                f"{e.get('estado')} para {chave(canal, data, formato)}"
            )
    return True, "ok: dia livre para proposta/ocupação"



def pode_registrar(sanitizado: dict, ec: int | None, existentes: list[dict]) -> tuple[bool, str]:
    tipo = sanitizado["tipo"]
    canal, data, formato = sanitizado["canal"], sanitizado["data"], sanitizado["formato"]
    estado = sanitizado["estado"]
    if tipo in TIPOS_PRODUCAO:
        ok, msg = consultar_trava(canal, data, formato, ec, existentes, tipo)
        return ok, msg
    for e in existentes:
        if (
            e.get("canal") == canal
            and e.get("data") == data
            and e.get("formato") == formato
            and e.get("tipo") == tipo
            and e.get("estado") == estado
            and e.get("estado") not in ESTADOS_TERMINAIS
        ):
            return False, (
                f"duplicata: já existe {tipo}/{estado} para {chave(canal, data, formato)}"
            )
    return True, "ok: handoff auxiliar (não produz nem publica)"


def registrar(sanitizado: dict, store: Path, ec: int | None = None,
              dry_run: bool = False) -> dict:
    """Acrescenta o handoff ao índice (append-only) e atualiza o retrato vigente.

    store: pasta (no box, multiagente/dados/handoff). dry_run não escreve.
    """
    store = Path(store)
    indice_p = store / "indice.jsonl"
    vigentes_p = store / "vigentes.json"
    existentes = _indice(indice_p)
    if vigentes_p.is_file():
        try:
            vig = json.loads(vigentes_p.read_text(encoding="utf-8"))
            if isinstance(vig, dict) and isinstance(vig.get("itens"), list):
                # vigentes já estão no índice; só usamos o índice para dedup
                pass
        except Exception:
            pass
    ok, msg = pode_registrar(sanitizado, ec if ec is not None else (
        (sanitizado.get("canal_dia") or {}).get("codigo")
    ), existentes)
    resultado = {
        "ok": ok,
        "motivo": msg,
        "dry_run": bool(dry_run),
        "handoff": sanitizado,
        "chave": sanitizado["chave"],
        "escrito": False,
    }
    if not ok:
        return resultado
    if dry_run:
        resultado["motivo"] = "dry-run: seria registrado — " + msg
        return resultado
    store.mkdir(parents=True, exist_ok=True)
    with indice_p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(sanitizado, ensure_ascii=False) + "\n")
    vigentes = _vigentes_de(existentes + [sanitizado])
    vigentes_p.write_text(json.dumps({"itens": vigentes}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    resultado["escrito"] = True
    resultado["motivo"] = "registrado — " + msg
    return resultado


def _vigentes_de(itens: list[dict]) -> list[dict]:
    """Último handoff não terminal por chave+tipo."""
    last: dict[tuple, dict] = {}
    for e in itens:
        if e.get("estado") in ESTADOS_TERMINAIS:
            key = (e.get("canal"), e.get("data"), e.get("formato"), e.get("tipo"))
            last.pop(key, None)
            continue
        key = (e.get("canal"), e.get("data"), e.get("formato"), e.get("tipo"))
        last[key] = e
    return list(last.values())


def exportar_publico(store: Path) -> dict:
    """Retrato sanitizado para estado/handoff.json no repo público."""
    store = Path(store)
    itens = _indice(store / "indice.jsonl")
    vigentes = _vigentes_de(itens)
    # revalida tudo que vai ao público
    pub = []
    for e in vigentes:
        ok, _, s = validar_handoff(e)
        if ok and s:
            pub.append(s)
    return {
        "versao": SCHEMA_VERSAO,
        "fonte": "metadados sanitizados (sem mídia, sem credenciais, sem repo privado)",
        "atualizado": agora(),
        "itens": pub,
    }


def ler_handoffs_estado(estado: Path) -> list[dict]:
    p = Path(estado) / "handoff.json"
    d = {}
    if p.is_file():
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            d = {}
    itens = d.get("itens") if isinstance(d, dict) else []
    return [x for x in (itens or []) if isinstance(x, dict)]


def _load(p: Path, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return default


def retrato_fabricas(estado: Path, hoje_s: str | None = None,
                     tarefas: dict | list | None = None,
                     diario: list | None = None) -> dict:
    """Monta o retrato conjunto das duas fábricas para o painel (só dados públicos)."""
    estado = Path(estado)
    hoje_s = hoje_s or hoje()
    ativo = _load(estado / "canal-dia" / "ATIVO.json", {}) or {}
    # nunca inclui o campo _leia inteiro se tiver coisa demais; só flags
    ativo_flags = {c: bool(ativo.get(c) is True) for c in CANAIS}
    desde = ativo.get("a_partir_de") if isinstance(ativo.get("a_partir_de"), dict) else {}
    ativo_desde = {c: str(desde[c]) for c in CANAIS if c in desde}

    canais_orig = []
    st_box = _load(estado / "status.json", {}) or {}
    for c in CANAIS:
        gh = _load(estado / "canal-dia" / c / f"{hoje_s}.json", {}) or {}
        box = _load(estado / "canal-dia-box" / f"{c}.json", {}) or {}
        item = next((x for x in (st_box.get("canais") or []) if x.get("canal") == c), {})
        exe = executor_do_dia(ativo, c, hoje_s)
        if gh.get("status") == "publicado":
            est, cod = "FEITO", 0
        elif gh.get("status") in ("enviado_privado", "reprovado_privado", "produzindo"):
            est, cod = "GITHUB", 5
        elif box.get("data") == hoje_s and box.get("ec") in (0, 3, 4, 5):
            est, cod = EC_LEGENDA.get(box["ec"], str(box["ec"])), box["ec"]
        elif item:
            raw_est = str(item.get("estado") or "PENDENTE")
            est = "PRIVADO" if "PRIVADO" in raw_est.upper() else (
                "FEITO" if raw_est.startswith("FEITO") else (
                    "PRONTO" if "PRONTO" in raw_est.upper() else (
                        "GITHUB" if "GITHUB" in raw_est.upper() or item.get("codigo") == 5 else (
                            "PENDENTE" if "PENDENTE" in raw_est.upper() else raw_est[:20]
                        )
                    )
                )
            )
            try:
                cod = int(item.get("codigo", 1))
            except (TypeError, ValueError):
                cod = 1
        else:
            est, cod = "PENDENTE", 1
        canais_orig.append({
            "canal": c,
            "nome": CANAL_NOME[c],
            "horario": HORARIO[c],
            "executor": exe,
            "executor_nome": "GitHub Actions" if exe == "github-actions" else "computador da fábrica (box)",
            "estado": est,
            "codigo": cod,
            "github_ativo_nesta_data": canal_ativo_gh(ativo, c, hoje_s),
        })

    handoffs = ler_handoffs_estado(estado)
    hoje_h = [h for h in handoffs if h.get("data") == hoje_s]
    # só campos já sanitizados
    aux = []
    for h in hoje_h:
        ok, _, s = validar_handoff(h)
        if ok and s:
            aux.append({
                "canal": s["canal"],
                "formato": s["formato"],
                "tipo": s["tipo"],
                "estado": s["estado"],
                "agente": s["agente"],
                "origem": s["origem"],
                "resumo": s["resumo"],
                "tarefa": s["tarefa"],
            })

    # quadro e diário (sanitizados, curtos)
    if tarefas is None:
        # tenta multiagente/ ao lado de estado/, ou estado não tem o quadro
        cand = estado.parent / "multiagente" / "tarefas.json"
        tarefas = _load(cand, {}) or {}
    if isinstance(tarefas, dict):
        tlist = tarefas.get("tarefas") or []
    elif isinstance(tarefas, list):
        tlist = tarefas
    else:
        tlist = []
    abertas, andamento, titulos = 0, 0, []
    for t in tlist:
        if not isinstance(t, dict):
            continue
        stt = t.get("estado") or ""
        titulo = _texto(t.get("titulo"))
        if BLOQ.search(titulo) or PATH_PRIV.search(titulo) or SEGREDO.search(titulo):
            continue
        if stt in ("aberta",):
            abertas += 1
        elif stt in ("em_andamento", "em andamento"):
            andamento += 1
        if stt not in ("concluida", "cancelada") and len(titulos) < 5:
            titulos.append({
                "id": _texto(t.get("id"))[:8],
                "estado": stt[:20],
                "titulo": titulo[:80],
            })

    if diario is None:
        cand = estado.parent / "multiagente" / "log.jsonl"
        diario = []
        if cand.is_file():
            for ln in cand.read_text(encoding="utf-8").splitlines()[-80:]:
                try:
                    diario.append(json.loads(ln))
                except Exception:
                    pass
    notas = []
    for e in reversed(diario or []):
        if not isinstance(e, dict):
            continue
        resumo = _texto(e.get("resumo"))
        blob = resumo + " " + _texto(e.get("tipo")) + " " + _texto(e.get("agente"))
        if BLOQ.search(blob) or PATH_PRIV.search(blob) or SEGREDO.search(blob) or MEDIA.search(blob):
            continue
        if REPO_PRIVADO.search(blob):
            continue
        if not resumo:
            continue
        notas.append({
            "quando": _texto(e.get("quando"))[:25],
            "agente": _texto(e.get("agente"))[:16],
            "tipo": _texto(e.get("tipo"))[:16],
            "resumo": resumo[:160],
            "tarefa": _texto(e.get("tarefa"))[:8] or None,
        })
        if len(notas) >= 5:
            break

    loop_ok = bool((st_box.get("loop") or {}).get("rodando"))
    retrato = {
        "fonte_unica": {
            "repo": "Vitorgames23/fabrica-pixel-prosa-central",
            "agenda": "estado/agenda.json",
            "tarefas": "multiagente/tarefas.json",
            "diario": "multiagente/log.jsonl",
            "publicacao": "canal-dia (box + GitHub) + estado/publicados.json",
        },
        "hoje": hoje_s,
        "atualizado": agora(),
        "quadro": {"abertas": abertas, "em_andamento": andamento, "amostra": titulos},
        "diario": notas,
        "ativo_consulta": {"flags": ativo_flags, "a_partir_de": ativo_desde},
        "fabricas": [
            {
                "id": "original",
                "nome": "Fábrica original (Grok / box)",
                "papel": "mantém a produção e a publicação originais",
                "publica": True,
                "loops": {"producao": loop_ok},
                "canais": canais_orig,
            },
            {
                "id": "chatgpt-auxiliar",
                "nome": "Cloud-studio (ChatGPT)",
                "papel": "revisão privada por padrão; publicação pública só após aprovação de cada vídeo, sem publicação automática",
                "publica": False,
                "publicacao_manual": True,
                "repo_auxiliar": "pixel-prosa-producao-privada (só no lado do ChatGPT; nada dele entra aqui)",
                "handoffs_hoje": aux,
                "resumo": (
                    f"{len(aux)} handoff(s) sanitizado(s) hoje"
                    if aux else "sem handoff de revisão/teste hoje"
                ),
            },
        ],
    }
    err = _scan(json.dumps(retrato, ensure_ascii=False))
    if err:
        # não derruba o painel: devolve versão mínima sem diário/quadro/handoffs
        return {
            "fonte_unica": retrato["fonte_unica"],
            "hoje": hoje_s,
            "atualizado": agora(),
            "quadro": {"abertas": 0, "em_andamento": 0, "amostra": []},
            "diario": [],
            "ativo_consulta": {"flags": ativo_flags, "a_partir_de": ativo_desde},
            "fabricas": [
                {
                    "id": "original",
                    "nome": "Fábrica original (Grok / box)",
                    "papel": "mantém a produção e a publicação originais",
                    "publica": True,
                    "loops": {"producao": loop_ok},
                    "canais": [
                        {k: c[k] for k in ("canal", "nome", "horario", "executor", "executor_nome",
                                           "estado", "codigo", "github_ativo_nesta_data")}
                        for c in canais_orig
                    ],
                },
                {
                    "id": "chatgpt-auxiliar",
                    "nome": "Cloud-studio (ChatGPT)",
                    "papel": "revisão privada por padrão; publicação pública só após aprovação de cada vídeo, sem publicação automática",
                    "publica": False,
                    "publicacao_manual": True,
                    "repo_auxiliar": "auxiliar privado (conteúdo não entra no repo público)",
                    "handoffs_hoje": [],
                    "resumo": "retrato reduzido (filtro de conteúdo)",
                },
            ],
            "aviso": "retrato reduzido pelo filtro público",
        }
    return retrato


def aplicar_acao_handoff(d: dict, store: Path, ec_por_canal: dict | None = None,
                         dry_run: bool = False, agente_caixa: str | None = None) -> dict:
    """Ponto de entrada da caixa-de-entrada (acao=handoff)."""
    ag = (agente_caixa or d.get("agente") or "").strip().lower()
    if ag not in AGENTES_CAIXA:
        raise ValueError("pelo repo só entram handoffs de chatgpt ou vitor")
    payload = d.get("handoff") if isinstance(d.get("handoff"), dict) else d
    if isinstance(d.get("handoff"), dict) and "agente" not in payload:
        payload = {**payload, "agente": ag}
    elif d.get("acao") == "handoff" and "agente" not in payload:
        payload = {**payload, "agente": ag}
    ok, erros, s = validar_handoff(payload)
    if not ok or s is None:
        raise ValueError("handoff recusado: " + "; ".join(erros))
    if s["agente"] not in AGENTES_CAIXA:
        raise ValueError("pelo repo só entram handoffs de chatgpt ou vitor")
    ec = None
    if ec_por_canal and s["canal"] in ec_por_canal:
        ec = ec_por_canal[s["canal"]]
    elif s.get("canal_dia") and "codigo" in s["canal_dia"]:
        ec = s["canal_dia"]["codigo"]
    return registrar(s, store, ec=ec, dry_run=dry_run)
