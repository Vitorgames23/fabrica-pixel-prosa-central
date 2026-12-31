#!/usr/bin/env python3
"""Read-only diagnostics for the Pixel Prosa GitHub/box handoff."""
from __future__ import annotations
import argparse, json
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BRT = timezone(timedelta(hours=-3))
CHANNELS = ("pixel", "anime", "manga")


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None


def classify_box(snapshot, now=None):
    now = now or datetime.now(BRT)
    if not isinstance(snapshot, dict):
        return {"state": "UNKNOWN", "reason": "snapshot ausente ou inválido"}
    raw = snapshot.get("quando") or snapshot.get("timestamp") or snapshot.get("updated_at")
    if not isinstance(raw, str):
        return {"state": "UNKNOWN", "reason": "timestamp de pulso ausente; data do canal não é heartbeat"}
    try:
        stamp = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError("timezone ausente")
        age = (now - stamp.astimezone(BRT)).total_seconds()
    except (ValueError, TypeError):
        return {"state": "UNKNOWN", "reason": "timestamp inválido"}
    if age < -300:
        return {"state": "UNKNOWN", "reason": "timestamp no futuro"}
    if age > 900:
        return {"state": "STALE", "age_seconds": int(age), "reason": "pulso do box acima de 15 minutos"}
    return {"state": "FRESH", "age_seconds": max(0, int(age)), "reason": "pulso recente"}


def inspect(root=ROOT, now=None):
    root = Path(root)
    active = read_json(root / "estado/canal-dia/ATIVO.json") or {}
    status = read_json(root / "estado/status.json")
    box_overall = classify_box(status, now)
    boxes = {}
    for c in CHANNELS:
        snap = read_json(root / f"estado/canal-dia-box/{c}.json")
        boxes[c] = {
            "heartbeat": classify_box(snap, now),
            "reported_code": snap.get("ec") if isinstance(snap, dict) else None,
            "box_producing": snap.get("box_produzindo") if isinstance(snap, dict) else None,
            "active_in_github": active.get(c) is True,
        }
    return {
        "schema": 1,
        "generated_at": (now or datetime.now(BRT)).isoformat(timespec="seconds"),
        "mode": "read_only",
        "production_mutated": False,
        "publication_attempted": False,
        "box_overall": box_overall,
        "channels": boxes,
        "findings": [
            "Status do box só é confiável quando o heartbeat tem timestamp com fuso e idade <= 900 s.",
            "Resultado success do workflow de produção não significa vídeo produzido; conferir etapas skipped.",
            "Não ativar canais, alterar ATIVO.json ou ignorar bloqueios por causa deste diagnóstico.",
        ],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()
    result = inspect()
    out = json.dumps(result, ensure_ascii=False, indent=2)
    if args.json:
        args.json.write_text(out + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
