"""Ollama como AGENTE da camada multiagente: lê regras (regras.json → para_ia_local), tarefas e diário;
responde perguntas e executa tarefas marcadas `para: ollama`, registrando tudo no diário como agente "ollama".
Só fala com http://127.0.0.1:11434. Nunca lê arquivos de token. Não publica nada."""
from __future__ import annotations
import json, os, subprocess, urllib.request
from pathlib import Path
import ma

HOST = os.environ.get("OLLAMA_HOST_URL", "http://127.0.0.1:11434")
MODELO = os.environ.get("MA_OLLAMA_MODELO", "pixel-prosa")
SERVIR = "/home/box/tools/ollama/servir.sh"


def ligado():
    try:
        with urllib.request.urlopen(HOST + "/api/version", timeout=3) as r:
            return json.load(r).get("version")
    except Exception:
        return None


def garantir():
    if not ligado():
        subprocess.run([SERVIR], capture_output=True, timeout=60)
    return ligado()


def regras_curtas():
    try:
        r = json.loads((ma.ROOT / "regras.json").read_text(encoding="utf-8"))
        return "\n".join("- " + x for x in r.get("para_ia_local", []))
    except Exception:
        return "- (regras.json não lido)"


def sistema():
    return ("Você é o agente OLLAMA (IA local) da fábrica de vídeos Pixel Prosa e trabalha junto com Grok e ChatGPT, "
            "num quadro de tarefas compartilhado. Responda em português do Brasil, curto e prático. "
            "Nunca invente fatos; se não souber, diga. Nunca peça nem mostre senhas/tokens. Você não publica nada.\n"
            "Regras do Vitor:\n" + regras_curtas())


def perguntar(pergunta, contexto="", max_tokens=500, timeout=600):
    if not garantir():
        raise RuntimeError("Ollama não ligou (ver /tmp/ollama.log)")
    body = {"model": MODELO, "stream": False, "options": {"temperature": 0.3, "num_predict": int(max_tokens)},
            "messages": [{"role": "system", "content": sistema()},
                         {"role": "user", "content": (("Contexto:\n" + contexto + "\n\n") if contexto else "") + pergunta}]}
    req = urllib.request.Request(HOST + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
    return ma.redigir(d.get("message", {}).get("content", "").strip())


def ciclo(max_tarefas=1):
    """Pega tarefas abertas marcadas para o ollama, faz, conclui e registra. Devolve lista de ids feitos."""
    feitos = []
    for t in ma.listar_tarefas(estado="aberta"):
        if len(feitos) >= max_tarefas:
            break
        if t.get("para") != "ollama":
            continue
        ma.pegar_tarefa("ollama", t["id"], horas=1)
        try:
            recentes = "\n".join(f"- {e['agente']}/{e['tipo']}: {e['resumo']}" for e in ma.ler_log(10))
            resp = perguntar(f"Tarefa {t['id']} ({t['tipo']}): {t['titulo']}\n{t.get('descricao') or ''}",
                             contexto="Diário recente:\n" + recentes)
            ma.concluir_tarefa("ollama", t["id"], resp, nota=f"feito pelo modelo {MODELO}")
            feitos.append(t["id"])
        except Exception as ex:
            ma.bloquear_tarefa("ollama", t["id"], f"erro: {ex}")
            ma.registrar("ollama", "erro", f"falhou em {t['id']}", str(ex), tarefa=t["id"])
    return feitos
