#!/home/box/tools/yt-api-venv/bin/python
"""Autoriza um canal YouTube pela API. Uso: autorizar.py <perfil>  (pixel|anime|manga)"""
import sys, os
from google_auth_oauthlib.flow import InstalledAppFlow
perfil = sys.argv[1] if len(sys.argv) > 1 else "pixel"
D = "/workspace/entrega/youtube-api"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.force-ssl",
          "https://www.googleapis.com/auth/youtube.readonly"]
flow = InstalledAppFlow.from_client_secrets_file(f"{D}/client_secret.json", SCOPES)
creds = flow.run_local_server(host="localhost", port=int(os.environ.get("YT_PORT","8791")), open_browser=False,
    authorization_prompt_message="URL: {url}", success_message="Autorizado! Pode fechar esta aba e devolver a tela.",
    prompt="consent", access_type="offline")
p = f"{D}/token_{perfil}.json"
with open(p, "w") as f: f.write(creds.to_json())
os.chmod(p, 0o600)
print("TOKEN_SALVO", p)
