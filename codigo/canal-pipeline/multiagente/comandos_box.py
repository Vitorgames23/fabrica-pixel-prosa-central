#!/usr/bin/env python3
"""Canal de comandos shell do ChatGPT no box (29/11/2026, pedido explícito do Vitor: "Quero acesso total mesmo assim").

Entrada: SÓ o repo PRIVADO Vitorgames23/pixel-prosa-producao-privada, arquivos comandos-box/entrada/<id>.json
         {"id", "comando" (bash), "motivo", "timeout_s" (<=900), "cwd" (opcional)}.
Saída:   comandos-box/saida/<id>.json (exit, stdout/stderr até 20 KB cada, horários BRT), commit+push no repo privado.
Nunca executa nada vindo do repo público. Ledger impede repetir um id.

Travas (duas camadas):
 1) filtro do texto do comando (segredos, apagar, áreas protegidas, publicação/travas, rede de envio) -> recusa com motivo;
 2) sandbox bwrap: sistema todo SOMENTE LEITURA, escrita só em /workspace (menos áreas protegidas) e /tmp próprio;
    arquivos de segredo ficam ESCONDIDOS (tmpfs / /dev/null por cima); PID namespace próprio (não enxerga nem mata
    os loops da fábrica, nem lê /proc/*/environ deles); ambiente limpo sem tokens.
Toda saída passa por ma.redigir + filtro extra antes de ir pro GitHub.
"""
from __future__ import annotations
import fcntl, glob, json, os, re, shlex, subprocess, sys, time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import ma  # noqa: E402

BRT = ZoneInfo("America/Sao_Paulo")
REPO_PRIVADO = "Vitorgames23/pixel-prosa-producao-privada"
CLONE = Path(os.environ.get("CB_CLONE", "/home/box/tools/pixel-prosa-privada-repo"))
LEDGER = Path(os.environ.get("CB_LEDGER", str(ma.MA / "dados" / "comandos-ledger.json")))
SYNCDIR = Path("/workspace/entrega/canal-auto/multiagente-sync")
AUDIT = Path(os.environ.get("CB_AUDIT", str(SYNCDIR / "comandos-chatgpt.log")))
LOCKF = Path(os.environ.get("CB_LOCK", str(SYNCDIR / "comandos-chatgpt.lock")))
SCRATCH = Path("/workspace/chatgpt-box")
MAX_POR_CICLO = 10
TIMEOUT_MAX = 900
LIM_SAIDA = 20 * 1024
ID_OK = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")

# ---------------------------------------------------------------- travas no texto
_R = lambda p: re.compile(p, re.I)  # noqa: E731
TRAVAS = [
    ("segredo", _R(r"token[^\s/'\"]*\.json|tokens?_(pixel|anime|manga)|client_secret|mcp_tokens|\.netlify\b|"
                   r"\.config/(gh|netlify|configstore|google-chrome|chromium|code)\b|hosts\.ya?ml|cookie|chrome-profile|"
                   r"google-chrome|chromium|firefox|\.mozilla|\.env\b|\.ssh\b|id_rsa|id_ed25519|id_ecdsa|\.pem\b|\.key\b|"
                   r"vault|keychain|keyring|sand-data|box-secrets|host-secrets|multiagente-segredos|ia-chat|\.rea-env|"
                   r"youtube-api|/proc/[^\s]*/environ|netlify_auth_token|ia_chat_senha|gh_token|github_token|"
                   r"\bgh\s+auth\b|git\s+credential|\.git-credentials|\.netrc|\.npmrc|\bagent-data\b|/cursor/|"
                   r"\.cursor\b|\.copilot|bash_history|emulator_console_auth|\.renpy/tokens|1password|onepassword")),
    ("despejo de ambiente", _R(r"(^|[;&|`(]|\$\()\s*(env|printenv|export\s+-p|declare\s+-[a-z]*x|compgen\s+-[ev]|set)\s*($|[;&|)`])|"
                               r"\bprintenv\b|os\.environ|process\.env|\bENV\[")),
    ("apagar", _R(r"(^|[^\w.-])(rm|rmdir|unlink|shred|truncate|wipe|srm)(\s|$)|-delete\b|git\s+clean|git\s+reset\s+--hard|"
                  r"git\s+checkout\s+--\s|git\s+restore\b|git\s+push\b.*(--force|-f\b)|os\.(remove|unlink|rmdir)|shutil\.rmtree|"
                  r"\.unlink\(|\brmtree\b|\bdd\b.*\bof=|fallocate\s+-p|find\b.*-exec\s+(rm|shred|unlink)")),
    ("área protegida (Faísca / voz do Vitor)", _R(r"fa[ií]sca|faisca_pesca_save|app_userdata|voz-vitor|voz_vitor|teste_voz_vitor|"
                                                 r"free\s*fire|/gravacoes|/dublagens")),
    ("publicação/travas da fábrica", _R(r"yt-enviar|yt-publicar|youtube.*(upload|insert|update)|videos\.(insert|update)|"
                                        r"privacystatus|visibilidade|fabrica-publicar|netlify\b|canal-dia\b[^;&|]*\bmarcar|"
                                        r"canal-bloqueio|bloqueio\.json|regras\.json|regras-vitor|canal-trava|canal-limpar|"
                                        r"fabrica-autonoma|sincronizar-github|comandos[_-]box|comandos-ledger|caixa-ledger|"
                                        r"DESLIGADO|--forcar|--pular-qc|--sem-qc|qc-video\b[^;&|]*--(aprovar|pular|forcar)|"
                                        r"(^|[^\w-])(kill|pkill|killall|skill|systemctl|service|crontab|reboot|shutdown|halt|poweroff)(\s|$)")),
    ("rede de envio", _R(r"\b(curl|wget|http|https|xh)\b[^;&|]*(\s-d\b|\s-d\S|--data|\s-F\b|--form|\s-T\b|--upload-file|"
                         r"-X\s*(POST|PUT|PATCH|DELETE)|--request\s+(POST|PUT|PATCH|DELETE)|--post-(data|file)|--method)|"
                         r"(^|[^\w-])(nc|ncat|netcat|socat|telnet|scp|sftp|ssh|ftp|lftp|cloudflared|ngrok|tailscale)(\s|$)|"
                         r"rsync\b[^;&|]*\S+:|/dev/(tcp|udp)/|\bgit\s+push\b|requests\.(post|put)|urlopen\([^)]*data=")),
    ("ofuscação", _R(r"base64\s+(-d|--decode)[^;&]*\|\s*(ba|z|da)?sh|xxd\s+-r[^;&]*\|\s*(ba)?sh|\beval\b|"
                     r"\\x[0-9a-f]{2}.*\|\s*(ba)?sh|printf\s+['\"]?\\[0-7]{3}")),
]


def _redir_destrutivo(cmd: str) -> str | None:
    """'> arquivo' (não '>>') sobre arquivo que já existe fora de /tmp; 'tee' sem -a idem; mv/cp que sobrescreve."""
    for m in re.finditer(r"(?<![>&0-9])[0-9]?>\|?\s*([^\s;&|<>()]+)", cmd):
        alvo = m.group(1).strip("'\"")
        if alvo.startswith("&") or alvo in ("/dev/null", "/dev/stdout", "/dev/stderr"):
            continue
        p = Path(os.path.expanduser(alvo))
        if not p.is_absolute():
            p = SCRATCH / p
        if not str(p).startswith("/tmp/") and p.exists():
            return f"'>' sobrescreveria arquivo existente ({alvo}); use '>>' ou um arquivo novo"
    try:
        toks = shlex.split(cmd, posix=True)
    except ValueError:
        toks = cmd.split()
    for i, t in enumerate(toks):
        b = os.path.basename(t)
        if b in ("mv", "cp", "install"):
            resto = []
            for x in toks[i + 1:]:
                if x in (";", "&&", "||", "|"):
                    break
                resto.append(x)
            flags = " ".join(x for x in resto if x.startswith("-"))
            if not re.search(r"(^|\s)-[a-zA-Z]*n|--no-clobber|--update=none|(^|\s)-[a-zA-Z]*b|--backup", flags):
                return f"'{b}' sem -n/--no-clobber/--backup pode sobrescrever (apagar) arquivo; use '{b} -n'"
        if b == "tee":
            nxt = toks[i + 1] if i + 1 < len(toks) else ""
            if not nxt.startswith("-a") and nxt != "--append":
                for x in toks[i + 1:]:
                    if x in (";", "&&", "||", "|"):
                        break
                    if not x.startswith("-") and Path(x).exists() and not x.startswith("/tmp/"):
                        return f"'tee' sobrescreveria {x}; use 'tee -a'"
        if b == "sed" and any(x.startswith("-i") or x == "--in-place" for x in toks[i + 1:i + 4]):
            pass  # edição no lugar é permitida (não é apagar); sistema fora de /workspace é somente leitura
    return None


# operação de instalação específica (lista fixa). A trava genérica de 'install' permanece.
_CMD_INSTALAR = re.compile(
    r"^(?:/home/box/tools/canal-pipeline/bin/)?box-instalar-permitidos\s+(apt|pip)((?:\s+[A-Za-z0-9][A-Za-z0-9._+-]*)+)\s*$"
)
_PARECE_INSTALAR = re.compile(
    r"(?:^|[;&|`]\s*|\$\()(?:/home/box/tools/canal-pipeline/bin/)?box-instalar-permitidos\b"
)
INSTALAR_PY = Path(__file__).resolve().parent / "instalar_permitidos.py"
INSTALAR_AMBIENTE = {
    "PATH": "/usr/sbin:/usr/bin:/sbin:/bin:/usr/local/bin",
    "HOME": "/tmp", "USER": "box", "LOGNAME": "box", "TZ": "America/Sao_Paulo",
    "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TERM": "dumb",
    "DEBIAN_FRONTEND": "noninteractive",
}


def parse_instalar(cmd: str):
    """Se o comando for a operação validada, devolve (gestor, pacotes); senão None."""
    m = _CMD_INSTALAR.fullmatch(cmd.strip())
    if not m:
        return None
    return m.group(1), m.group(2).split()


def recusa_instalar(cmd: str) -> str | None:
    """Valida a operação específica; recusa forma irregular ou pacote fora da lista."""
    import instalar_permitidos as inst
    p = parse_instalar(cmd)
    if p:
        err = inst.validar(p[0], p[1])
        return ("recusado pela operação 'instalar-permitidos': " + err) if err else None
    if _PARECE_INSTALAR.search(cmd):
        return ("recusado pela operação 'instalar-permitidos': "
                "use só 'box-instalar-permitidos apt|pip PACOTE [PACOTE...]' "
                "com pacotes da lista fixa, sem flags nem outros comandos")
    return None


def verificar(d: dict) -> str | None:
    """Retorna None se pode executar; senão o motivo da recusa."""
    if not isinstance(d, dict):
        return "JSON precisa ser um objeto"
    cid, cmd = d.get("id"), d.get("comando")
    if not isinstance(cid, str) or not ID_OK.match(cid):
        return "id inválido (use letras, números, . _ - ; até 80)"
    if not isinstance(cmd, str) or not cmd.strip():
        return "campo 'comando' (string) obrigatório"
    if len(cmd) > 8000:
        return "comando longo demais (máx 8000 caracteres)"
    if not isinstance(d.get("motivo"), str) or not d["motivo"].strip():
        return "campo 'motivo' obrigatório"
    t = d.get("timeout_s", 300)
    if not isinstance(t, int) or isinstance(t, bool) or not (1 <= t <= TIMEOUT_MAX):
        return f"timeout_s precisa ser inteiro entre 1 e {TIMEOUT_MAX}"
    cwd = d.get("cwd")
    if cwd is not None:
        if not isinstance(cwd, str) or not cwd.startswith("/"):
            return "cwd precisa ser caminho absoluto"
        for nome, rx in TRAVAS:
            if rx.search(cwd):
                return f"cwd recusado: {nome}"
    norm = cmd.replace("\\\n", " ")
    rec_i = recusa_instalar(norm)
    if rec_i:
        return rec_i
    for nome, rx in TRAVAS:
        m = rx.search(norm)
        if m:
            return f"recusado pela trava '{nome}' (trecho: {m.group(0).strip()[:60]!r})"
    r = _redir_destrutivo(norm)
    if r:
        return "recusado pela trava 'apagar': " + r
    return None


# ---------------------------------------------------------------- sandbox
ESCONDER_DIRS = [
    "/home/box/.config/gh", "/home/box/.config/netlify", "/home/box/.config/configstore",
    "/home/box/.config/google-chrome", "/home/box/.config/google-chrome-headless", "/home/box/.config/Code",
    "/home/box/.config/GDevelop 5", "/home/box/.config/Blockbench", "/home/box/.config/pixel-prosa",
    "/home/box/.config/go", "/home/box/.config/pulse", "/home/box/chrome-profile", "/home/box/sand-data",
    "/home/box/.cursor", "/home/box/agent-data", "/home/box/.ssh", "/home/box/.copilot", "/home/box/.vscode-shared",
    "/home/box/.vscode", "/home/box/.local/share/keyrings", "/home/box/cli-config", "/home/box/.mozilla",
    "/home/box/tools/multiagente-segredos", "/home/box/tools/ia-chat", "/home/box/.renpy",
    "/workspace/entrega/youtube-api", "/cursor",
]
ESCONDER_ARQS = [
    "/home/box/.rea-env.sh", "/home/box/.emulator_console_auth_token", "/home/box/.bash_history",
    "/home/box/.git-credentials", "/home/box/.netrc", "/home/box/.npmrc", "/home/box/.sand-onepassword-extension-enabled",
]
SO_LEITURA_WS = [  # dentro de /workspace (o resto do sistema já é somente leitura)
    "/workspace/faisca-*", "/workspace/entrega/faisca-*", "/workspace/entrega/short-faisca-*",
    "/workspace/entrega/voz-vitor", "/workspace/entrega/gravacoes", "/workspace/entrega/dublagens",
    "/workspace/entrega/canal-auto", "/workspace/entrega/canal-anime", "/workspace/entrega/canal-manga",
    "/workspace/entrega/backup-canais-20261128", "/workspace/entrega/backups", "/workspace/entrega/multiagente",
]
AMBIENTE = {
    "PATH": "/home/box/tools/bin:/home/box/tools/canal-pipeline/bin:/home/box/tools/ollama/bin:/usr/local/bin:/usr/bin:/bin:/home/box/tools/pyenv/bin:/opt/pixel-prosa-tools/venv/bin",
    "HOME": str(SCRATCH / "home"), "USER": "box", "LOGNAME": "box", "TZ": "America/Sao_Paulo",
    "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TERM": "dumb", "CHATGPT_BOX": "1",
}


def bwrap_argv(cmd: str, cwd: str) -> list[str]:
    a = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
         "--unshare-pid", "--unshare-ipc", "--die-with-parent", "--new-session",
         "--bind", "/workspace", "/workspace"]
    for pad in SO_LEITURA_WS:
        for p in sorted(glob.glob(pad)):
            r = os.path.realpath(p)
            if os.path.exists(r) and r.startswith("/workspace/"):
                a += ["--ro-bind", r, r]
    vistos = set()
    for d in ESCONDER_DIRS:
        r = os.path.realpath(d)
        if os.path.isdir(r) and r not in vistos:
            vistos.add(r)
            a += ["--tmpfs", r]
    for f in ESCONDER_ARQS:
        r = os.path.realpath(f)
        if os.path.isfile(r) and r not in vistos:
            vistos.add(r)
            a += ["--ro-bind", "/dev/null", r]
    # qualquer arquivo de token/credencial conhecido que esteja em /workspace ou ~/tools
    a += ["--clearenv"]
    for k, v in AMBIENTE.items():
        a += ["--setenv", k, v]
    a += ["--chdir", cwd, "bash", "-c", cmd]
    return a


# ---------------------------------------------------------------- redação extra
_EXTRA = re.compile(
    r"(gh[opsu]_|gho_|github_pat_|ya29\.|AIza|nfp_|GOCSPX-|xox[abpr]-|sk-)[A-Za-z0-9_\-.]{6,}|"
    r"-----BEGIN [A-Z ]*-----[\s\S]*?(-----END [A-Z ]*-----|$)|1//[A-Za-z0-9_\-]{20,}"
)


def limpar(txt: str) -> str:
    txt = ma.redigir(txt or "") or ""
    txt = _EXTRA.sub("[REDIGIDO]", txt)
    return txt


def cortar(b: bytes) -> str:
    s = b.decode("utf-8", "replace")
    if len(s.encode()) > LIM_SAIDA:
        cab = s.encode()[: LIM_SAIDA // 2].decode("utf-8", "ignore")
        cau = s.encode()[-LIM_SAIDA // 2:].decode("utf-8", "ignore")
        s = cab + "\n...[cortado: saída maior que 20 KB]...\n" + cau
    return s


def agora() -> str:
    return datetime.now(BRT).isoformat(timespec="seconds")


def auditar(msg: str) -> None:
    AUDIT.parent.mkdir(parents=True, exist_ok=True)
    with open(AUDIT, "a", encoding="utf-8") as f:
        f.write(f"[{agora()}] {limpar(msg)}\n")


def executar(d: dict, runner=None) -> dict:
    res = {"id": d.get("id"), "motivo": d.get("motivo"), "comando": limpar(str(d.get("comando", ""))),
           "recebido_em": agora()}
    motivo = verificar(d)
    if motivo:
        res.update(estado="recusado", recusa=motivo, exit_code=None, stdout="", stderr="", fim_em=agora())
        return res
    cwd = d.get("cwd") or str(SCRATCH)
    if not os.path.isdir(cwd):
        res.update(estado="recusado", recusa=f"cwd não existe: {cwd}", exit_code=None, stdout="", stderr="", fim_em=agora())
        return res
    t = int(d.get("timeout_s", 300))
    inst = parse_instalar(d["comando"])
    if inst and runner is None:
        argv = ["timeout", "-k", "10", str(t), sys.executable, str(INSTALAR_PY), inst[0], *inst[1]]
        env_exec = dict(INSTALAR_AMBIENTE)
    else:
        argv = ["timeout", "-k", "10", str(t)] + (runner or bwrap_argv)(d["comando"], cwd)
        env_exec = dict(AMBIENTE)
    res["inicio_em"] = agora()
    t0 = time.time()
    try:
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=t + 30, env=env_exec)
        ec, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as ex:
        ec, out, err = 124, ex.stdout or b"", (ex.stderr or b"") + b"\n[timeout]"
    res.update(estado="timeout" if ec in (124, 137) and time.time() - t0 >= t else "executado",
               exit_code=ec, duracao_s=round(time.time() - t0, 1),
               stdout=limpar(cortar(out)), stderr=limpar(cortar(err)), fim_em=agora())
    return res


# ---------------------------------------------------------------- ciclo
def ledger_load() -> dict:
    try:
        return json.loads(LEDGER.read_text(encoding="utf-8"))
    except Exception:
        return {"versao": 1, "itens": {}}


def ledger_save(l: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    tmp = LEDGER.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(l, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(LEDGER)


def git(*c, check=True, cwd=None):
    r = subprocess.run(["git", *c], cwd=str(cwd or CLONE), capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(c)}: {(r.stderr or '')[-600:]}")
    return r


def repo_eh_privado() -> bool:
    if os.environ.get("CB_TESTE_REPO_PRIVADO") == "1":
        return True
    url = git("remote", "get-url", "origin", check=False).stdout.strip()
    if not re.search(r"github\.com[:/]" + re.escape(REPO_PRIVADO) + r"(\.git)?$", url):
        return False
    r = subprocess.run(["gh", "repo", "view", REPO_PRIVADO, "--json", "visibility", "-q", ".visibility"],
                       capture_output=True, text=True, timeout=60)
    return r.returncode == 0 and r.stdout.strip() == "PRIVATE"


def ciclo(push: bool = True, runner=None) -> dict:
    LOCKF.parent.mkdir(parents=True, exist_ok=True)
    lh = open(LOCKF, "w")
    try:
        fcntl.flock(lh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return {"estado": "ocupado"}
    if not (CLONE / ".git").exists():
        auditar(f"sem clone em {CLONE}")
        return {"estado": "sem-clone"}
    if push:
        r = git("pull", "-q", "--rebase", "origin", "HEAD", check=False)
        if r.returncode:
            git("rebase", "--abort", check=False)
            auditar("pull do repo privado falhou: " + (r.stderr or "")[-400:])
            return {"estado": "pull-falhou"}
    if not repo_eh_privado():
        auditar("ALERTA: repo não confirmado como PRIVADO — nenhum comando executado")
        return {"estado": "repo-nao-privado"}
    ent, sai = CLONE / "comandos-box" / "entrada", CLONE / "comandos-box" / "saida"
    sai.mkdir(parents=True, exist_ok=True)
    led = ledger_load()
    feitos = []
    for f in sorted(ent.glob("*.json")):
        if len(feitos) >= MAX_POR_CICLO:
            break
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception as ex:
            d = {"id": f.stem, "_erro": f"JSON inválido: {ex}"}
        cid = d.get("id") if isinstance(d, dict) else None
        chave = f.stem
        if not ID_OK.match(chave):
            chave = re.sub(r"[^A-Za-z0-9._-]", "_", chave)[:80] or "sem-nome"
        if chave in led["itens"]:
            continue
        if isinstance(d, dict) and d.get("_erro"):
            res = {"id": f.stem, "estado": "recusado", "recusa": d["_erro"], "exit_code": None, "fim_em": agora()}
        elif not isinstance(d, dict) or cid != f.stem:
            res = {"id": f.stem, "estado": "recusado", "recusa": "o 'id' do JSON precisa ser igual ao nome do arquivo",
                   "exit_code": None, "fim_em": agora()}
        else:
            # marca ANTES de executar: se o box cair no meio, o comando não roda de novo
            led["itens"][chave] = {"estado": "executando", "em": agora()}
            ledger_save(led)
            auditar(f"executando id={chave} motivo={d.get('motivo')!r} comando={d.get('comando')!r}")
            res = executar(d, runner=runner)
        led["itens"][chave] = {"estado": res["estado"], "exit_code": res.get("exit_code"), "em": agora()}
        ledger_save(led)
        auditar(f"fim id={chave} estado={res['estado']} exit={res.get('exit_code')} recusa={res.get('recusa')}")
        (sai / f"{chave}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        feitos.append(chave)
    if feitos and push:
        git("add", "comandos-box/saida")
        if git("diff", "--cached", "--quiet", check=False).returncode:
            git("-c", "user.name=Grok Bot (box)", "-c", "user.email=Vitorgames23@users.noreply.github.com",
                "commit", "-q", "-m", f"comandos-box: {len(feitos)} resultado(s) {agora()}")
            for _ in range(3):
                if git("push", "-q", "origin", "HEAD", check=False).returncode == 0:
                    break
                if git("pull", "-q", "--rebase", "origin", "HEAD", check=False).returncode:
                    git("rebase", "--abort", check=False)
                    auditar("push falhou (conflito); sem force-push")
                    break
    return {"estado": "ok", "feitos": feitos}


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["verificar"]:
        m = verificar({"id": "x", "comando": " ".join(a[1:]), "motivo": "teste"})
        print(m or "PERMITIDO")
        raise SystemExit(1 if m else 0)
    try:
        r = ciclo(push="--sem-push" not in a)
        print(json.dumps(r, ensure_ascii=False))
    except Exception as ex:
        auditar(f"ciclo falhou: {type(ex).__name__}: {ex}")
        raise SystemExit(1)
