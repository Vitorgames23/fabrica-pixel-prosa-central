"""edge-tts em LOTE e em PARALELO (roda no dubenv). 15/11/2026.
Uso: python _tts_lote.py tarefas.json [--paralelo 6] [--timeout 35] [--tentativas 4]
tarefas.json = [{"text":..., "voice":..., "dest":...}, ...]
Pula destinos que já existem (>500 bytes). Grava atômico (dest.tmp -> dest).
Saída: JSON {"ok": n, "falhas": [{"dest":..., "erro":...}]} na última linha. Exit 0 se nenhuma falha.
"""
import asyncio, json, os, sys, time
import edge_tts


def arg(nome, padrao):
    if nome in sys.argv:
        return type(padrao)(sys.argv[sys.argv.index(nome) + 1])
    return padrao


async def uma(t, sem, timeout, tentativas, falhas, cont):
    dest = t["dest"]
    if os.path.isfile(dest) and os.path.getsize(dest) > 500:
        cont["cache"] += 1
        return
    tmp = dest + ".tmp"
    err = ""
    async with sem:
        for k in range(tentativas):
            try:
                c = edge_tts.Communicate(t["text"], t["voice"])
                await asyncio.wait_for(c.save(tmp), timeout=timeout)
                if os.path.getsize(tmp) > 500:
                    os.replace(tmp, dest)
                    cont["ok"] += 1
                    return
                err = "arquivo vazio"
            except Exception as e:  # rede instável / timeout
                err = f"{type(e).__name__}: {e}"[:200]
            try:
                os.remove(tmp)
            except OSError:
                pass
            await asyncio.sleep(1.5 * (k + 1))
    falhas.append({"dest": dest, "erro": err})


async def main():
    tarefas = json.load(open(sys.argv[1], encoding="utf-8"))
    sem = asyncio.Semaphore(arg("--paralelo", 6))
    falhas, cont = [], {"ok": 0, "cache": 0}
    t0 = time.time()
    for t in tarefas:
        os.makedirs(os.path.dirname(t["dest"]) or ".", exist_ok=True)
    await asyncio.gather(*(uma(t, sem, arg("--timeout", 35.0), arg("--tentativas", 4), falhas, cont) for t in tarefas))
    print(json.dumps({"ok": cont["ok"], "cache": cont["cache"], "falhas": falhas,
                      "segundos": round(time.time() - t0, 1)}, ensure_ascii=False))
    sys.exit(1 if falhas else 0)


asyncio.run(main())
