#!/usr/bin/env python3
"""Dicionário de pronúncia pt-BR para o TTS (edge-tts Antonio / voz-natural).

Aplica reescrita FONÉTICA só no texto enviado ao TTS. A grafia do roteiro,
das legendas e dos títulos permanece a original (Rockstar, Tom Petty, etc.).

Uso:
    from pronuncia import para_tts
    audio_text = para_tts(fala_do_roteiro)
"""
from __future__ import annotations
import re

# Versão incluída no hash da voz: suba quando o dicionário mudar.
VERSAO = "2026-11-15.1"

# Ordem: frases/nomes longos primeiro, para não quebrar compostos.
# Valores pensados para o neural pt-BR-AntonioNeural (ortografia aproximada).
_PARES: list[tuple[str, str]] = [
    (r"Grand Theft Auto VI", "Grând Theft Auto seis"),
    (r"Grand Theft Auto 6", "Grând Theft Auto seis"),
    (r"Grand Theft Auto", "Grând Theft Auto"),
    (r"GTA\s*VI", "G T A seis"),
    (r"GTA\s*6", "G T A seis"),
    (r"Rockstar Games", "Róqui Stár Games"),
    (r"Rockstar", "Róqui Stár"),
    (r"Love Is A Long Road", "Lóv iz ã Long Rôud"),
    (r"Thomas Earl Petty", "Tômas Érl Péti"),
    (r"Tom Petty", "Tom Péti"),
    (r"Michael W\.?\s*Campbell", "Máicol Dábliu Cámpbel"),
    (r"PlayStation\s*5", "Pleisteixon cinco"),
    (r"PlayStation", "Pleisteixon"),
    (r"Nintendo", "Nintendou"),
    (r"Minecraft", "Maicréfte"),
    (r"Roblox", "Róblox"),
    (r"YouTube", "Iutúbi"),
    (r"Xbox", "Équisbox"),
    (r"NPC", "N P C"),
    (r"NPCs", "N P Cês"),
]


def para_tts(texto: str) -> str:
    """Devolve o texto com nomes em inglês reescritos para o TTS pt-BR."""
    if not texto:
        return texto
    out = texto
    for pat, sub in _PARES:
        out = re.sub(pat, sub, out, flags=re.IGNORECASE)
    return out


def aplicar_frases(frases: list[str]) -> list[str]:
    return [para_tts(f) for f in frases]
