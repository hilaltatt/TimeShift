"""Deterministik MockLLM – API çağrısı yapmaz.

- mode="test": otomatik testler için. Hata enjeksiyonu (faults) destekler.
- mode="demo": arayüz tanıtımı için şablon tabanlı ÖRNEK çıktı üretir.

Bu çıktılar gerçek yapay zekâ çıkarımı DEĞİLDİR; her metin "[ÖRNEK]" veya "[TEST]"
etiketi taşır ve akademik metriklere dahil edilmez (is_real_inference=False).
"""
from __future__ import annotations

import json
from typing import Type

from pydantic import BaseModel

from core.llm_client import BaseLLM, LLMOutputError, LLMResult, parse_structured
from core.schemas import (
    IMPACT_CATEGORIES, IMPACT_LABELS_TR, BaselineOutput, CausalLink, CriticIssue, CriticOutput,
    DivergencePoint, HistorianOutput, ImpactItem, ImpactOutput, ScenarioOutput, SourcedClaim,
    SuggestedIntervention, TimelineEvent,
)


class MockLLM(BaseLLM):
    is_real_inference = False

    def __init__(self, mode: str = "test", faults: dict[str, int] | None = None):
        self.mode = mode
        self.model_name = "mock-deterministic"
        self.tag = "[ÖRNEK]" if mode == "demo" else "[TEST]"
        self.faults = dict(faults or {})
        self.calls: list[str] = []

    def _fault(self, name: str) -> bool:
        if self.faults.get(name, 0) > 0:
            self.faults[name] -= 1
            return True
        return False

    def generate(self, agent: str, system: str, prompt: str, schema: Type[BaseModel],
                 context: dict | None = None) -> LLMResult:
        self.calls.append(agent)
        ctx = context or {}
        if self._fault("invalid_json"):
            # Bozuk JSON senaryosu: parse_structured kontrollü hata üretir
            parse_structured('{"broken": ', schema)
        builders = {
            "HistorianOutput": self._historian,
            "ScenarioOutput": self._scenario,
            "ImpactOutput": self._impact,
            "CriticOutput": self._critic,
            "BaselineOutput": self._baseline,
        }
        if schema.__name__ not in builders:
            raise LLMOutputError(f"MockLLM bu şemayı tanımıyor: {schema.__name__}")
        obj = builders[schema.__name__](ctx)
        text = obj.model_dump_json()
        return LLMResult(parsed=schema.model_validate_json(text), raw_text=text, attempts=1,
                         meta={"mock": True, "mode": self.mode})

    # ------------------------------------------------------------ agents
    def _historian(self, c: dict) -> HistorianOutput:
        chunks = c.get("retrieved", [])
        year = c.get("event_year", 0)
        def claim(ch):
            return SourcedClaim(claim=f"{ch.get('title_tr') or ch['title']}: {ch['text'][:220]}",
                                source_ids=[ch["source_id"]])
        before = [claim(ch) for ch in chunks if ch["start_year"] < year]
        after = [claim(ch) for ch in chunks if ch["start_year"] > year]
        same = [claim(ch) for ch in chunks if ch["start_year"] == year]
        return HistorianOutput(
            background=f"{self.tag} {c.get('event_name', '')} ({year}) için bilgi tabanından "
                       f"{len(chunks)} kaynak parçası getirildi. Bu metin şablondur; gerçek LLM özeti değildir.",
            causes=before or same[:1],
            consequences=after or same[1:2],
            key_actors=list(c.get("actors", []))[:5],
            technology_context=f"{self.tag} Dönemin teknolojik koşulları kaynak parçalarında belirtildiği kadarıyla dikkate alınmalıdır.",
            divergence_point=DivergencePoint(year=c.get("intervention_year", year),
                                             description=f"{self.tag} Müdahale noktası: {c.get('intervention', '')[:120]}"),
            verified_facts=same or [claim(ch) for ch in chunks[:2]],
            uncertainties=[f"{self.tag} Şablon çıktısı; kaynaklarda bulunmayan ayrıntılar belirsizdir."],
        )

    def _scenario(self, c: dict) -> ScenarioOutput:
        y0 = int(c["intervention_year"])
        end = int(c.get("window_end", y0 + 50))
        prefix = c.get("id_prefix", "n")
        iv_id = c.get("intervention_event_id", "iv")
        iv = c.get("intervention", "müdahale")[:80]
        offsets = [(1, "short", "high"), (4, "short", "medium"), (12, "medium", "medium"), (30, "long", "low")]
        events: list[TimelineEvent] = []
        links: list[CausalLink] = []
        prev = iv_id
        for i, (off, hz, cert) in enumerate(offsets, start=1):
            yr = min(y0 + off, end)
            eid = f"{prefix}_e{i}"
            titles = {
                "short": ["İlk tepkiler", "Kurumsal uyum"],
                "medium": ["Bölgesel güç dengesi değişir"],
                "long": ["Uzun vadeli dönüşüm"],
            }
            title = titles[hz][0 if i in (1, 3, 4) else 1]
            cause = iv_id if i <= 2 else prev
            events.append(TimelineEvent(
                id=eid, year=yr, title=f"{self.tag} {title}",
                description=f"{self.tag} '{iv}' kararının varsayımsal bir sonucu olarak çağdaş aktörler yeni duruma uyum sağlar.",
                kind="hypothetical", horizon=hz, certainty=cert, source_ids=[], caused_by=[cause],
                rationale=f"{self.tag} {cause} olayının doğrudan/dolaylı sonucu (şablon).",
            ))
            links.append(CausalLink(cause_id=cause, effect_id=eid, relation="hypothetical_causal",
                                    explanation=f"{self.tag} Şablon nedensel bağlantı."))
            prev = eid
        if self._fault("scenario_chronology"):
            # Kasıtlı hata: müdahaleden önceki yıla varsayımsal olay (validator yakalamalı)
            events.append(TimelineEvent(
                id=f"{prefix}_bad", year=y0 - 3, title=f"{self.tag} Kronolojik hata", description="Müdahaleden önce.",
                kind="hypothetical", horizon="short", certainty="low", source_ids=[], caused_by=[iv_id],
                rationale="Enjekte edilmiş hata."))
            links.append(CausalLink(cause_id=iv_id, effect_id=f"{prefix}_bad", relation="hypothetical_causal",
                                    explanation="Enjekte edilmiş hata."))
        if self._fault("scenario_bad_link"):
            links.append(CausalLink(cause_id=iv_id, effect_id="olmayan_olay", relation="hypothetical_causal",
                                    explanation="Enjekte edilmiş geçersiz hedef."))
        sugg = [
            SuggestedIntervention(title=f"{self.tag} Reform hamlesi", description="Yeni duruma karşı kapsamlı bir reform başlatılır.", year=min(y0 + 5, end)),
            SuggestedIntervention(title=f"{self.tag} Diplomatik ittifak", description="Rakip güçlerle beklenmedik bir ittifak kurulur.", year=min(y0 + 10, end)),
            SuggestedIntervention(title=f"{self.tag} Teknolojik yatırım", description="Kaynaklar yeni bir teknolojiye yönlendirilir.", year=min(y0 + 20, end)),
        ]
        return ScenarioOutput(
            alternative_state=f"{self.tag} '{iv}' kararı sonrasında oluşan varsayımsal dünya (şablon özet).",
            assumptions=[f"{self.tag} Diğer büyük aktörlerin davranışı ilk yıllarda değişmez."],
            new_events=events, causal_links=links, suggested_interventions=sugg,
        )

    def _impact(self, c: dict) -> ImpactOutput:
        return ImpactOutput(impacts=[
            ImpactItem(
                category=cat,
                change=f"{self.tag} {IMPACT_LABELS_TR[cat]} alanında varsayımsal değişim (şablon).",
                rationale=f"{self.tag} Müdahalenin {IMPACT_LABELS_TR[cat].lower()} üzerindeki olası etkisi zaman çizelgesindeki olaylardan çıkarılmıştır.",
                direct_effects=[f"{self.tag} Doğrudan etki örneği"],
                indirect_effects=[f"{self.tag} Dolaylı etki örneği"],
                uncertainties=[f"{self.tag} Sayısal tahmin yapılmamıştır."],
                alternative_outcomes=[f"{self.tag} Etkinin sınırlı kalması da mümkündür."],
            ) for cat in IMPACT_CATEGORIES
        ])

    def _critic(self, c: dict) -> CriticOutput:
        issues: list[CriticIssue] = []
        y0 = int(c.get("intervention_year", 0))
        tl = c.get("timeline", [])
        current_iv = {e["id"] for e in tl if e.get("kind") == "intervention" and int(e["year"]) == y0}
        for ev in tl:
            # yalnızca bu adımın müdahalesinden türeyen olaylar denetlenir
            if ev.get("kind") == "hypothetical" and int(ev["year"]) < y0 and set(ev.get("caused_by", [])) & current_iv:
                issues.append(CriticIssue(issue_type="chronology", severity="error", target_id=ev["id"],
                                          description="Varsayımsal olay müdahale yılından önce.",
                                          suggestion="Olayı müdahale yılından sonraya taşı veya kaldır."))
        if self._fault("critic_fail"):
            issues.append(CriticIssue(issue_type="unexplained_causality", severity="error", target_id="*",
                                      description="Enjekte edilmiş denetçi hatası.", suggestion="Nedensel açıklamaları güçlendir."))
        return CriticOutput(passed=not any(i.severity == "error" for i in issues), issues=issues,
                            summary=f"{self.tag} Deterministik denetim: {len(issues)} bulgu.")

    def _baseline(self, c: dict) -> BaselineOutput:
        s = self._scenario(c)
        return BaselineOutput(alternative_state=s.alternative_state, new_events=s.new_events, causal_links=s.causal_links)


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)
