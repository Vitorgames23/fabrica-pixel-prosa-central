"""Avaliação editorial por coortes, sem escrita, rede ou aplicação automática.

Dados reais e autorizados devem ser fornecidos pelo coletor. Este módulo não
presume métricas ausentes nem retreina modelos. Retorna apenas recomendações.
"""
from __future__ import annotations
import math
from statistics import median

AGES = (24, 72, 168)
MIN_VIDEOS = 5
MIN_VIEWS = 200
MIN_CHANGE = 0.05

def number(v):
    return type(v) in (int, float) and math.isfinite(v)

def evaluate(rows, channel, format_name, age_hours, baseline, candidate):
    """Rows: video_id, canal, formato, age_hours, variant, views,
    retention (0..1), qc_ok. Each snapshot uses the same age bucket.
    Baseline/candidate are identifiers for a single controlled editorial change.
    """
    if age_hours not in AGES or baseline == candidate:
        raise ValueError("invalid cohort comparison")
    cohorts = {baseline: {}, candidate: {}}
    seen = {}
    conflicting = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        if (row.get("canal"), row.get("formato"), row.get("age_hours")) != (channel, format_name, age_hours):
            continue
        group = row.get("variant")
        if not isinstance(group, str) or group not in cohorts:
            continue
        vid = row.get("video_id")
        views, ret = row.get("views"), row.get("retention")
        if not isinstance(vid, str) or not vid or row.get("qc_ok") is not True:
            continue
        if not number(views) or views < MIN_VIEWS or not number(ret) or not 0 <= ret <= 1:
            continue
        sample = (group, views, ret)
        if vid in seen and seen[vid] != sample:
            conflicting.add(vid)
        else:
            seen[vid] = sample
    for vid, (group, views, ret) in seen.items():
        if vid not in conflicting:
            cohorts[group][vid] = ret
    a, b = list(cohorts[baseline].values()), list(cohorts[candidate].values())
    result = {"canal": channel, "formato": format_name, "age_hours": age_hours,
              "baseline_n": len(a), "candidate_n": len(b), "conflicts": len(conflicting),
              "decision": "insufficient_evidence", "auto_apply": False}
    if min(len(a), len(b)) < MIN_VIDEOS:
        return result
    ma, mb = median(a), median(b)
    delta = mb - ma
    result.update(baseline_retention=round(ma, 4), candidate_retention=round(mb, 4),
                  delta_pp=round(delta * 100, 2))
    # Descriptive pilot, not causal proof or statistical significance.
    if delta >= MIN_CHANGE:
        result["decision"] = "recommend_review_candidate"
    elif delta <= -MIN_CHANGE:
        result["decision"] = "recommend_review_rollback"
    else:
        result["decision"] = "no_clear_difference"
    return result
