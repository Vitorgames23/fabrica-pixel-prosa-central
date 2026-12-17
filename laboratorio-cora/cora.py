"""Ensaio CORA: avalia evidências locais, sem editar mídia, estado ou fila."""
import argparse
import json
import re
from pathlib import Path

HASH = re.compile(r"[0-9a-f]{64}\Z")
GROUPS = {"pausa_intencional", "silencio_acidental", "voz_duplicada", "video_repetido"}

def digest(value):
    if not isinstance(value, str) or not HASH.fullmatch(value):
        raise ValueError("SHA-256 inválido")
    return value

def spans(values):
    if not isinstance(values, list):
        raise ValueError("intervalos inválidos")
    for pair in values:
        if not isinstance(pair, list) or len(pair) != 2 or any(type(n) is not int for n in pair):
            raise ValueError("intervalo inválido")
        if not 0 <= pair[0] < pair[1]:
            raise ValueError("intervalo inválido")
    return values

def overlap(a, b):
    return max(a[0], b[0]) < min(a[1], b[1])

def diagnose(e):
    if not isinstance(e, dict):
        raise ValueError("evidência inválida")
    protected, gaps, cuts = (spans(e[k]) for k in ("pausas_protegidas_ms", "silencios_ms", "cortes_propostos_ms"))
    voice = e["faixas_voz_sha256"]
    history, topics = e["videos_anteriores_sha256"], e["temas_anteriores"]
    theme = e["chave_tema"]
    if not all(isinstance(x, list) for x in (voice, history, topics)):
        raise ValueError("listas de evidências inválidas")
    if not isinstance(theme, str) or not theme.strip() or any(not isinstance(t, str) or not t.strip() for t in topics):
        raise ValueError("tema inválido")
    voice, history = [digest(x) for x in voice], [digest(x) for x in history]
    video = digest(e["video_sha256"])
    review = e["revisao_voz_na_mixagem"]
    if review not in ("sem_duplicacao", "duplicacao", "inconclusiva"):
        raise ValueError("revisão de mixagem inválida")
    findings = set()
    if any(overlap(p, c) for p in protected for c in cuts):
        findings.add("CORTE_EM_PAUSA_PROTEGIDA")
    if any(not any(p[0] <= g[0] and g[1] <= p[1] for p in protected) for g in gaps):
        findings.add("SILENCIO_NAO_JUSTIFICADO")
    if len(voice) != len(set(voice)) or review == "duplicacao":
        findings.add("VOZ_DUPLICADA")
    if review == "inconclusiva" or not voice:
        findings.add("VOZ_REQUER_REVISAO")
    if video in history or theme.strip().casefold() in {t.strip().casefold() for t in topics}:
        findings.add("VIDEO_OU_TEMA_REPETIDO")
    return {"sinais": sorted(findings), "acao": "reter_para_revisao" if findings else "sem_sinais_neste_ensaio"}

def compare(cases):
    """Compara dois diagnósticos no mesmo conjunto fechado; nunca promove."""
    if not isinstance(cases, list) or not cases:
        raise ValueError("casos ausentes")
    ids, groups, details = set(), set(), []
    for row in cases:
        ident, group, expected = row["id"], row["grupo"], row["esperado"]
        if not isinstance(ident, str) or not ident or ident in ids or group not in GROUPS:
            raise ValueError("id duplicado ou grupo inválido")
        if not isinstance(expected, list) or not all(isinstance(x, str) for x in expected):
            raise ValueError("gabarito inválido")
        ids.add(ident)
        groups.add(group)
        target = sorted(set(expected))
        base, candidate = (diagnose(row[k])["sinais"] for k in ("base", "candidato"))
        details.append({"id": ident, "grupo": group, "base_correta": base == target,
                        "candidato_correto": candidate == target,
                        "base_sinais": base, "candidato_sinais": candidate})
    regressions = [r["id"] for r in details if r["base_correta"] and not r["candidato_correto"]]
    fixes = [r["id"] for r in details if not r["base_correta"] and r["candidato_correto"]]
    eligible = groups == GROUPS and bool(fixes) and not regressions and all(r["candidato_correto"] for r in details)
    return {"escopo": "ensaio_isolado", "casos": details, "regressoes": regressions,
            "melhorias": fixes, "resultado": "candidato_para_revisao" if eligible else "reter",
            "ativar_producao": False, "publicar": False}

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("modo", choices=("diagnostico", "comparar"))
    cli.add_argument("json", type=Path)
    args = cli.parse_args()
    try:
        data = json.loads(args.json.read_text(encoding="utf-8"))
        report = (diagnose if args.modo == "diagnostico" else compare)(data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        cli.exit(2, f"Dados retidos: {exc}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
