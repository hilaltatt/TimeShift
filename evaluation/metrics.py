"""Otomatik metrikler. Formüller EVALUATION_PROTOCOL.md'de açıklanmıştır.

Bu metrikler YAPISAL/DOĞRULANABİLİR özellikleri ölçer; alternatif tarihin "gerçekleşme
olasılığını" ölçmez. İnsan değerlendirmesi ayrı bir CSV ile toplanır (human_eval_template.csv).
"""
from __future__ import annotations

import re

from core.schemas import ValidationReport
from core.state import SimulationNode

_TOK = re.compile(r"[a-zçğıöşü0-9]{4,}", re.IGNORECASE)
_YEAR = re.compile(r"\b(1[0-9]{3}|20[0-2][0-9])\b")


def chronological_consistency(node: SimulationNode) -> float:
    """Kronolojik olarak tutarlı varsayımsal olay oranı:
    olay yılı ∈ [müdahale yılı, pencere sonu] VE her nedeni kendisinden önce/aynı yılda."""
    by_id = {e.id: e for e in node.timeline}
    hyp = [e for e in node.timeline if e.kind == "hypothetical" and e.id not in _prior_ids(node)]
    if not hyp:
        return 0.0
    ok = 0
    for e in hyp:
        in_window = node.intervention_year <= e.year <= (node.window_end or 10 ** 6)
        causes_ok = all(c in by_id and by_id[c].year <= e.year for c in e.caused_by)
        ok += int(in_window and causes_ok)
    return ok / len(hyp)


def _prior_ids(node: SimulationNode) -> set[str]:
    return {e.id for e in node.timeline if e.year < (node.intervention_year or 0)}


def source_id_validity(node: SimulationNode, valid: set[str]) -> float | None:
    hist = (node.agent_outputs or {}).get("historian") or {}
    ids = [s for k in ("causes", "consequences", "verified_facts") for cl in hist.get(k, []) for s in cl["source_ids"]]
    ids += [s for e in node.timeline for s in e.source_ids]
    return None if not ids else sum(s in valid for s in ids) / len(ids)


def source_support_rate(node: SimulationNode, chunk_text: dict[str, str], min_overlap: int = 2) -> float | None:
    """Kaynakların iddiayı destekleme oranı (sözcüksel vekil ölçü): iddianın, atıf yaptığı parçalardan biriyle
    en az `min_overlap` içerik kelimesi paylaşması VE iddiada geçen yılların parçada da geçmesi.
    Türkçe iddia – İngilizce kaynak durumunda kelime örtüşmesi düşük kalabilir; bu nedenle insan
    değerlendirmesiyle birlikte raporlanmalıdır."""
    hist = (node.agent_outputs or {}).get("historian") or {}
    claims = [cl for k in ("causes", "consequences", "verified_facts") for cl in hist.get(k, [])]
    if not claims:
        return None
    sup = 0
    for cl in claims:
        ctoks = {t.lower() for t in _TOK.findall(cl["claim"])}
        cyears = set(_YEAR.findall(cl["claim"]))
        for sid in cl["source_ids"]:
            txt = chunk_text.get(sid, "")
            ttoks = {t.lower() for t in _TOK.findall(txt)}
            if len(ctoks & ttoks) >= min_overlap and cyears <= set(_YEAR.findall(txt)):
                sup += 1
                break
    return sup / len(claims)


def decision_preservation(report: ValidationReport) -> float:
    return 0.0 if any(i.rule in ("R2", "R6") and i.severity == "error" for i in report.issues) else 1.0


def causal_consistency(node: SimulationNode) -> float:
    """Açıklanmış ve geçerli nedensel bağlantıya sahip varsayımsal olay oranı."""
    by_id = {e.id: e for e in node.timeline}
    hyp = [e for e in node.timeline if e.kind == "hypothetical" and e.id not in _prior_ids(node)]
    if not hyp:
        return 0.0
    ok = sum(1 for e in hyp if e.caused_by and e.rationale.strip()
             and all(c in by_id and by_id[c].year <= e.year for c in e.caused_by))
    return ok / len(hyp)


def rule_error_count(report: ValidationReport) -> int:
    return len(report.errors)


def compute_all(node: SimulationNode, report: ValidationReport, valid: set[str], chunk_text: dict[str, str]) -> dict:
    return {
        "chronological_consistency": round(chronological_consistency(node), 4),
        "source_id_validity": source_id_validity(node, valid),
        "source_support_rate": source_support_rate(node, chunk_text),
        "decision_preservation": decision_preservation(report),
        "causal_consistency": round(causal_consistency(node), 4),
        "rule_errors_final": rule_error_count(report),
        "rule_passed": int(report.passed),
    }
