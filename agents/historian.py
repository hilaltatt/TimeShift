"""Agent 1 – Tarih Uzmanı (Historian). RAG sonuçlarına erişir; yalnızca gerçek tarih."""
from __future__ import annotations

from agents.base import Agent
from core.schemas import HistorianInput, HistorianOutput, SourcedClaim


class HistorianAgent(Agent):
    name = "historian"
    prompt_file = "historian.md"
    input_model = HistorianInput
    output_model = HistorianOutput

    def build_payload(self, inp: HistorianInput) -> dict:
        d = inp.model_dump()
        d["retrieved"] = [{k: c[k] for k in ("source_id", "title", "start_year", "end_year", "text")} for c in d["retrieved"]]
        return d

    def postprocess(self, out: HistorianOutput, inp: HistorianInput, extra: dict) -> HistorianOutput:
        """Getirilen parçalarda olmayan kaynak kimliklerini ayıklar ve iddiayı belirsizliğe taşır.
        (Modelin sahte kaynak üretmesine karşı deterministik koruma.)"""
        valid = {c.source_id for c in inp.retrieved}
        moved: list[str] = []

        def clean(claims: list[SourcedClaim]) -> list[SourcedClaim]:
            kept = []
            for cl in claims:
                ids = [s for s in cl.source_ids if s in valid]
                if ids:
                    kept.append(cl.model_copy(update={"source_ids": ids}))
                else:
                    moved.append(f"Kaynakta doğrulanmadı: {cl.claim}")
            return kept

        out = out.model_copy(update={
            "causes": clean(out.causes), "consequences": clean(out.consequences),
            "verified_facts": clean(out.verified_facts),
        })
        if moved:
            out = out.model_copy(update={"uncertainties": out.uncertainties + moved})
        return out
