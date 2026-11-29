# -*- coding: utf-8 -*-
"""SUPER-FÁBRICA (NB-15, 29/11/2026) — biblioteca do orquestrador único.

Junta, sem duplicar lógica, o que já existe:
  box (canal-dia, canal-trava, fabrica-canal, rodar-gameplay, fabrica-autonoma, loops)  +  GitHub (repo central:
  ATIVO.json, handoff, painel único fabrica-painel)  +  ChatGPT (caixa-de-entrada do repo)  +  Ollama (pixel-prosa).
Fonte única de verdade: super/super.json (o que é o quê e onde) + regras.json (regras do Vitor, intocadas) +
super/parametros.json (só o que o auto-aprimoramento pode mexer, dentro de LIMITES).
Nada aqui publica, envia, apaga arquivo, lê token ou mexe em ATIVO.json/ruleset."""
from __future__ import annotations
import json, os, re, subprocess, time
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path("/home/box/tools/canal-pipeline")
SUPER = ROOT / "super"
CONF = SUPER / "super.json"
PAR = Path(os.environ.get("SUPER_PARAMETROS", str(SUPER / "parametros.json")))
SAIDA_SUPER = Path(os.environ.get("SUPER_SAIDA", "/workspace/entrega/canal-auto/super-fabrica"))
DIARIO = SAIDA_SUPER / "diario.md"
CANAIS = ("pixel", "anime", "manga")
SAIDA = {"pixel": "/workspace/entrega/canal-auto", "anime": "/workspace/entrega/canal-anime", "manga": "/workspace/entrega/canal-manga"}
LIMITE_SHORT = 178          # Shorts aceitam até 3 min; 2 s de folga
PRODUCAO = re.compile(r"canal-pipeline/rodar\.sh|canal-pipeline/etapas/|gameplay/(gravar|rodar-gameplay|jogos/.*/produzir)|bin/fabrica-canal|bin/fabrica-autonoma(\s|$)")


def jl(p, d=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return d


def jw(p, d):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_suffix(p.suffix + ".tmp"); t.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8"); os.replace(t, p)


def conf():
    return jl(CONF, {}) or {}


def agora():
    return datetime.now().astimezone()


# ------------------------------------------------------------------ formato do dia (flag com data de início)
def formato(canal: str, data: str | None = None) -> str:
    """'resumo' se o formato resumo+análise vale para o canal nesse dia; senão 'classico'. Na dúvida: 'classico'."""
    try:
        c = (conf().get("formato_resumo") or {}).get("canais", {}).get(canal) or {}
        if not c.get("ativo") or not c.get("a_partir_de"):
            return "classico"
        d = data or date.today().isoformat()
        return "resumo" if d >= c["a_partir_de"] else "classico"
    except Exception:
        return "classico"


def limite_duracao(canal: str) -> float:
    """teto do vídeo = o MENOR entre 178 s (Short) e o máximo do perfil do canal (o mesmo que o canal-pacote valida)."""
    try:
        import sys as _s
        _s.path.insert(0, str(ROOT / "etapas"))
        from perfil import carregar
        pf = carregar(canal); n = float(pf.get("dur_max") or pf.get("n") or LIMITE_SHORT)
        return min(float(LIMITE_SHORT), n - 1.0)
    except Exception:
        return float(LIMITE_SHORT)


# ------------------------------------------------------------------ parâmetros ajustáveis (com limites)
def parametros(canal: str, data: str | None = None) -> dict:
    """Resolve ajustes pela data editorial; desfaz no retrato os ainda não vigentes."""
    alvo = date.fromisoformat(data) if data else agora().date()
    d = jl(PAR, {}) or {}
    valores = dict((d.get("valores") or {}).get(canal) or {})
    for item in reversed(d.get("historico") or []):
        if item.get("canal") != canal or not item.get("vale_a_partir_de"):
            continue
        if date.fromisoformat(item["vale_a_partir_de"]) <= alvo:
            continue
        for mudanca in reversed(item.get("mudancas") or []):
            chave = mudanca.get("chave")
            if chave in valores and "de" in mudanca and valores[chave] == mudanca.get("para"):
                valores[chave] = mudanca["de"]
    return valores


def dentro_dos_limites(chave, valor, limites) -> bool:
    lim = limites.get(chave)
    if lim is None:
        return False                      # parâmetro desconhecido: nunca aplica
    if isinstance(lim, list) and lim and isinstance(lim[0], str):
        return valor in lim
    try:
        return float(lim[0]) <= float(valor) <= float(lim[1])
    except Exception:
        return False


# ------------------------------------------------------------------ janelas protegidas / produção ocupada
def janela_protegida(t: datetime | None = None) -> str | None:
    t = t or agora()
    hm = t.strftime("%H:%M")
    for a, b in conf().get("janelas_protegidas_brt") or []:
        if a <= hm < b:
            return f"{a}-{b}"
    return None


def producao_ocupada() -> bool:
    r = subprocess.run(["ps", "-eo", "args="], capture_output=True, text=True)
    me = str(os.getpid())
    return any(PRODUCAO.search(l) for l in (r.stdout or "").splitlines() if "super/" not in l)


def esperar_livre(etapa: str, log=print, max_s: int = 4 * 3600, janelas: bool = False):
    """modo TESTE: não disputa CPU/Ollama com a produção real (e, se janelas=True, também não roda nas janelas)."""
    t0 = time.time(); avisou = False
    while time.time() - t0 < max_s:
        j = janela_protegida() if janelas else None; o = producao_ocupada()
        if not j and not o:
            return True
        if not avisou:
            log(f"pausa antes de '{etapa}': {'janela protegida ' + j if j else 'produção real rodando'} — espero")
            avisou = True
        time.sleep(30)
    return False


# ------------------------------------------------------------------ diário
def diario(msg: str):
    DIARIO.parent.mkdir(parents=True, exist_ok=True)
    novo = not DIARIO.is_file()
    with open(DIARIO, "a", encoding="utf-8") as f:
        if novo:
            f.write("# Diário da super-fábrica\n\nTudo que o orquestrador e o auto-aprimoramento fizeram (horário de Brasília).\n\n")
        f.write(f"- {agora().strftime('%Y-%m-%d %H:%M')} — {msg}\n")


# ------------------------------------------------------------------ status único
def estado_dia(canal: str, data: str) -> int:
    r = subprocess.run([str(ROOT / "bin/canal-dia"), "estado", "--canal", canal, "--data", data], capture_output=True, text=True)
    return r.returncode


def status(data: str | None = None) -> dict:
    data = data or date.today().isoformat()
    leg = {0: "FEITO", 1: "PENDENTE", 3: "PRONTO", 4: "PRIVADO", 5: "GITHUB"}
    clone = Path(conf().get("fonte_unica", {}).get("repo_clone", "/home/box/tools/fabrica-central-repo"))
    ativo = jl(clone / "estado/canal-dia/ATIVO.json", {}) or {}
    caixa = clone / "caixa-de-entrada/para-chatgpt"
    ollama = None
    try:
        import urllib.request
        with urllib.request.urlopen("http://127.0.0.1:11434/api/version", timeout=3) as r:
            ollama = json.loads(r.read().decode()).get("version")
    except Exception:
        pass
    canais = {}
    for c in CANAIS:
        ec = estado_dia(c, data)
        canais[c] = {"estado": leg.get(ec, f"exit {ec}"), "formato": formato(c, data), "github_ativo": bool(ativo.get(c)),
                     "parametros": parametros(c, data)}
    return {"data": data, "agora": agora().isoformat(timespec="seconds"), "janela_protegida": janela_protegida(),
            "producao_ocupada": producao_ocupada(), "canais": canais, "ollama": ollama or "desligado",
            "ativo_json": {k: ativo.get(k) for k in CANAIS}, "a_partir_de_github": ativo.get("a_partir_de"),
            "caixa_para_chatgpt": len(list(caixa.glob("*.md"))) if caixa.is_dir() else None,
            "loops": {"producao": _vivo("fabrica-autonoma-loop"), "sync": _vivo("sincronizar-github-loop")}}


def _vivo(nome):
    r = subprocess.run(["pgrep", "-f", nome], capture_output=True, text=True)
    return [int(x) for x in r.stdout.split()]
