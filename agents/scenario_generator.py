"""Agent 2 – Alternatif Senaryo Üretici. Tarih uzmanı özetine, önceki zaman çizelgesine,
karar geçmişine ve few-shot yapı örneklerine erişir. RAG'e veya değerlendirme verisine erişmez."""
from __future__ import annotations

import json

from agents.base import Agent, load_prompt
from config import NUM_SUGGESTED_INTERVENTIONS, PROMPTS_DIR
from core.schemas import ScenarioInput, ScenarioOutput


def load_few_shot() -> str:
    path = PROMPTS_DIR / "few_shot_scenario.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return json.dumps(data.get("examples", [])[:3], ensure_ascii=False)


class ScenarioGeneratorAgent(Agent):
    name = "scenario_generator"
    prompt_file = "scenario_generator.md"
    input_model = ScenarioInput
    output_model = ScenarioOutput

    def system_prompt(self) -> str:
        return (load_prompt(self.prompt_file).replace("{few_shot}", load_few_shot())
                + "\n\n" + load_prompt("_common_safety.md"))

    def postprocess(self, out: ScenarioOutput, inp: ScenarioInput, extra: dict) -> ScenarioOutput:
        # Varsayımsal etiketini zorunlu kıl: model "historical" dese bile yeni olaylar gerçek tarih olamaz.
        # (Validator kural 12 bunu ayrıca raporlar; burada yalnızca sıralama ve öneri sayısı normalize edilir.)
        events = sorted(out.new_events, key=lambda e: e.year)
        sugg = out.suggested_interventions[:NUM_SUGGESTED_INTERVENTIONS]
        return out.model_copy(update={"new_events": events, "suggested_interventions": sugg})
