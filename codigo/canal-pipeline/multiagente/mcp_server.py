#!/home/box/tools/multiagente-venv/bin/python
"""Servidor MCP da fábrica multiagente (Pixel Prosa) — 28/11/2026.

  mcp_server.py stdio                       # cliente local (agente = MA_AGENTE, padrão grok)
  mcp_server.py http [--host 127.0.0.1] [--port 8795]
      Streamable HTTP em http://HOST:PORT/mcp — exige "Authorization: Bearer <token>".
      Tokens por agente em /home/box/tools/multiagente-segredos/mcp_tokens.json (chmod 600, nunca impresso).
      O token define QUEM é o agente (o ChatGPT não consegue se passar pelo Grok).
      Por padrão só escuta em 127.0.0.1. Expor na internet SÓ com OK do Vitor (ver PARA-O-CHATGPT.md).

Ferramentas seguras: ler regras/documentos/agenda/histórico/código (com filtro de segredos), quadro de tarefas,
diário, memória, changelog, status, trava de publicação, dry-runs (envio, validação, bloqueio, teste de gameplay
isolado) e perguntar ao Ollama. NÃO existe ferramenta de upload/publicação, nem de ler tokens/cookies.
"""
from __future__ import annotations
import contextvars, hmac, json, os, re, subprocess, sys, time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import ma  # noqa: E402
from mcp.server.mcpserver import MCPServer  # noqa: E402

SEGREDOS = Path("/home/box/tools/multiagente-segredos/mcp_tokens.json")
JOBS = Path("/workspace/entrega/multiagente/jobs")
TESTES = Path("/workspace/entrega/multiagente/testes")
AGENTE = contextvars.ContextVar("agente", default=os.environ.get("MA_AGENTE", "grok"))
R = ma.ROOT

DOCS = {
    "regras": R / "REGRAS-VITOR.md",
    "regras_json": R / "regras.json",
    "protocolo": ma.MA / "PROTOCOLO.md",
    "leia_me_multiagente": ma.MA / "LEIA-ME.md",
    "para_o_chatgpt": ma.MA / "PARA-O-CHATGPT.md",
    "orquestra": R / "agentes/ORQUESTRA.md",
    "gameplay_leia_me": R / "gameplay/LEIA-ME.md",
    "autonomo_leia_me": ma.CANAL_AUTO / "autonomo/LEIA-ME.md",
    "manual_ia_local": R / "ia-local/MANUAL.md",
    "memoria": ma.MEMORIA,
    "changelog": ma.CHANGELOG,
    "fila_revisao": ma.CANAL_AUTO / "autonomo/fila-revisao.md",
    "historico": ma.CANAL_AUTO / "historico.md",
    "publicados": ma.CANAL_AUTO / "publicados.json",
    "agenda": ma.CANAL_AUTO / "agenda.json",
    "jogos": R / "gameplay/jogos.json",
    "teorias": R / "gameplay/teorias.json",
    "faisca_serie": ma.CANAL_AUTO / "faisca-serie/estado.json",
}
for _b in sorted((R / "agentes").glob("*.md")):
    DOCS.setdefault("briefing_" + _b.stem, _b)

LEITURA_OK = [R, ma.CANAL_AUTO, Path("/workspace/entrega/canal-anime"), Path("/workspace/entrega/canal-manga"),
              Path("/workspace/entrega/multiagente"), Path("/workspace/fabrica")]
NEGADO = re.compile(r"(?i)(token|secret|segredo|cookie|credential|credencia|senha|password|\.env\b|youtube-api|voz-vitor|"
                    r"faisca-pesca|godot/app_userdata|id_rsa|\.pem$|\.key$|client_secret|multiagente-segredos)")
TEXTO_EXT = {".md", ".txt", ".json", ".py", ".sh", ".js", ".html", ".css", ".log", ".srt", ".csv", ".yml", ".yaml", ""}
EXT_EXCLUIR = re.compile(r"\.bak-|\.anterior-|__pycache__")

mcp = MCPServer("fabrica-pixel-prosa", instructions=(
    "Fábrica de vídeos do Pixel Prosa (Vitor). Agentes: grok (box), chatgpt (remoto), ollama (local). "
    "Antes de trabalhar: ler_regras, status_fabrica, listar_tarefas. Pegue a tarefa (pegar_tarefa) antes de fazer, "
    "registre o que fez (registrar_log) e conclua (concluir_tarefa). Nunca publique: o envio/publicação é só do pipeline "
    "+ Grok, travado pelo canal-dia. Nunca peça/mostre segredos. Regras duras em ler_regras."))


def _ag():
    return AGENTE.get()


def _txt(p: Path, limite=200_000):
    if not p.exists():
        return f"(não existe: {p})"
    return ma.redigir(p.read_text(encoding="utf-8", errors="replace")[:limite])


def _caminho_ok(caminho: str) -> Path:
    p = Path(caminho).expanduser()
    if not p.is_absolute():
        p = R / p
    p = p.resolve()
    if NEGADO.search(str(p)):
        raise ValueError("caminho bloqueado (segredos, voz do Vitor ou Faísca)")
    if not any(p == b or b in p.parents for b in LEITURA_OK):
        raise ValueError("fora das pastas liberadas: " + ", ".join(map(str, LEITURA_OK)))
    return p


# ---------------- leitura ----------------
@mcp.tool()
def quem_sou_eu() -> dict:
    """Mostra qual agente esta conexão representa (definido pelo token) e as regras de convivência."""
    return {"agente": _ag(), "agentes": sorted(ma.AGENTES), "protocolo": "ler_documento('protocolo')"}


@mcp.tool()
def ler_regras() -> str:
    """Regras do Vitor (REGRAS-VITOR.md + regras.json). Leia antes de qualquer trabalho."""
    return _txt(DOCS["regras"]) + "\n\n--- regras.json ---\n" + _txt(DOCS["regras_json"])


@mcp.tool()
def listar_documentos() -> list[str]:
    """Nomes de documentos que ler_documento aceita."""
    return sorted(DOCS)


@mcp.tool()
def ler_documento(nome: str) -> str:
    """Lê um documento da fábrica pelo nome (veja listar_documentos)."""
    if nome not in DOCS:
        raise ValueError("documento desconhecido; use listar_documentos")
    return _txt(DOCS[nome])


@mcp.tool()
def listar_arquivos(pasta: str = "") -> list[str]:
    """Lista arquivos de código/config da fábrica (relativo a canal-pipeline, ou absoluto dentro das pastas liberadas).
    Esconde backups .bak, segredos e mídia."""
    base = _caminho_ok(pasta or str(R))
    out = []
    for p in sorted(base.rglob("*") if base.is_dir() else [base]):
        if len(out) >= 500:
            out.append("... (cortado em 500)"); break
        s = str(p)
        if p.is_file() and not EXT_EXCLUIR.search(s) and not NEGADO.search(s) and "/jogo/" not in s and p.suffix.lower() in TEXTO_EXT:
            out.append(s)
    return out


@mcp.tool()
def ler_arquivo(caminho: str, inicio: int = 1, linhas: int = 400) -> str:
    """Lê um arquivo de texto da fábrica (código, json, md, log), com segredos redigidos. Pastas liberadas:
    canal-pipeline, /workspace/entrega/canal-auto|canal-anime|canal-manga|multiagente, /workspace/fabrica."""
    p = _caminho_ok(caminho)
    if not p.is_file():
        raise ValueError("não é arquivo")
    if p.suffix.lower() not in TEXTO_EXT:
        raise ValueError("só arquivos de texto")
    ls = p.read_text(encoding="utf-8", errors="replace").splitlines()
    i = max(1, int(inicio)); f = min(len(ls), i - 1 + min(int(linhas), 2000))
    return ma.redigir("\n".join(f"{n:5d}  {ls[n - 1]}" for n in range(i, f + 1))) + f"\n[{f}/{len(ls)} linhas]"


@mcp.tool()
def ler_agenda() -> str:
    """Agenda do Pixel Prosa (agenda.json: data, tipo gameplay|teoria|faisca, jogo/tema)."""
    return _txt(DOCS["agenda"])


@mcp.tool()
def ler_historico() -> str:
    """Histórico de vídeos: historico.md, fila de revisão da fábrica autônoma e publicados.json."""
    return "\n\n".join(f"--- {k} ---\n" + _txt(DOCS[k]) for k in ("historico", "fila_revisao", "publicados"))


@mcp.tool()
def status_fabrica(data: str = "") -> dict:
    """Estado atual: loop autônomo (rodando?), canal-dia dos 3 canais, Ollama, disco livre, tarefas."""
    return ma.status_fabrica(data or None)


@mcp.tool()
def log_do_dia(data: str = "", linhas: int = 80) -> str:
    """Últimas linhas do log da produção autônoma do dia (autonomo/<data>.log) + loop.log."""
    data = data or datetime.now().strftime("%Y-%m-%d")
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", data):
        raise ValueError("data AAAA-MM-DD")
    out = []
    for p in (ma.CANAL_AUTO / f"autonomo/{data}.log", ma.CANAL_AUTO / "autonomo/loop.log"):
        if p.exists():
            out.append(f"--- {p} ---\n" + "\n".join(_txt(p).splitlines()[-int(linhas):]))
        else:
            out.append(f"--- {p}: não existe ---")
    return "\n".join(out)


@mcp.tool()
def estado_publicacao(canal: str = "pixel", data: str = "") -> dict:
    """Trava de publicação (canal-dia): 0 FEITO, 1 PENDENTE, 3 PRONTO, 4 ENVIADO PRIVADO. Só o pipeline/Grok publicam."""
    if canal not in ("pixel", "anime", "manga"):
        raise ValueError("canal pixel|anime|manga")
    return ma.estado_dia(canal, data or None)


# ---------------- tarefas / diário / memória ----------------
@mcp.tool()
def listar_tarefas(estado: str = "", incluir_fechadas: bool = False) -> list[dict]:
    """Quadro de tarefas compartilhado. estado: aberta|em_andamento|concluida|bloqueada|cancelada (vazio = abertas+andamento+bloqueadas)."""
    return [{k: t.get(k) for k in ("id", "titulo", "tipo", "prioridade", "estado", "dono", "para", "trava_ate", "canal", "data_alvo", "criado_por")}
            for t in ma.listar_tarefas(estado or None, incluir_fechadas=incluir_fechadas)]


@mcp.tool()
def ver_tarefa(id: str) -> dict:
    """Tarefa completa, com descrição, resultado e histórico."""
    return ma.ver_tarefa(id)


@mcp.tool()
def criar_tarefa(titulo: str, descricao: str = "", tipo: str = "outro", prioridade: int = 3, canal: str = "",
                 data_alvo: str = "", para: str = "") -> dict:
    """Cria tarefa (recusa duplicada). tipo: pesquisa|roteiro|producao|edicao|narracao|thumb|analise|dev|bug|revisao|publicacao|teste|outro.
    para: agente sugerido (grok|chatgpt|ollama|vitor) ou vazio."""
    return ma.adicionar_tarefa(_ag(), titulo, descricao, tipo, prioridade, canal or None, data_alvo or None, para or None)


@mcp.tool()
def pegar_tarefa(id: str, horas: float = 4) -> dict:
    """Pega (claim) a tarefa com trava que expira em `horas`. Recusa se outro agente já pegou ou se é publicação."""
    return ma.pegar_tarefa(_ag(), id, horas)


@mcp.tool()
def concluir_tarefa(id: str, resultado: str, nota: str = "") -> dict:
    """Conclui uma tarefa sua, registrando o resultado (o que foi feito, arquivos, testes)."""
    return ma.concluir_tarefa(_ag(), id, resultado, nota)


@mcp.tool()
def liberar_tarefa(id: str, nota: str = "") -> dict:
    """Devolve a tarefa ao quadro (outro agente pode pegar)."""
    return ma.liberar_tarefa(_ag(), id, nota)


@mcp.tool()
def bloquear_tarefa(id: str, nota: str) -> dict:
    """Marca a tarefa como bloqueada, explicando o motivo (ex.: precisa do Vitor)."""
    return ma.bloquear_tarefa(_ag(), id, nota)


@mcp.tool()
def comentar_tarefa(id: str, nota: str) -> dict:
    """Acrescenta um comentário ao histórico da tarefa."""
    return ma.comentar_tarefa(_ag(), id, nota)


@mcp.tool()
def registrar_log(tipo: str, resumo: str, detalhes: str = "", tarefa: str = "") -> dict:
    """Diário de operações (append-only). tipo: erro|solucao|teste|melhoria|decisao|nota."""
    return ma.registrar(_ag(), tipo, resumo, detalhes, tarefa or None)


@mcp.tool()
def ler_diario(n: int = 30, agente: str = "", tipo: str = "", tarefa: str = "") -> list[dict]:
    """Últimas entradas do diário (filtros opcionais)."""
    return ma.ler_log(n, agente or None, tipo or None, tarefa or None)


@mcp.tool()
def lembrar(texto: str, secao: str = "Aprendizados") -> str:
    """Acrescenta um aprendizado à memória operacional compartilhada."""
    ma.lembrar(_ag(), texto, secao); return "ok"


@mcp.tool()
def registrar_changelog(texto: str) -> str:
    """Acrescenta uma linha ao changelog (o que mudou na fábrica)."""
    ma.changelog(_ag(), texto); return "ok"


# ---------------- dry-runs / testes (nunca enviam) ----------------
def _pasta_pacote(pasta):
    p = _caminho_ok(pasta)
    if not str(p).startswith("/workspace/entrega/canal-") or not (p / "publicar.json").is_file():
        raise ValueError("pasta de pacote inválida (precisa ter publicar.json, em /workspace/entrega/canal-*)")
    return p


@mcp.tool()
def dry_run_envio(pasta: str, perfil: str = "pixel") -> str:
    """yt-enviar --dry-run: confere bloqueio + validação + metadados de um pacote. NÃO envia nada."""
    p = _pasta_pacote(pasta)
    if perfil not in ("pixel", "anime", "manga"):
        raise ValueError("perfil")
    r = subprocess.run([str(R / "bin/yt-enviar"), str(p), "--perfil", perfil, "--dry-run"], capture_output=True, text=True, timeout=300)
    ma.registrar(_ag(), "teste", f"dry_run_envio {p.name} exit {r.returncode}", (r.stdout + r.stderr)[-3000:])
    return ma.redigir(f"exit {r.returncode}\n{r.stdout}{r.stderr}")[-12000:]


@mcp.tool()
def validar_pacote(pasta: str, canal: str = "pixel") -> str:
    """canal-pacote validar (somente leitura)."""
    p = _pasta_pacote(pasta)
    r = subprocess.run([str(R / "bin/canal-pacote"), "validar", str(p), "--canal", canal], capture_output=True, text=True, timeout=300)
    return ma.redigir(f"exit {r.returncode}\n{r.stdout}{r.stderr}")[-12000:]


@mcp.tool()
def checar_bloqueio(texto: str) -> str:
    """Confere um título/roteiro na lista de bloqueio (Roblox, GTA 6, Faísca, Free Fire). exit 1 = bloqueado."""
    r = subprocess.run([str(R / "bin/canal-bloqueio"), "texto", texto[:20000]], capture_output=True, text=True, timeout=60)
    return f"exit {r.returncode}\n{r.stdout}{r.stderr}"


def _ocupado():
    pat = r"canal-pipeline/rodar.sh|canal-pipeline/etapas/|gameplay/(gravar|rodar-gameplay|jogos/.*/produzir)"
    return subprocess.run(["pgrep", "-f", pat], capture_output=True).returncode == 0


@mcp.tool()
def teste_gameplay(jogo: str, segundos: int = 200) -> dict:
    """Roda um TESTE isolado de gameplay (GAMEPLAY_TESTE=1, saída em /workspace/entrega/multiagente/testes/):
    grava, produz e confere, SEM marcar o dia e SEM enviar. Recusa se a fábrica estiver ocupada ou se o vídeo de
    hoje ainda estiver pendente na janela de produção (13h–22h). Devolve um job; acompanhe com status_job."""
    jogos = json.loads((R / "gameplay/jogos.json").read_text(encoding="utf-8"))["jogos"]
    if jogo not in [g["id"] for g in jogos]:
        raise ValueError("jogo desconhecido: " + ", ".join(g["id"] for g in jogos))
    segundos = max(120, min(int(segundos), 620))
    if _ocupado():
        raise ValueError("fábrica ocupada agora (produção/teste rodando) — tente depois")
    h = datetime.now().hour
    e = ma.estado_dia("pixel")
    if 12 <= h <= 22 and e["codigo"] in (1, 3):
        raise ValueError(f"vídeo de hoje {e['estado']} na janela de produção — teste só depois que sair")
    if (os.statvfs("/workspace").f_bavail * os.statvfs("/workspace").f_frsize) < 4e9:
        raise ValueError("menos de 4 GB livres — não rodo teste")
    jid = f"J-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{jogo}"
    saida = TESTES / jid
    saida.mkdir(parents=True, exist_ok=True); JOBS.mkdir(parents=True, exist_ok=True)
    log = saida / "job.log"
    env = dict(os.environ, GAMEPLAY_TESTE="1", GAMEPLAY_SAIDA=str(saida), TZ=ma.TZ)
    env["PATH"] = "/home/box/tools/bin:/home/box/tools/canal-pipeline/bin:/usr/bin:/bin"
    pr = subprocess.Popen([str(R / "gameplay/rodar-gameplay"), "--jogo", jogo, "--dur", str(segundos)],
                          stdout=open(log, "w"), stderr=subprocess.STDOUT, env=env, start_new_session=True, cwd="/")
    info = {"id": jid, "pid": pr.pid, "jogo": jogo, "segundos": segundos, "saida": str(saida), "log": str(log),
            "inicio": ma.agora(), "agente": _ag()}
    (JOBS / f"{jid}.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    ma.registrar(_ag(), "teste", f"teste_gameplay {jogo} iniciado ({jid})", json.dumps(info, ensure_ascii=False))
    return info


@mcp.tool()
def status_job(id: str) -> dict:
    """Estado de um job de teste (rodando? últimas linhas do log)."""
    if not re.fullmatch(r"J-[\w-]+", id):
        raise ValueError("id")
    f = JOBS / f"{id}.json"
    if not f.exists():
        raise ValueError("job não existe")
    info = json.loads(f.read_text(encoding="utf-8"))
    info["rodando"] = Path(f"/proc/{info['pid']}").exists() and "rodar-gameplay" in Path(f"/proc/{info['pid']}/cmdline").read_text(errors="ignore") \
        if Path(f"/proc/{info['pid']}").exists() else False
    lg = Path(info["log"])
    info["ultimas_linhas"] = _txt(lg).splitlines()[-25:] if lg.exists() else []
    return info


# ---------------- Ollama ----------------
@mcp.tool()
def perguntar_ollama(pergunta: str) -> str:
    """Pergunta ao agente Ollama (IA local, modelo pixel-prosa, CPU — pode levar 1–3 min). A resposta vai ao diário."""
    import ollama_agente as oa
    r = oa.perguntar(pergunta[:4000])
    ma.registrar("ollama", "nota", f"respondeu a {_ag()}: {pergunta[:120]}", r)
    return r


# ---------------- HTTP com bearer ----------------
def _tokens():
    try:
        st = SEGREDOS.stat()
        if st.st_mode & 0o077:
            raise SystemExit(f"{SEGREDOS} precisa ser chmod 600")
        return json.loads(SEGREDOS.read_text())
    except FileNotFoundError:
        raise SystemExit(f"sem {SEGREDOS}: rode multiagente/gerar-token-mcp")


class Bearer:
    def __init__(self, app, tokens):
        self.app, self.tokens = app, {a: t.encode() for a, t in tokens.items() if a in ma.AGENTES and t}

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        auth = dict(scope.get("headers") or []).get(b"authorization", b"")
        agente = None
        if auth[:7].lower() == b"bearer ":
            tok = auth[7:].strip()
            for a, t in self.tokens.items():
                if hmac.compare_digest(tok, t):
                    agente = a
        if not agente:
            await send({"type": "http.response.start", "status": 401,
                        "headers": [(b"content-type", b"application/json"), (b"www-authenticate", b"Bearer")]})
            await send({"type": "http.response.body", "body": b'{"erro":"token ausente ou invalido"}'})
            return
        tk = AGENTE.set(agente)
        try:
            await self.app(scope, receive, send)
        finally:
            AGENTE.reset(tk)


def main():
    a = sys.argv[1:]
    modo = a[0] if a else "stdio"
    if modo == "stdio":
        mcp.run("stdio")
    elif modo == "http":
        import uvicorn
        from mcp.server.transport_security import TransportSecuritySettings
        host = a[a.index("--host") + 1] if "--host" in a else "127.0.0.1"
        port = int(a[a.index("--port") + 1]) if "--port" in a else 8795
        extra = [h for h in os.environ.get("MA_MCP_HOSTS_EXTRA", "").split(",") if h]  # ex.: fabrica.exemplo.com
        sec = TransportSecuritySettings(enable_dns_rebinding_protection=True,
                                        allowed_hosts=["127.0.0.1:*", "localhost:*", "[::1]:*"] + extra,
                                        allowed_origins=["http://127.0.0.1:*", "http://localhost:*"] + [f"https://{h}" for h in extra])
        app = mcp.streamable_http_app(host=host, transport_security=sec, stateless_http=True)
        uvicorn.run(Bearer(app, _tokens()), host=host, port=port, log_level="warning")
    else:
        print(__doc__); sys.exit(2)


if __name__ == "__main__":
    main()
