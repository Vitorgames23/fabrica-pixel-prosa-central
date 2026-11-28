#!/usr/bin/env python3
"""Grava a IA jogando um jogo de navegador (Xvfb + Chrome + ffmpeg). Não publica nada.
Genérico desde 21/11/2026 (era só do dino). Contrato do adaptador (pasta jogo/):
  studio.html  = página 1920x1080 com o jogo + HUD; bot.js joga DE VERDADE e manda POST /evento
                 com {"event": "ready|start|score|crash|restart|error", "attempt", "score", "high", "level"}.
Uso: gravar.py DUR_S SAIDA.mp4   com GAMEPLAY_RUN=/pasta/do/run (usa RUN/jogo, RUN/tmp, RUN/work)
"""
from __future__ import annotations

import http.server
import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(os.environ.get("GAMEPLAY_RUN") or "/workspace/entrega/canal-auto/2026-11-21-dino")
JOGO = ROOT / "jogo"
TMP = ROOT / "tmp"
EVT = ROOT / "work" / "eventos.jsonl"
FFMPEG = os.environ.get("FFMPEG", "/home/box/tools/bin/ffmpeg")
CHROME = os.environ.get("CHROME", "google-chrome")
DISPLAY = os.environ.get("GAMEPLAY_DISPLAY", os.environ.get("DINO_DISPLAY", ":42"))
W, H, FPS = 1920, 1080, 30

def free_port() -> int:
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

class Handler(http.server.SimpleHTTPRequestHandler):
    events: list = []
    lock = threading.Lock()

    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(JOGO), **k)

    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        if self.path.startswith("/favicon.ico"):
            self.send_response(204); self.end_headers(); return
        return super().do_GET()

    def do_POST(self):
        if self.path != "/evento":
            self.send_error(404); return
        n = int(self.headers.get("Content-Length", "0") or 0)
        raw = self.rfile.read(n)
        try:
            ev = json.loads(raw.decode("utf-8"))
        except Exception:
            ev = {"event": "bad", "raw": raw.decode("utf-8", "replace")}
        ev["_wall"] = time.time()
        with self.lock:
            Handler.events.append(ev)
            EVT.parent.mkdir(parents=True, exist_ok=True)
            with EVT.open("a", encoding="utf-8") as f:
                f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        self.send_response(204); self.end_headers()
        evn = ev.get("event")
        if evn in ("start", "crash", "restart", "ready", "error"):
            print(f"  evento {evn} t={ev.get('t')} tentativa={ev.get('attempt')} score={ev.get('score')} recorde={ev.get('high')} nível={ev.get('level')}", flush=True)

def main():
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 620.0
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else TMP / "bruto.mp4"
    TMP.mkdir(parents=True, exist_ok=True)
    if EVT.exists():  # nunca apaga: guarda a gravação anterior com carimbo
        EVT.rename(EVT.with_name(f"eventos.anterior-{time.strftime('%Y%m%d-%H%M%S')}.jsonl"))
    port = free_port()
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{port}/studio.html"
    print(f"servindo {url}  duração={dur}s", flush=True)

    env = os.environ.copy()
    env["DISPLAY"] = DISPLAY
    xvfb = subprocess.Popen(
        ["Xvfb", DISPLAY, "-screen", "0", f"{W}x{H}x24", "-ac", "-nolisten", "tcp"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    time.sleep(0.4)
    subprocess.run(["xsetroot", "-solid", "#f3f3f3"], env=env, check=False)
    profile = TMP / "chrome-profile"
    default = profile / "Default"
    default.mkdir(parents=True, exist_ok=True)
    prefs = {
        "translate": {"enabled": False},
        "intl": {"accept_languages": "pt-BR,pt,en-US,en"},
        "browser": {"has_seen_welcome_page": True, "check_default_browser": False},
        "profile": {"default_content_setting_values": {"translate": 2}},
        "translate_whitelists": {},
    }
    (default / "Preferences").write_text(json.dumps(prefs), encoding="utf-8")
    chrome_cmd = [
        CHROME,
        f"--user-data-dir={profile}",
        "--no-first-run", "--no-default-browser-check", "--disable-sync",
        "--disable-features=Translate,TranslateUI,OverlayScrollbar,LanguageDetection",
        "--disable-translate", "--lang=pt-BR",
        "--disable-infobars", "--disable-session-crashed-bubble",
        "--hide-scrollbars", "--disable-notifications",
        "--disable-background-networking", "--disable-component-update",
        "--noerrdialogs", "--disable-hang-monitor",
        f"--window-size={W},{H}", "--window-position=0,0",
        "--kiosk", f"--app={url}",
        "--autoplay-policy=no-user-gesture-required",
        "--no-sandbox", "--disable-dev-shm-usage",
        "--disable-gpu", "--disable-software-rasterizer",
        "--force-device-scale-factor=1",
        "--start-fullscreen",
    ]
    chrome = subprocess.Popen(chrome_cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # espera o jogo ficar pronto (evento ready/start) até 20s
    t_wait = time.time()
    while time.time() - t_wait < 20:
        with Handler.lock:
            evs = list(Handler.events)
        if any(e.get("event") in ("ready", "start") for e in evs):
            break
        if chrome.poll() is not None:
            print("ERRO: Chrome saiu cedo", chrome.returncode, flush=True)
            xvfb.kill(); httpd.shutdown(); sys.exit(1)
        time.sleep(0.2)
    time.sleep(0.6)
    subprocess.run(["xdotool", "mousemove", "--", str(W-1), str(H-1)], env=env, check=False)

    rec = TMP / "bruto.partial.mp4"
    ff = subprocess.Popen([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "x11grab", "-video_size", f"{W}x{H}", "-framerate", str(FPS),
        "-i", DISPLAY,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
        "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart",
        str(rec),
    ])
    print("gravando...", flush=True)
    t0 = time.time()
    try:
        while True:
            elapsed = time.time() - t0
            if elapsed >= dur:
                break
            if ff.poll() is not None:
                print("ERRO: ffmpeg saiu", ff.returncode, flush=True)
                break
            if chrome.poll() is not None:
                print("AVISO: Chrome saiu no meio", chrome.returncode, flush=True)
                break
            # teto de disco na pasta do projeto
            used = sum(p.stat().st_size for p in ROOT.rglob("*") if p.is_file())
            if used > 1.4 * 1024**3:
                print("PARADA: pasta passou de 1.4 GB", used, flush=True)
                break
            if int(elapsed) % 30 == 0 and int(elapsed) > 0:
                with Handler.lock:
                    last = Handler.events[-1] if Handler.events else {}
                print(f"  {int(elapsed)}s  recorde={last.get('high')} tentativa={last.get('attempt')} arquivo={rec.stat().st_size if rec.exists() else 0}", flush=True)
                time.sleep(1.1)
            else:
                time.sleep(0.3)
    finally:
        if ff.poll() is None:
            ff.send_signal(signal.SIGINT)
            try:
                ff.wait(timeout=15)
            except subprocess.TimeoutExpired:
                ff.kill()
        for p in (chrome, xvfb):
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.kill()
        httpd.shutdown()

    if rec.exists() and rec.stat().st_size > 1000:
        rec.replace(out)
        print("ok", out, "bytes", out.stat().st_size, flush=True)
    else:
        print("ERRO: gravação vazia", flush=True)
        sys.exit(2)

    with Handler.lock:
        evs = list(Handler.events)
    resumo = {
        "eventos": len(evs),
        "high": max((e.get("high") or e.get("score") or 0) for e in evs) if evs else 0,
        "tentativas": max((e.get("attempt") or 0) for e in evs) if evs else 0,
        "dur_s": dur,
        "saida": str(out),
    }
    (ROOT / "work" / "resumo_gravacao.json").write_text(json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")
    print("resumo", resumo, flush=True)

if __name__ == "__main__":
    main()
