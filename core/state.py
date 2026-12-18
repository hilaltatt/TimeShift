"""Durum uzayı düğümü ve olay meta verisi."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from core.schemas import CausalLink, SourceChunk, SuggestedIntervention, TimelineEvent


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


class SimulationNode(BaseModel):
    """Karar ağacındaki bir durum. Her kullanıcı müdahalesi yeni bir düğümdür."""
    node_id: str
    parent_id: str | None
    simulation_id: str
    historical_event_id: str
    intervention: str | None
    intervention_year: int | None
    depth: int
    timeline: list[TimelineEvent]
    causal_links: list[CausalLink] = Field(default_factory=list)
    consequences: list[dict] = Field(default_factory=list)  # ImpactItem dökümü
    agent_outputs: dict = Field(default_factory=dict)
    validation_status: str = "root"  # root | passed | critic_warnings
    validation_report: dict | None = None
    source_ids: list[str] = Field(default_factory=list)
    decision_history: list[str] = Field(default_factory=list)
    suggested_interventions: list[SuggestedIntervention] = Field(default_factory=list)
    alternative_state: str = ""
    window_start: int | None = None
    window_end: int | None = None
    mode: str = "demo"
    created_at: str = Field(default_factory=now_iso)

    @property
    def intervention_event_id(self) -> str:
        return f"{self.node_id}_iv"

    @property
    def is_root(self) -> bool:
        return self.parent_id is None


def real_timeline_from_chunks(chunks: list[SourceChunk]) -> list[TimelineEvent]:
    """Bilgi tabanındaki kaynaklı parçalardan gerçek tarih zaman çizelgesi."""
    evs = []
    for c in sorted(chunks, key=lambda c: (c.start_year, c.source_id)):
        evs.append(TimelineEvent(
            id=f"h:{c.source_id}", year=c.start_year, title=c.title_tr or c.title,
            description=c.text, kind="historical", horizon="short", certainty="high",
            source_ids=[c.source_id], caused_by=[], rationale="Kaynakla desteklenen gerçek tarih kaydı.",
        ))
    return evs
