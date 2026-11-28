"""Perfis de canal da Fábrica (15/11/2026, atualização grande).

CANAL=pixel (padrão) | anime | manga  ->  perfis/<id>.json
Uso em Python:  from perfil import carregar; p = carregar()   (lê $CANAL)
Variáveis de ambiente sobrescrevem o perfil quando definidas (o canal-rodar exporta):
  CANAL_DUR_MIN, CANAL_DUR_MAX, CANAL_TAM_MB_ALVO, CANAL_TAM_MB_MAX, CANAL_SELO
"""
from __future__ import annotations
import json, os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PERFIS = ROOT / "perfis"
PADRAO = "pixel"


def ids():
    return sorted(p.stem for p in PERFIS.glob("*.json"))


def carregar(cid: str | None = None) -> dict:
    cid = (cid or os.environ.get("CANAL") or PADRAO).strip().lower()
    f = PERFIS / f"{cid}.json"
    if not f.is_file():
        raise SystemExit(f"perfil de canal desconhecido: {cid!r} (existem: {', '.join(ids())})")
    p = json.loads(f.read_text(encoding="utf-8"))
    env = os.environ
    for k, envk, conv in (("dur_min", "CANAL_DUR_MIN", float), ("dur_max", "CANAL_DUR_MAX", float),
                          ("tamanho_mb_alvo", "CANAL_TAM_MB_ALVO", float), ("tamanho_mb_max", "CANAL_TAM_MB_MAX", float),
                          ("selo", "CANAL_SELO", str)):
        if env.get(envk):
            p[k] = conv(env[envk])
    # limite duro do YouTube Shorts: nunca >= 180 s
    p["dur_max"] = min(float(p.get("dur_max", 175.5)), 178.0)
    return p
