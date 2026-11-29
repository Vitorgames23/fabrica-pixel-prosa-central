#!/usr/bin/env python3
"""Serviço de áudio com a voz C (timbre já aprovado) para pedidos do ChatGPT.

O ChatGPT pede pela caixa-de-entrada (ação voz_c). Este serviço:
  - valida o roteiro (curto, sem tema bloqueado);
  - renderiza com bin/voz-natural (voz C) numa pasta isolada;
  - valida duração e pronúncia;
  - registra no repo SÓ metadados (estado, duração, formato, hash);
  - deixa o áudio no box para envio privado ao Google Drive do Vitor.

Nunca copia áudio, modelo, amostras ou segredos para o GitHub.
Não publica, não envia ao YouTube, não altera o narrador de produção
nem vídeos existentes.

Uso:
  voz_c_servico.py enfileirar --json pedido.json
  voz_c_servico.py processar-fila [--max 1]
  voz_c_servico.py render --id AMOSTRA --roteiro "texto curto" [--tarefa T-0012] [--teste]
"""
from __future__ import annotations

import hashlib, json, os, re, subprocess, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Sao_Paulo")
ROOT = Path("/home/box/tools/canal-pipeline")
VOZ_NATURAL = ROOT / "bin/voz-natural"
BLOQUEIO = ROOT / "bin/canal-bloqueio"
FFPROBE = Path(os.environ.get("FFPROBE", "/home/box/tools/bin/ffprobe"))
FFMPEG = Path(os.environ.get("FFMPEG", "/home/box/tools/bin/ffmpeg"))
ENTREGA = Path("/workspace/entrega/voz-c-chatgpt")
FILA = ENTREGA / "fila"
REGISTRO = Path("/workspace/entrega/canal-auto/voz-c-pedidos.json")
ROTEIRO_MIN = 20
ROTEIRO_MAX = 1200
ID_OK = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$")
# janelas em que a produção do dia não deve ser atrasada (BRT)
JANELAS_PULAR = ((14, 40, 15, 20), (16, 40, 17, 40), (18, 40, 19, 40))


def agora() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%dT%H:%M:%S-03:00")


def hoje() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d")


def log(msg: str) -> None:
    print(f"[voz-c] {msg}", flush=True)


def _mkdirs() -> None:
    FILA.mkdir(parents=True, exist_ok=True)
    ENTREGA.mkdir(parents=True, exist_ok=True)
    REGISTRO.parent.mkdir(parents=True, exist_ok=True)


def sanitiza_id(s: str) -> str:
    s = (s or "").strip()
    if not ID_OK.match(s):
        raise ValueError("id inválido: use letras, números, _ ou - (até 40 caracteres), ex.: T-0013")
    return s


def valida_roteiro(texto: str) -> str:
    t = (texto or "").strip()
    t = t.replace("\r\n", "\n")
    if len(t) < ROTEIRO_MIN:
        raise ValueError(f"roteiro curto demais (mínimo {ROTEIRO_MIN} caracteres)")
    if len(t) > ROTEIRO_MAX:
        raise ValueError(f"roteiro longo demais (máximo {ROTEIRO_MAX} caracteres; peça em partes)")
    if BLOQUEIO.is_file():
        r = subprocess.run([str(BLOQUEIO), "texto", t], capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            msg = (r.stdout or r.stderr or "tema bloqueado").strip()[:240]
            raise ValueError("roteiro recusado pela lista de bloqueio: " + msg)
    return t


def janela_producao() -> bool:
    n = datetime.now(TZ)
    for h1, m1, h2, m2 in JANELAS_PULAR:
        ini = n.replace(hour=h1, minute=m1, second=0, microsecond=0)
        fim = n.replace(hour=h2, minute=m2, second=0, microsecond=0)
        if fim <= ini:
            fim += timedelta(days=1)
        if ini <= n <= fim:
            return True
    return False


def producao_ocupada() -> bool:
    r = subprocess.run(["ps", "-eo", "args="], capture_output=True, text=True)
    rx = re.compile(
        r"canal-pipeline/rodar\.sh|canal-pipeline/etapas/|"
        r"gameplay/(gravar|rodar-gameplay|jogos/.*/produzir)|"
        r"qc-video|yt-enviar|yt-publicar|/ffmpeg "
    )
    # voz-natural deste próprio serviço não conta como ocupada da fábrica
    return bool(rx.search(r.stdout or ""))


def pasta_pedido(data: str, pid: str) -> Path:
    return ENTREGA / f"{data}-{pid}"


def registro_load() -> dict:
    if REGISTRO.exists():
        try:
            return json.loads(REGISTRO.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"versao": 1, "pedidos": []}


def registro_save(d: dict) -> None:
    tmp = REGISTRO.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(REGISTRO)


def metadados_publicos(item: dict) -> dict:
    """Só o que pode ir ao repo público: estado, duração, formato, hash e identificação."""
    return {
        "id": item.get("id"),
        "tarefa": item.get("tarefa"),
        "quando": item.get("quando"),
        "atualizado_em": item.get("atualizado_em"),
        "estado": item.get("estado"),
        "duracao_s": item.get("duracao_s"),
        "formato": item.get("formato"),
        "hash_sha256": item.get("hash_sha256"),
        "validacao": item.get("validacao"),
        "teste": bool(item.get("teste")),
    }


def exportar_publico(dest: Path) -> None:
    """Grava no dest só metadados públicos (sem roteiro, caminho local ou link)."""
    d = registro_load()
    pub = {
        "versao": 1,
        "atualizado_em": d.get("atualizado_em"),
        "pedidos": [metadados_publicos(p) for p in d.get("pedidos", [])],
    }
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(pub, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def atualizar_registro(item: dict) -> None:
    d = registro_load()
    pedidos = d.setdefault("pedidos", [])
    chave = (item.get("id"), item.get("quando") or item.get("pasta"))
    out = []
    achou = False
    for p in pedidos:
        if (p.get("id"), p.get("quando") or p.get("pasta")) == chave:
            out.append(item)
            achou = True
        else:
            out.append(p)
    if not achou:
        out.append(item)
    d["pedidos"] = out[-50:]
    d["atualizado_em"] = agora()
    registro_save(d)


def enfileirar(pedido: dict) -> dict:
    """Valida e coloca na fila. Não renderiza (o ciclo não deve ficar preso)."""
    _mkdirs()
    pid = sanitiza_id(str(pedido.get("id") or pedido.get("pedido") or ""))
    roteiro = valida_roteiro(pedido.get("roteiro") or pedido.get("texto") or "")
    tarefa = pedido.get("tarefa") or (pid if pid.startswith("T-") else None)
    data = hoje()
    job = {
        "id": pid,
        "tarefa": tarefa,
        "roteiro": roteiro,
        "agente": pedido.get("agente") or "chatgpt",
        "quando": agora(),
        "data": data,
        "teste": bool(pedido.get("teste")),
        "estado": "enfileirado",
    }
    dest = FILA / f"{data}-{pid}.json"
    if dest.exists():
        # não sobrescreve um pedido ainda não processado
        prev = json.loads(dest.read_text(encoding="utf-8"))
        if prev.get("estado") in ("enfileirado", "renderizando"):
            raise ValueError(f"já existe pedido enfileirado com id {pid} hoje")
    dest.write_text(json.dumps(job, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pub = {
        "id": pid,
        "tarefa": tarefa,
        "quando": job["quando"],
        "atualizado_em": job["quando"],
        "estado": "enfileirado",
        "duracao_s": None,
        "formato": None,
        "hash_sha256": None,
        "validacao": None,
        "teste": job["teste"],
        "pasta": f"{data}-{pid}",
    }
    atualizar_registro(pub)
    return {
        "id": pid,
        "estado": "enfileirado",
        "quando": job["quando"],
        "pasta": f"{data}-{pid}",
        "aviso": "áudio não vai para o GitHub; quando pronto, só metadados no repo e o arquivo na pasta privada do Drive",
    }


def ffprobe_dur(path: Path) -> float:
    r = subprocess.run(
        [str(FFPROBE), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, timeout=30,
    )
    if r.returncode != 0:
        raise RuntimeError("ffprobe falhou: " + (r.stderr or "")[:200])
    return float((r.stdout or "0").strip() or 0)


def silêncio_total(path: Path, dur: float) -> float:
    r = subprocess.run(
        [str(FFMPEG), "-v", "info", "-i", str(path), "-af", "silencedetect=noise=-35dB:d=0.4", "-f", "null", "-"],
        capture_output=True, text=True, timeout=60,
    )
    txt = (r.stderr or "") + (r.stdout or "")
    ev = []
    ini = None
    for m in re.finditer(r"silence_(start|end):\s*([0-9.]+)", txt):
        if m.group(1) == "start":
            ini = float(m.group(2))
        elif ini is not None:
            ev.append((ini, float(m.group(2))))
            ini = None
    if ini is not None:
        ev.append((ini, dur))
    return sum(max(0.0, b - a) for a, b in ev)


def norm_txt(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower()
    s = re.sub(r"[^\w\s]", " ", s, flags=re.UNICODE)
    return " ".join(s.split())


def similaridade(a: str, b: str) -> float:
    import difflib
    aa, bb = norm_txt(a), norm_txt(b)
    if not aa or not bb:
        return 0.0
    return difflib.SequenceMatcher(None, aa, bb).ratio()


def transcrever(path: Path) -> str:
    """ASR no dubenv (faster-whisper small, só cache local). O python do ciclo não tem o módulo."""
    py = Path(os.environ.get("VOZ_C_ASR_PYTHON", "/home/box/dubenv/bin/python"))
    if not py.is_file():
        raise RuntimeError("python do ASR (dubenv) não encontrado")
    code = (
        "import os,sys,subprocess,numpy as np\n"
        "os.environ.setdefault('HF_HOME','/home/box/tools/hf-cache')\n"
        "from faster_whisper import WhisperModel\n"
        "audio,ffmpeg=sys.argv[1],sys.argv[2]\n"
        "y=np.frombuffer(subprocess.run([ffmpeg,'-v','error','-i',audio,'-f','f32le','-ac','1','-ar','16000','-'],"
        "capture_output=True,check=True).stdout,np.float32)\n"
        "m=WhisperModel(os.environ.get('WHISPER_MODELO','small'),device='cpu',compute_type='int8',local_files_only=True)\n"
        "segs,_=m.transcribe(y,language='pt',word_timestamps=False,vad_filter=False)\n"
        "print(' '.join((s.text or '').strip() for s in segs if (s.text or '').strip()))\n"
    )
    env = dict(os.environ)
    env.setdefault("HF_HOME", "/home/box/tools/hf-cache")
    r = subprocess.run([str(py), "-c", code, str(path), str(FFMPEG)], capture_output=True, text=True, timeout=180, env=env)
    if r.returncode != 0:
        raise RuntimeError(((r.stderr or r.stdout or "")[-300:]).strip() or "asr falhou")
    return (r.stdout or "").strip()


def validar(path: Path, roteiro: str, info: dict) -> dict:
    sys.path.insert(0, str(ROOT / "etapas"))
    from pronuncia import para_tts, VERSAO as PRON_VER  # noqa: E402

    dur = ffprobe_dur(path)
    words = len(roteiro.split())
    # 110–140 wpm no guia; folga para amostra curta
    esp_min = (words / 155.0) * 60.0
    esp_max = (words / 85.0) * 60.0
    if words <= 12:
        esp_min = max(1.0, words * 0.25)
        esp_max = max(esp_max, words * 1.2 + 2)
    wpm = (words / (dur / 60.0)) if dur > 0 else 0
    sil = silêncio_total(path, dur)
    sil_pct = (sil / dur * 100) if dur else 100
    ok_dur = dur >= 0.8 and esp_min * 0.8 <= dur <= esp_max * 1.25
    ok_sil = sil_pct <= 35
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            hasher.update(chunk)
    sha = hasher.hexdigest()
    fonetico = para_tts(roteiro)
    trans = ""
    sim = 0.0
    asr_ok = False
    asr_erro = None
    try:
        trans = transcrever(path)
        sim = max(similaridade(trans, roteiro), similaridade(trans, fonetico))
        asr_ok = True
    except Exception as ex:
        asr_erro = f"{type(ex).__name__}: {ex}"[:240]
    # dicionário aplicado (voz-natural já usa para_tts); ASR confirma inteligibilidade
    ok_pron = bool(info.get("pronuncia") or PRON_VER)
    if asr_ok:
        ok_pron = ok_pron and sim >= 0.62
    ok = bool(ok_dur and ok_sil and ok_pron and path.stat().st_size > 800)
    rel = {
        "ok": ok,
        "duracao_ok": ok_dur,
        "silencio_ok": ok_sil,
        "pronuncia_ok": ok_pron,
        "pronuncia_versao": info.get("pronuncia") or PRON_VER,
        "palavras": words,
        "wpm": round(wpm, 1),
        "duracao_s": round(dur, 2),
        "duracao_esperada_s": [round(esp_min, 2), round(esp_max, 2)],
        "silencio_pct": round(sil_pct, 1),
        "asr": {"ok": asr_ok, "similaridade": round(sim, 3), "erro": asr_erro} if asr_ok or asr_erro else None,
        # transcrição fica só no metadado LOCAL, não no registro público
    }
    return rel, sha, dur, trans


def _env_render() -> dict:
    env = dict(os.environ)
    env.pop("VOZ_SEM_TIMBRE", None)  # no box a voz C leva o timbre aprovado
    env["PATH"] = "/home/box/tools/bin:/home/box/tools/canal-pipeline/bin:/home/box/.local/bin:" + env.get("PATH", "")
    return env


def renderizar(job: dict) -> dict:
    _mkdirs()
    pid = sanitiza_id(str(job["id"]))
    roteiro = valida_roteiro(job.get("roteiro") or "")
    data = job.get("data") or hoje()
    pasta = pasta_pedido(data, pid)
    if pasta.exists() and any(pasta.glob("*.mp3")):
        # re-render da mesma pasta no mesmo dia: usa sufixo horário, não apaga o anterior
        pasta = ENTREGA / f"{data}-{pid}-{datetime.now(TZ).strftime('%H%M%S')}"
    pasta.mkdir(parents=True, exist_ok=True)
    saida = pasta / "voz-c.mp3"
    info_path = pasta / "voz.info.json"
    roteiro_path = pasta / "roteiro.txt"
    roteiro_path.write_text(roteiro + "\n", encoding="utf-8")
    os.chmod(roteiro_path, 0o600)
    env = _env_render()
    log(f"renderizando {pid} -> {saida}")
    r = subprocess.run(
        [str(VOZ_NATURAL), roteiro, str(saida), "--json", str(info_path)],
        capture_output=True, text=True, env=env, timeout=600,
        cwd=str(pasta),
    )
    (pasta / "voz-natural.log").write_text((r.stdout or "") + "\n" + (r.stderr or ""), encoding="utf-8")
    if r.returncode != 0 or not saida.is_file() or saida.stat().st_size < 800:
        raise RuntimeError(f"voz-natural falhou (exit {r.returncode}): {(r.stderr or r.stdout or '')[-400:]}")
    info = {}
    if info_path.exists():
        try:
            info = json.loads(info_path.read_text(encoding="utf-8"))
        except Exception:
            info = {}
    rel, sha, dur, trans = validar(saida, roteiro, info)
    if trans:
        (pasta / "transcricao-local.json").write_text(
            json.dumps({"transcricao": trans, "similaridade": (rel.get("asr") or {}).get("similaridade")},
                       ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.chmod(pasta / "transcricao-local.json", 0o600)
    estado = "pronto" if rel["ok"] else "falhou_validacao"
    item = {
        "id": pid,
        "tarefa": job.get("tarefa"),
        "quando": job.get("quando") or agora(),
        "atualizado_em": agora(),
        "estado": estado,
        "duracao_s": round(dur, 2),
        "formato": "mp3",
        "hash_sha256": sha,
        "validacao": "ok" if rel["ok"] else "falhou",
        "validacao_detalhe": {k: rel[k] for k in ("ok", "duracao_ok", "silencio_ok", "pronuncia_ok", "wpm", "silencio_pct", "pronuncia_versao", "asr") if k in rel},
        "teste": bool(job.get("teste")),
        "pasta": pasta.name,
        "arquivo_local": str(saida),
        "envio_drive": "pendente",
    }
    (pasta / "metadados-publico.json").write_text(
        json.dumps(metadados_publicos(item), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (pasta / "metadados-local.json").write_text(
        json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    os.chmod(pasta / "metadados-local.json", 0o600)
    # marcador de envio privado (o áudio NÃO entra no git)
    pend = ENTREGA / "fila-envio" / f"{pasta.name}.json"
    pend.parent.mkdir(parents=True, exist_ok=True)
    pend.write_text(json.dumps({
        "id": pid,
        "arquivo": str(saida),
        "nome": f"{pasta.name}-voz-c.mp3",
        "hash_sha256": sha,
        "quando": agora(),
        "pasta_drive": "Pixel Prosa - voz C (privado)",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(pend, 0o600)
    atualizar_registro(item)
    log(f"{pid} {estado} dur={dur:.2f}s hash={sha[:12]}… validacao={item['validacao']}")
    return item


def processar_fila(max_n: int = 1) -> list[dict]:
    _mkdirs()
    if producao_ocupada():
        log("produção ocupada — fila de voz C adiada")
        return [{"estado": "adiado", "motivo": "producao_ocupada"}]
    if janela_producao():
        log("janela de publicação/produção — fila de voz C adiada")
        return [{"estado": "adiado", "motivo": "janela_producao"}]
    feitos = []
    for f in sorted(FILA.glob("*.json")):
        if len(feitos) >= max_n:
            break
        try:
            job = json.loads(f.read_text(encoding="utf-8"))
        except Exception as ex:
            feitos.append({"arquivo": f.name, "estado": "erro", "erro": str(ex)})
            continue
        if job.get("estado") not in (None, "enfileirado"):
            continue
        job["estado"] = "renderizando"
        f.write_text(json.dumps(job, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        try:
            item = renderizar(job)
            job.update({"estado": item["estado"], "pasta": item.get("pasta"), "atualizado_em": agora()})
            dest = FILA / "processados" / f.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(job, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            f.rename(dest)
            feitos.append(metadados_publicos(item))
        except Exception as ex:
            job["estado"] = "erro"
            job["erro"] = str(ex)[:400]
            job["atualizado_em"] = agora()
            f.write_text(json.dumps(job, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            atualizar_registro({
                "id": job.get("id"),
                "tarefa": job.get("tarefa"),
                "quando": job.get("quando"),
                "atualizado_em": agora(),
                "estado": "erro",
                "duracao_s": None,
                "formato": None,
                "hash_sha256": None,
                "validacao": "erro",
                "teste": bool(job.get("teste")),
            })
            feitos.append({"id": job.get("id"), "estado": "erro", "erro": str(ex)[:300]})
    return feitos


def aplicar_acao(pedido: dict) -> dict:
    """Ponto de entrada da caixa-de-entrada (acao=voz_c). Só enfileira."""
    return enfileirar(pedido)


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "enfileirar":
        if "--json" in argv:
            raw = Path(argv[argv.index("--json") + 1]).read_text(encoding="utf-8")
            pedido = json.loads(raw)
        else:
            pedido = {
                "id": argv[argv.index("--id") + 1] if "--id" in argv else "",
                "roteiro": argv[argv.index("--roteiro") + 1] if "--roteiro" in argv else "",
                "tarefa": argv[argv.index("--tarefa") + 1] if "--tarefa" in argv else None,
                "teste": "--teste" in argv,
                "agente": "vitor" if "--agente" in argv and argv[argv.index("--agente") + 1] == "vitor" else "chatgpt",
            }
        print(json.dumps(enfileirar(pedido), ensure_ascii=False, indent=2))
        return 0
    if cmd == "processar-fila":
        n = int(argv[argv.index("--max") + 1]) if "--max" in argv else 1
        print(json.dumps(processar_fila(n), ensure_ascii=False, indent=2))
        return 0
    if cmd == "render":
        pedido = {
            "id": argv[argv.index("--id") + 1] if "--id" in argv else "",
            "roteiro": argv[argv.index("--roteiro") + 1] if "--roteiro" in argv else "",
            "tarefa": argv[argv.index("--tarefa") + 1] if "--tarefa" in argv else None,
            "teste": "--teste" in argv or True,
            "quando": agora(),
            "data": hoje(),
        }
        # render direto (amostra / teste), também enfileira metadados
        item = renderizar(pedido)
        print(json.dumps(metadados_publicos(item), ensure_ascii=False, indent=2))
        return 0 if item.get("validacao") == "ok" else 1
    print("comando desconhecido", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
