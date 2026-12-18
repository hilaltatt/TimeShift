"""Agent 3 – Etki Analizi. Yalnızca varsayımsal zaman çizelgesini ve tarihsel arka plan özetini görür."""
from __future__ import annotations

from agents.base import Agent
from core.schemas import IMPACT_CATEGORIES, ImpactInput, ImpactOutput


class ImpactAnalyzerAgent(Agent):
    name = "impact_analyzer"
    prompt_file = "impact_analyzer.md"
    input_model = ImpactInput
    output_model = ImpactOutput

    def postprocess(self, out: ImpactOutput, inp: ImpactInput, extra: dict) -> ImpactOutput:
        # Kategori başına tek kayıt, sabit sıra
        seen = {}
        for item in out.impacts:
            seen.setdefault(item.category, item)
        return ImpactOutput(impacts=[seen[c] for c in IMPACT_CATEGORIES if c in seen])

    @staticmethod
    def missing_categories(out: ImpactOutput) -> list[str]:
        have = {i.category for i in out.impacts}
        return [c for c in IMPACT_CATEGORIES if c not in have]
