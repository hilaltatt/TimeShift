"""Ajan giriş/çıkış şemaları (Pydantic).

LLM'e verilen şemalar (…Output sınıfları) Gemini structured output ile uyumlu
olsun diye varsayılan değer içermez ve yalnızca basit tipler kullanır.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ImpactCategoryName = Literal[
    "economy", "politics", "society", "culture", "science", "technology", "education", "international_relations"
]
IMPACT_CATEGORIES: list[str] = [
    "economy", "politics", "society", "culture", "science", "technology", "education", "international_relations"
]
IMPACT_LABELS_TR = {
    "economy": "Ekonomi",
    "politics": "Siyaset",
    "society": "Toplum",
    "culture": "Kültür",
    "science": "Bilim",
    "technology": "Teknoloji",
    "education": "Eğitim",
    "international_relations": "Uluslararası İlişkiler",
}
Horizon = Literal["short", "medium", "long"]
HORIZON_LABELS_TR = {"short": "Kısa vade", "medium": "Orta vade", "long": "Uzun vade"}
Certainty = Literal["low", "medium", "high"]
RelationType = Literal["supported_historical", "hypothetical_causal", "dependency", "temporal"]


# ---------------------------------------------------------------- RAG
class SourceChunk(BaseModel):
    source_id: str
    title: str
    title_tr: str = ""
    event_id: str
    start_year: int
    end_year: int
    text: str
    url: str
    source_type: str = "curated_summary"
    score: float = 0.0


# ---------------------------------------------------------------- Historian
class SourcedClaim(BaseModel):
    claim: str
    source_ids: list[str]


class DivergencePoint(BaseModel):
    year: int
    description: str


class HistorianInput(BaseModel):
    event_id: str
    event_name: str
    event_year: int
    intervention: str
    intervention_year: int
    retrieved: list[SourceChunk]


class HistorianOutput(BaseModel):
    background: str = Field(description="Olayın kaynaklara dayalı kısa tarihsel arka planı (Türkçe)")
    causes: list[SourcedClaim]
    consequences: list[SourcedClaim]
    key_actors: list[str]
    technology_context: str
    divergence_point: DivergencePoint
    verified_facts: list[SourcedClaim]
    uncertainties: list[str]


# ---------------------------------------------------------------- Scenario
class TimelineEvent(BaseModel):
    id: str
    year: int
    title: str
    description: str
    kind: Literal["historical", "hypothetical", "intervention"]
    horizon: Horizon
    certainty: Certainty
    source_ids: list[str]
    caused_by: list[str] = Field(description="Bu olaya yol açan olay kimlikleri")
    rationale: str = Field(description="Kısa nedensel açıklama")


class CausalLink(BaseModel):
    cause_id: str
    effect_id: str
    relation: RelationType
    explanation: str


class SuggestedIntervention(BaseModel):
    title: str
    description: str
    year: int


class ScenarioInput(BaseModel):
    event_id: str
    event_name: str
    intervention: str
    intervention_year: int
    intervention_event_id: str
    window_start: int
    window_end: int
    historian_summary: str
    historical_facts: list[SourcedClaim]
    prior_timeline: list[TimelineEvent]
    decision_history: list[str]
    critic_feedback: list[str]


class ScenarioOutput(BaseModel):
    alternative_state: str = Field(description="Müdahale sonrası dünyanın kısa özeti (varsayımsal)")
    assumptions: list[str]
    new_events: list[TimelineEvent]
    causal_links: list[CausalLink]
    suggested_interventions: list[SuggestedIntervention]


# ---------------------------------------------------------------- Impact
class ImpactItem(BaseModel):
    category: ImpactCategoryName
    change: str
    rationale: str
    direct_effects: list[str]
    indirect_effects: list[str]
    uncertainties: list[str]
    alternative_outcomes: list[str]


class ImpactInput(BaseModel):
    event_name: str
    intervention: str
    alternative_state: str
    timeline: list[TimelineEvent]
    historical_background: str


class ImpactOutput(BaseModel):
    impacts: list[ImpactItem]


# ---------------------------------------------------------------- Critic
IssueType = Literal[
    "chronology", "anachronism", "contradiction", "unexplained_causality",
    "unsourced_claim", "overconfidence", "other",
]


class CriticIssue(BaseModel):
    issue_type: IssueType
    severity: Literal["error", "warning"]
    target_id: str
    description: str
    suggestion: str


class CriticInput(BaseModel):
    event_name: str
    intervention: str
    intervention_year: int
    decision_history: list[str]
    historical_facts: list[SourcedClaim]
    timeline: list[TimelineEvent]
    causal_links: list[CausalLink]
    impacts: list[ImpactItem]
    valid_source_ids: list[str]


class CriticOutput(BaseModel):
    passed: bool
    issues: list[CriticIssue]
    summary: str


# ---------------------------------------------------------------- Rule validator
class ValidationIssue(BaseModel):
    rule: str
    severity: Literal["error", "warning"]
    message: str
    target: str = ""


class ValidationReport(BaseModel):
    passed: bool
    checks_run: list[str]
    issues: list[ValidationIssue]

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "warning"]


# ---------------------------------------------------------------- Baseline (Deney A/B)
class BaselineOutput(BaseModel):
    alternative_state: str
    new_events: list[TimelineEvent]
    causal_links: list[CausalLink]
