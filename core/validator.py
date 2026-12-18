"""Kural tabanlı (LLM'den bağımsız) yapısal doğrulama modülü.

Bu modül yalnızca otomatik denetlenebilen YAPISAL kuralları kontrol eder. Teknolojik ve
anlamsal tutarlılığın tamamını doğrulayamaz; kural 11 yalnızca tanımlı teknoloji
listesine dayalı bir UYARI üretir. Anlamsal değerlendirme Critic ajanına aittir.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass

from config import MAX_INTERVENTIONS_PER_BRANCH, SOURCES_DIR
from core.decision_tree import DecisionTree
from core.schemas import IMPACT_CATEGORIES, TimelineEvent, ValidationIssue, ValidationReport
from core.state import SimulationNode

RULES = {
    "R1": "Kronolojik sıra",
    "R2": "Müdahale öncesi kayıtların korunması",
    "R3": "Geçerli kaynak kimliği",
    "R4": "Zorunlu alanlar",
    "R5": "Geçerli ebeveyn düğüm",
    "R6": "Önceki kararların korunması",
    "R7": "Nedensel bağlantı hedefleri",
    "R8": "Simülasyon derinliği",
    "R9": "Tarih aralığı",
    "R10": "Tekrar eden olaylar",
    "R11": "Teknoloji kısıtları (uyarı)",
    "R12": "Varsayımsal olayın gerçek tarih olarak işaretlenmemesi",
}


@dataclass
class TechRule:
    name: str
    earliest_year: int
    patterns: list[re.Pattern]


def load_tech_rules() -> tuple[list[TechRule], int]:
    d = json.loads((SOURCES_DIR / "tech_constraints.json").read_text(encoding="utf-8"))
    rules = [TechRule(t["name"], int(t["earliest_year"]),
                      [re.compile(r"(?<!\w)" + term, re.IGNORECASE) for term in t["terms"]])
             for t in d["technologies"]]
    return rules, int(d["_meta"].get("tolerance_years", 10))


def _norm_title(s: str) -> str:
    return re.sub(r"\W+", " ", s.lower()).strip()


class RuleValidator:
    def __init__(self, valid_source_ids: set[str]):
        self.valid_source_ids = valid_source_ids
        self.tech_rules, self.tech_tolerance = load_tech_rules()

    def validate(self, node: SimulationNode, tree: DecisionTree, real_events: list[TimelineEvent]) -> ValidationReport:
        issues: list[ValidationIssue] = []
        add = lambda rule, msg, target="", sev="error": issues.append(  # noqa: E731
            ValidationIssue(rule=rule, severity=sev, message=msg, target=target))
        tl = node.timeline
        by_id = {e.id: e for e in tl}
        parent = tree.nodes.get(node.parent_id) if node.parent_id else None
        iv_year = node.intervention_year
        new_events = [e for e in tl if parent is None or e.id not in {p.id for p in parent.timeline}]

        # R1 kronolojik sıra
        years = [e.year for e in tl]
        if years != sorted(years):
            add("R1", "Zaman çizelgesi kronolojik sırada değil.")
        for link in node.causal_links:
            c, ef = by_id.get(link.cause_id), by_id.get(link.effect_id)
            if c and ef and c.year > ef.year:
                add("R1", f"Sonuç ({ef.year}) nedenden ({c.year}) önce.", f"{link.cause_id}->{link.effect_id}")
        for e in tl:
            for cid in e.caused_by:
                c = by_id.get(cid)
                if c and c.year > e.year:
                    add("R1", f"'{e.title}' nedeni olan olaydan önce gerçekleşiyor.", e.id)

        # R2 müdahale öncesi kayıtlar değişmemeli
        if parent is not None and iv_year is not None:
            for pe in parent.timeline:
                if pe.year < iv_year:
                    ce = by_id.get(pe.id)
                    if ce is None or (ce.year, ce.title, ce.kind, ce.description) != (pe.year, pe.title, pe.kind, pe.description):
                        add("R2", f"Müdahale yılından ({iv_year}) önceki kayıt değiştirildi veya silindi: {pe.title}", pe.id)
            for e in new_events:
                if e.kind == "hypothetical" and e.year < iv_year:
                    add("R2", f"Varsayımsal olay müdahale yılından önce ({e.year} < {iv_year}).", e.id)

        # R3 kaynak kimlikleri
        referenced = set(node.source_ids)
        for e in tl:
            referenced.update(e.source_ids)
        for sid in sorted(referenced):
            if sid not in self.valid_source_ids:
                add("R3", f"Geçersiz kaynak kimliği: {sid}", sid)

        # R4 zorunlu alanlar
        if node.parent_id is not None and not (node.intervention or "").strip():
            add("R4", "Müdahale metni boş.")
        for e in tl:
            if not e.title.strip() or not e.description.strip():
                add("R4", "Olay başlığı/açıklaması boş.", e.id)
            if e.kind == "hypothetical" and not e.rationale.strip():
                add("R4", "Varsayımsal olayın nedensel açıklaması yok.", e.id)
        if node.parent_id is not None:
            cats = {c.get("category") for c in node.consequences}
            missing = [c for c in IMPACT_CATEGORIES if c not in cats]
            if missing:
                add("R4", f"Etki analizi eksik kategoriler: {', '.join(missing)}", sev="warning")
            if len(node.suggested_interventions) != 3:
                add("R4", f"Öneri sayısı 3 olmalı (bulunan {len(node.suggested_interventions)}).", sev="warning")
            if not any(e.kind == "hypothetical" for e in new_events):
                add("R4", "Senaryo hiç varsayımsal olay üretmedi.")

        # R5 ebeveyn
        if node.parent_id is not None:
            if parent is None:
                add("R5", f"Ebeveyn düğüm bulunamadı: {node.parent_id}")
            elif parent.simulation_id != node.simulation_id:
                add("R5", "Ebeveyn başka simülasyona ait.")
            elif node.depth != parent.depth + 1:
                add("R5", "Derinlik ebeveyn ile tutarsız.")
            if parent is not None and parent.intervention_year is not None and iv_year is not None \
                    and iv_year < parent.intervention_year:
                add("R5", "Yeni müdahale yılı önceki müdahaleden önce olamaz.")

        # R6 önceki kararlar
        if parent is not None:
            expected = parent.decision_history + [node.intervention or ""]
            if node.decision_history != expected:
                add("R6", "Karar geçmişi önceki kararları korumuyor.")
            for pe in parent.timeline:
                if pe.kind == "intervention" and pe.id not in by_id:
                    add("R6", f"Önceki müdahale olayı kayboldu: {pe.title}", pe.id)

        # R7 nedensel bağlantı hedefleri
        for link in node.causal_links:
            for end in (link.cause_id, link.effect_id):
                if end not in by_id:
                    add("R7", f"Nedensel bağlantı mevcut olmayan düğüme işaret ediyor: {end}", end)
        for e in tl:
            for cid in e.caused_by:
                if cid not in by_id:
                    add("R7", f"caused_by mevcut olmayan olaya işaret ediyor: {cid}", e.id)
            if e.kind == "hypothetical" and not e.caused_by:
                add("R7", "Varsayımsal olayın nedeni belirtilmemiş.", e.id)

        # R8 derinlik
        if node.depth > MAX_INTERVENTIONS_PER_BRANCH:
            add("R8", f"Derinlik sınırı aşıldı ({node.depth} > {MAX_INTERVENTIONS_PER_BRANCH}).")

        # R9 tarih aralığı
        if node.window_start is not None and node.window_end is not None:
            for e in tl:
                if e.kind in ("hypothetical", "intervention") and not (node.window_start <= e.year <= node.window_end):
                    add("R9", f"{e.year} yılı izin verilen aralık dışında ({node.window_start}–{node.window_end}).", e.id)

        # R10 tekrarlar
        seen_ids, seen_keys = set(), set()
        for e in tl:
            if e.id in seen_ids:
                add("R10", f"Tekrar eden olay kimliği: {e.id}", e.id)
            seen_ids.add(e.id)
            key = (e.year, _norm_title(e.title))
            if key in seen_keys:
                add("R10", f"Aynı yıl ve başlıkla tekrar eden olay: {e.title}", e.id, sev="warning")
            seen_keys.add(key)

        # R11 teknoloji kısıtları (yalnızca uyarı)
        for e in new_events:
            if e.kind != "hypothetical":
                continue
            text = f"{e.title} {e.description}"
            for tr in self.tech_rules:
                if e.year < tr.earliest_year - self.tech_tolerance and any(p.search(text) for p in tr.patterns):
                    add("R11", f"'{tr.name}' gerçek tarihte ~{tr.earliest_year} yılında ortaya çıktı; {e.year} için "
                               f"açıklama gerekir: {e.title}", e.id, sev="warning")

        # R12 varsayımsal olay gerçek tarih olarak işaretlenmemeli
        real_by_id = {r.id: r for r in real_events}
        for e in tl:
            if e.kind == "historical":
                r = real_by_id.get(e.id)
                if r is None or (r.year, r.title) != (e.year, e.title) or not e.source_ids:
                    add("R12", f"Gerçek tarih olarak işaretlenen olay bilgi tabanında yok: {e.title}", e.id)
        for e in new_events:
            if e.kind == "historical":
                add("R12", f"Yeni üretilen olay 'historical' olarak işaretlenmiş: {e.title}", e.id)

        errors = [i for i in issues if i.severity == "error"]
        return ValidationReport(passed=not errors, checks_run=list(RULES), issues=issues)
