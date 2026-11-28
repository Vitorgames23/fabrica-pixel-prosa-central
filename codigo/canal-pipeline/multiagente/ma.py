#!/usr/bin/env python3
"""Camada MULTIAGENTE da fábrica do Pixel Prosa (28/11/2026).

Grok (bot no box), ChatGPT (remoto: GitHub ou MCP) e Ollama (IA local) usam o MESMO quadro de tarefas,
o MESMO diário de operações (append-only), a MESMA memória operacional e o MESMO changelog.
Não substitui nada da fábrica: só lê o estado dela (canal-dia, loop, status.json) e grava em multiagente/dados/.

Regras duras: nunca apagar (só acrescentar / marcar estado); nunca gravar segredos (filtro de redação);
publicação continua SÓ com o pipeline existente (canal-dia é a trava de publicação).
Somente biblioteca padrão do Python (roda em qualquer venv).
"""
from __future__ import annotations
import fcntl, json, os, re, secrets, subprocess, time
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path("/home/box/tools/canal-pipeline")
MA = ROOT / "multiagente"
DADOS = Path(os.environ.get("MA_DADOS", str(MA / "dados")))
TAREFAS = DADOS / "tarefas.json"
LOG = DADOS / "log.jsonl"
MEMORIA = DADOS / "memoria.md"
CHANGELOG = DADOS / "CHANGELOG.md"
TRAVA = DADOS / ".trava"
CANAL_AUTO = Path("/workspace/entrega/canal-auto")
CANAL_DIA = ROOT / "bin/canal-dia"
AGENTES = {"grok", "chatgpt", "ollama", "vitor", "sistema"}
TIPOS_TAREFA = {"pesquisa", "roteiro", "producao", "edicao", "narracao", "thumb", "analise", "dev", "bug",
                "revisao", "publicacao", "teste", "outro"}
TIPOS_LOG = {"erro", "solucao", "teste", "melhoria", "decisao", "nota", "tarefa"}
ESTADOS = {"aberta", "em_andamento", "concluida", "bloqueada", "cancelada"}
TRAVA_HORAS_PADRAO = 4
TZ = "America/Sao_Paulo"
os.environ.setdefault("TZ", TZ)
try:
    time.tzset()
except Exception:
    pass

# --- redação de segredos (aplicada a TUDO que entra nos dados compartilhados) ---
_SEGREDO = [
    (re.compile(r"ya29\.[A-Za-z0-9._\-]+"), "[REDIGIDO:google-access-token]"),
    (re.compile(r"1//[A-Za-z0-9._\-]{20,}"), "[REDIGIDO:google-refresh-token]"),
    (re.compile(r"\bgh[opsur]_[A-Za-z0-9]{20,}\b"), "[REDIGIDO:github-token]"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "[REDIGIDO:github-token]"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}\b"), "[REDIGIDO:api-key]"),
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}\b"), "[REDIGIDO:google-api-key]"),
    (re.compile(r"GOCSPX-[A-Za-z0-9_\-]{10,}"), "[REDIGIDO:client-secret]"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-]{16,}"), r"\1[REDIGIDO]"),
    (re.compile(r'(?i)("?(?:refresh_token|access_token|client_secret|password|senha|token|api[_-]?key|cookie)"?\s*[:=]\s*)"?[^\s",}]{8,}"?'),
     r"\1[REDIGIDO]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"), "[REDIGIDO:chave-privada]"),
]


def redigir(txt):
    if txt is None:
        return None
    if not isinstance(txt, str):
        txt = str(txt)
    for rx, rep in _SEGREDO:
        txt = rx.sub(rep, txt)
    return txt


# 28/11/2026: o repositório GitHub é PÚBLICO. Vídeos de temas bloqueados (Roblox, GTA 6) que ficaram privados
# não podem aparecer no que é exportado (estado/, painel). Sem IDs aqui: filtra pelo tema.
_BLOQ_PUBLICO = re.compile(
    r"(?i)\broblox\b|\bgta[\s_-]*(6|vi)\b|grand\s+theft\s+auto[\s:_-]*(6|vi)\b")


def tema_bloqueado_publico(txt):
    return bool(_BLOQ_PUBLICO.search(txt or ""))


def limpar_estado_publico(nome, txt):
    """Tira do estado exportado ao repositório público as entradas de vídeo de tema bloqueado."""
    import json as _json
    if not isinstance(txt, str):
        return txt
    if nome.endswith(".json"):
        try:
            d = _json.loads(txt)
        except Exception:
            return txt
        if isinstance(d, dict) and isinstance(d.get("videos"), list):
            ant = len(d["videos"])
            d["videos"] = [v for v in d["videos"] if not tema_bloqueado_publico(_json.dumps(v, ensure_ascii=False))]
            if len(d["videos"]) != ant:
                return _json.dumps(d, ensure_ascii=False, indent=1) + "\n"
        return txt
    txt = re.sub(r"\(\s*[A-Za-z0-9_-]{11}\s+GTA 6,\s*[A-Za-z0-9_-]{11}\s+Roblox\s*\)", "(GTA 6 e Roblox)", txt)
    saida = []
    for l in txt.splitlines():
        if tema_bloqueado_publico(l) and (l.lstrip().startswith("|") or re.search(r"videoId=|shorts/|watch\?v=", l)):
            continue
        saida.append(l)
    return "\n".join(saida) + ("\n" if txt.endswith("\n") else "")


def agora():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _agente(a):
    a = (a or "").strip().lower()
    if a not in AGENTES:
        raise ValueError(f"agente inválido '{a}' (use: {', '.join(sorted(AGENTES))})")
    return a


@contextmanager
def trava():
    DADOS.mkdir(parents=True, exist_ok=True)
    with open(TRAVA, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _ler_tarefas():
    if not TAREFAS.exists():
        return {"versao": 1, "proximo": 1, "tarefas": []}
    return json.loads(TAREFAS.read_text(encoding="utf-8"))


def _gravar_tarefas(d):
    tmp = TAREFAS.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, TAREFAS)


def _norm(s):
    return re.sub(r"\W+", " ", (s or "").lower()).strip()


def _log_bruto(entrada):
    DADOS.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entrada, ensure_ascii=False) + "\n")


def registrar(agente, tipo, resumo, detalhes="", tarefa=None, arquivos=None, _travado=False):
    """Acrescenta uma entrada ao diário (append-only). Devolve a entrada."""
    agente = _agente(agente)
    if tipo not in TIPOS_LOG:
        raise ValueError(f"tipo de log inválido '{tipo}' (use: {', '.join(sorted(TIPOS_LOG))})")
    if not (resumo or "").strip():
        raise ValueError("resumo vazio")
    e = {"id": f"L-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{agente}-{secrets.token_hex(3)}", "quando": agora(),
         "agente": agente, "tipo": tipo, "resumo": redigir(resumo.strip())[:500],
         "detalhes": redigir(detalhes or "")[:8000], "tarefa": tarefa, "arquivos": [redigir(x) for x in (arquivos or [])]}
    if _travado:
        _log_bruto(e)
    else:
        with trava():
            _log_bruto(e)
    return e


def ler_log(n=30, agente=None, tipo=None, tarefa=None):
    if not LOG.exists():
        return []
    out = []
    for ln in LOG.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(ln)
        except Exception:
            continue
        if agente and e.get("agente") != agente:
            continue
        if tipo and e.get("tipo") != tipo:
            continue
        if tarefa and e.get("tarefa") != tarefa:
            continue
        out.append(e)
    return out[-int(n):]


# --- trava de publicação = canal-dia (fonte única da verdade da fábrica) ---
ESTADO_DIA = {0: "FEITO (público)", 1: "PENDENTE", 3: "PRONTO (falta enviar)", 4: "ENVIADO PRIVADO (falta Público)"}


def estado_dia(canal="pixel", data=None):
    data = data or datetime.now().strftime("%Y-%m-%d")
    try:
        r = subprocess.run([str(CANAL_DIA), "estado", "--canal", canal, "--data", data], capture_output=True, text=True, timeout=60)
        return {"canal": canal, "data": data, "codigo": r.returncode, "estado": ESTADO_DIA.get(r.returncode, f"desconhecido({r.returncode})"),
                "mensagem": redigir((r.stdout or r.stderr).strip())[:600]}
    except Exception as ex:
        return {"canal": canal, "data": data, "codigo": -1, "estado": "erro", "mensagem": str(ex)[:300]}


def checar_trava_publicacao(canal, data, agente):
    """Só o Grok (que tem o Studio) pega tarefa de publicação, e só se o dia NÃO saiu/enviado."""
    if agente != "grok":
        return False, "publicação é só do pipeline + Grok (Studio). ChatGPT/Ollama não publicam nem enviam."
    if not canal or not data:
        return False, "tarefa de publicação precisa de canal e data_alvo"
    e = estado_dia(canal, data)
    if e["codigo"] in (0,):
        return False, f"trava: {canal} {data} já está {e['estado']} — não publicar de novo"
    if e["codigo"] == -1:
        return False, "não consegui ler o canal-dia — por segurança, não libero"
    return True, e["estado"]


# --- tarefas ---
def listar_tarefas(estado=None, dono=None, para=None, incluir_fechadas=False):
    d = _ler_tarefas()
    out = []
    for t in d["tarefas"]:
        if estado and t["estado"] != estado:
            continue
        if not estado and not incluir_fechadas and t["estado"] in ("concluida", "cancelada"):
            continue
        if dono and t.get("dono") != dono:
            continue
        if para and t.get("para") not in (para, None, ""):
            continue
        out.append(t)
    return out


def ver_tarefa(tid):
    for t in _ler_tarefas()["tarefas"]:
        if t["id"] == tid:
            return t
    raise KeyError(f"tarefa {tid} não existe")


def _hist(t, agente, acao, nota=""):
    t.setdefault("historico", []).append({"quando": agora(), "agente": agente, "acao": acao, "nota": redigir(nota)[:500]})
    t["atualizado_em"] = agora()


def adicionar_tarefa(agente, titulo, descricao="", tipo="outro", prioridade=3, canal=None, data_alvo=None, para=None, forcar=False):
    agente = _agente(agente)
    if tipo not in TIPOS_TAREFA:
        raise ValueError(f"tipo inválido '{tipo}' (use: {', '.join(sorted(TIPOS_TAREFA))})")
    if para:
        _agente(para)
    titulo = redigir((titulo or "").strip())
    if not titulo:
        raise ValueError("título vazio")
    with trava():
        d = _ler_tarefas()
        if not forcar:
            for t in d["tarefas"]:
                if t["estado"] not in ("concluida", "cancelada") and _norm(t["titulo"]) == _norm(titulo) \
                        and t.get("canal") == canal and t.get("data_alvo") == data_alvo:
                    raise ValueError(f"tarefa duplicada: já existe {t['id']} ({t['estado']}) com o mesmo título/canal/data")
            if tipo == "publicacao":
                for t in d["tarefas"]:
                    if t["tipo"] == "publicacao" and t.get("canal") == canal and t.get("data_alvo") == data_alvo \
                            and t["estado"] not in ("cancelada",):
                        raise ValueError(f"já existe tarefa de publicação {t['id']} para {canal} {data_alvo}")
        tid = f"T-{d['proximo']:04d}"
        d["proximo"] += 1
        t = {"id": tid, "titulo": titulo, "descricao": redigir(descricao or "")[:6000], "tipo": tipo,
             "prioridade": int(prioridade), "canal": canal, "data_alvo": data_alvo, "para": para,
             "criado_por": agente, "criado_em": agora(), "estado": "aberta", "dono": None, "trava_ate": None,
             "resultado": None, "historico": []}
        _hist(t, agente, "criou")
        d["tarefas"].append(t)
        _gravar_tarefas(d)
        registrar(agente, "tarefa", f"criou {tid}: {titulo}", tarefa=tid, _travado=True)
    return t


def pegar_tarefa(agente, tid, horas=TRAVA_HORAS_PADRAO):
    agente = _agente(agente)
    with trava():
        d = _ler_tarefas()
        t = next((x for x in d["tarefas"] if x["id"] == tid), None)
        if not t:
            raise KeyError(f"tarefa {tid} não existe")
        agora_dt = datetime.now().astimezone()
        if t["estado"] == "em_andamento" and t.get("dono") != agente:
            ate = datetime.fromisoformat(t["trava_ate"]) if t.get("trava_ate") else agora_dt
            if ate > agora_dt:
                raise ValueError(f"{tid} já está com {t['dono']} até {t['trava_ate']}")
        elif t["estado"] not in ("aberta", "em_andamento", "bloqueada"):
            raise ValueError(f"{tid} está {t['estado']} — não dá para pegar")
        if t.get("para") and t["para"] != agente:
            raise ValueError(f"{tid} é para {t['para']}")
        if t["tipo"] == "publicacao":
            ok, msg = checar_trava_publicacao(t.get("canal"), t.get("data_alvo"), agente)
            if not ok:
                raise ValueError(msg)
        acao = "renovou" if (t["estado"] == "em_andamento" and t.get("dono") == agente) else "pegou"
        t["estado"], t["dono"] = "em_andamento", agente
        t["trava_ate"] = (agora_dt + timedelta(hours=float(horas))).isoformat(timespec="seconds")
        _hist(t, agente, acao, f"trava até {t['trava_ate']}")
        _gravar_tarefas(d)
        registrar(agente, "tarefa", f"{acao} {tid}", tarefa=tid, _travado=True)
    return t


def _mudar(agente, tid, novo, nota="", resultado=None, exigir_dono=True):
    agente = _agente(agente)
    with trava():
        d = _ler_tarefas()
        t = next((x for x in d["tarefas"] if x["id"] == tid), None)
        if not t:
            raise KeyError(f"tarefa {tid} não existe")
        if exigir_dono and t.get("dono") not in (agente, None) and agente != "vitor":
            raise ValueError(f"{tid} é de {t['dono']}; só o dono (ou o Vitor) muda")
        if t["estado"] in ("concluida", "cancelada") and novo != "aberta":
            raise ValueError(f"{tid} já está {t['estado']}")
        t["estado"] = novo
        if novo in ("aberta",):
            t["dono"], t["trava_ate"] = None, None
        if novo in ("concluida", "cancelada", "bloqueada"):
            t["trava_ate"] = None
        if resultado is not None:
            t["resultado"] = redigir(resultado)[:8000]
        _hist(t, agente, novo, nota)
        _gravar_tarefas(d)
        registrar(agente, "tarefa", f"{tid} -> {novo}" + (f": {nota}" if nota else ""), detalhes=resultado or "", tarefa=tid, _travado=True)
    return t


def concluir_tarefa(agente, tid, resultado, nota=""):
    return _mudar(agente, tid, "concluida", nota, resultado)


def liberar_tarefa(agente, tid, nota=""):
    return _mudar(agente, tid, "aberta", nota)


def bloquear_tarefa(agente, tid, nota):
    return _mudar(agente, tid, "bloqueada", nota)


def comentar_tarefa(agente, tid, nota):
    agente = _agente(agente)
    with trava():
        d = _ler_tarefas()
        t = next((x for x in d["tarefas"] if x["id"] == tid), None)
        if not t:
            raise KeyError(f"tarefa {tid} não existe")
        _hist(t, agente, "comentou", nota)
        _gravar_tarefas(d)
        registrar(agente, "nota", f"comentário em {tid}", detalhes=nota, tarefa=tid, _travado=True)
    return t


# --- memória e changelog (só acrescentam) ---
def lembrar(agente, texto, secao="Aprendizados"):
    agente = _agente(agente)
    with trava():
        if not MEMORIA.exists():
            MEMORIA.write_text("# Memória operacional compartilhada (Grok + ChatGPT + Ollama)\n\n", encoding="utf-8")
        with open(MEMORIA, "a", encoding="utf-8") as f:
            f.write(f"- [{agora()}] ({agente}) [{redigir(secao)[:40]}] {redigir(texto).strip()[:2000]}\n")
        registrar(agente, "nota", "memória: " + redigir(texto).strip()[:200], _travado=True)


def changelog(agente, texto):
    agente = _agente(agente)
    with trava():
        if not CHANGELOG.exists():
            CHANGELOG.write_text("# Changelog da fábrica (multiagente)\n\nMais novo embaixo. Só acrescentar.\n\n", encoding="utf-8")
        with open(CHANGELOG, "a", encoding="utf-8") as f:
            f.write(f"- {agora()} — **{agente}** — {redigir(texto).strip()[:2000]}\n")
        registrar(agente, "melhoria", "changelog: " + redigir(texto).strip()[:200], _travado=True)


# --- status da fábrica (somente leitura) ---
def status_fabrica(data=None):
    data = data or datetime.now().strftime("%Y-%m-%d")
    pidf = CANAL_AUTO / "autonomo/loop.pid"
    pid = pidf.read_text().strip() if pidf.exists() else ""
    vivo = bool(pid) and Path(f"/proc/{pid}").exists()
    try:
        ol = subprocess.run(["curl", "-s", "-m", "3", "http://127.0.0.1:11434/api/version"], capture_output=True, text=True).stdout.strip()
    except Exception:
        ol = ""
    try:
        st = os.statvfs("/workspace")
        livre = round(st.f_bavail * st.f_frsize / 1e9, 1)
    except Exception:
        livre = None
    loop = (CANAL_AUTO / "autonomo/loop.log")
    ult = loop.read_text(encoding="utf-8", errors="replace").splitlines()[-8:] if loop.exists() else []
    abertas = listar_tarefas()
    return {"quando": agora(), "data": data, "loop": {"pid": pid, "rodando": vivo, "ultimas_linhas": [redigir(x) for x in ult]},
            "desligado": (CANAL_AUTO / "autonomo/DESLIGADO").exists(),
            "canais": [estado_dia(c, data) for c in ("pixel", "anime", "manga")],
            "ollama": ol or "desligado", "disco_livre_gb": livre,
            "tarefas_abertas": len(abertas), "tarefas_em_andamento": sum(1 for t in abertas if t["estado"] == "em_andamento")}
