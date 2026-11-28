#!/home/box/dubenv/bin/python
"""Tempos palavra a palavra da narração (faster-whisper 'small', só cache local, CPU int8).
Uso: palavras.py audio.(mp3|wav) saida.json [texto_do_roteiro.txt]
Se o texto do roteiro for dado, a GRAFIA vem do roteiro e os TEMPOS vêm do whisper
(alinhamento por difflib; palavras sem par recebem tempo interpolado).
Saída: {"palavras":[{"w":"Ae.","a":0.12,"b":0.40}, ...], "fonte":"whisper+roteiro"}
"""
import difflib, json, os, re, subprocess, sys
from pathlib import Path
import numpy as np

os.environ.setdefault("HF_HOME", "/home/box/tools/hf-cache")
FFMPEG = os.environ.get("FFMPEG", "/home/box/tools/bin/ffmpeg")


def norm(w):
    return re.sub(r"[^\w]", "", w.lower())


def main(a):
    audio, out = a[0], a[1]
    texto = open(a[2], encoding="utf-8").read() if len(a) > 2 else ""
    from faster_whisper import WhisperModel
    y = np.frombuffer(subprocess.run([FFMPEG, "-v", "error", "-i", audio, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                                     capture_output=True, check=True).stdout, np.float32)
    dur = len(y) / 16000
    m = WhisperModel(os.environ.get("WHISPER_MODELO", "small"), device="cpu", compute_type="int8", local_files_only=True)
    segs, _ = m.transcribe(y, language="pt", word_timestamps=True, vad_filter=False)
    ws = []
    for s in segs:
        for w in s.words or []:
            if w.word.strip():
                ws.append({"w": w.word.strip(), "a": round(float(w.start), 3), "b": round(float(w.end), 3)})
    # Tempos por FRASE do TTS (voz.frases.json / voz.info.json): mais estáveis que o
    # whisper quando há nomes em inglês (ex.: Rockstar). A grafia vem do roteiro.
    frases_p = Path(audio).with_name("voz.frases.json")
    if not frases_p.is_file():
        alt = Path(audio).with_name("voz.info.json")
        frases_p = alt if alt.is_file() else frases_p
    if texto.strip() and frases_p.is_file():
        try:
            blob = json.loads(frases_p.read_text(encoding="utf-8"))
            frs = blob.get("frases") or []
            if frs and all("a" in f and "b" in f for f in frs):
                rt = texto.split()
                # aloca as palavras do roteiro em sequência nas frases (texto original, não fonético)
                aloc = [None] * len(rt)
                k = 0
                for fr in frs:
                    nw = len((fr.get("t") or "").split()) or 1
                    a, b = float(fr["a"]), float(fr["b"])
                    n = min(nw, max(0, len(rt) - k))
                    # se a fala do roteiro divergir um pouco, ainda usa a janela da frase
                    if n <= 0:
                        continue
                    span = max(0.12, b - a)
                    for j in range(n):
                        aloc[k + j] = (a + span * j / n, a + span * (j + 1) / n)
                    k += n
                # resto (se houver) no rabo do áudio
                if k < len(rt):
                    prev = aloc[k - 1][1] if k else 0.0
                    step = max(0.12, (dur - prev) / max(1, len(rt) - k))
                    for j in range(k, len(rt)):
                        aloc[j] = (prev, prev + step)
                        prev += step
                ws = [{"w": w, "a": round(t0, 3), "b": round(max(t1, t0 + 0.08), 3)} for w, (t0, t1) in zip(rt, aloc)]
                # corrige sobreposição / ordem
                for i in range(1, len(ws)):
                    if ws[i]["a"] < ws[i - 1]["b"]:
                        ws[i]["a"] = ws[i - 1]["b"]
                    if ws[i]["b"] <= ws[i]["a"]:
                        ws[i]["b"] = round(ws[i]["a"] + 0.08, 3)
                json.dump({"palavras": ws, "fonte": "tts-frases+roteiro", "dur_audio": round(dur, 3)},
                          open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                print(f"ok {len(ws)} palavras (tts-frases+roteiro) -> {out}")
                return
        except Exception as e:
            print("aviso: voz.frases.json ignorado:", e)
    fonte = "whisper"
    if texto.strip():
        rt = texto.split()
        sm = difflib.SequenceMatcher(None, [norm(x) for x in rt], [norm(x["w"]) for x in ws], autojunk=False)
        tim = [None] * len(rt)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
                for k in range(i2 - i1):
                    tim[i1 + k] = (ws[j1 + k]["a"], ws[j1 + k]["b"])
            elif tag == "replace" and j2 > j1:
                a0, b0 = ws[j1]["a"], ws[j2 - 1]["b"]
                n = i2 - i1
                for k in range(n):
                    tim[i1 + k] = (a0 + (b0 - a0) * k / n, a0 + (b0 - a0) * (k + 1) / n)
        # interpola buracos
        for i in range(len(rt)):
            if tim[i] is None:
                prev = next((tim[j][1] for j in range(i - 1, -1, -1) if tim[j]), 0.0)
                nxt_i = next((j for j in range(i + 1, len(rt)) if tim[j]), None)
                nxt = tim[nxt_i][0] if nxt_i is not None else min(dur, prev + 0.4 * (len(rt) - i))
                gaps = (nxt_i - i) if nxt_i is not None else (len(rt) - i)
                step = max(0.12, (nxt - prev) / max(1, gaps))
                tim[i] = (prev, prev + step)
        ws = [{"w": w, "a": round(t[0], 3), "b": round(max(t[1], t[0] + 0.08), 3)} for w, t in zip(rt, tim)]
        fonte = "whisper+roteiro"
    json.dump({"palavras": ws, "fonte": fonte, "dur_audio": round(dur, 3)}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"ok {len(ws)} palavras ({fonte}) -> {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
