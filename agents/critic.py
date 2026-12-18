"""Agent 4 – Tutarlılık Denetçisi (LLM tabanlı). Kural tabanlı validator'dan bağımsızdır."""
from __future__ import annotations

from agents.base import Agent
from core.schemas import CriticInput, CriticOutput


class CriticAgent(Agent):
    name = "critic"
    prompt_file = "critic.md"
    input_model = CriticInput
    output_model = CriticOutput

    def postprocess(self, out: CriticOutput, inp: CriticInput, extra: dict) -> CriticOutput:
        # passed alanını bulgularla tutarlı hale getir
        has_error = any(i.severity == "error" for i in out.issues)
        return out.model_copy(update={"passed": not has_error})
