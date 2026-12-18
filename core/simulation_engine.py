"""Simülasyon motoru: olay seçimi → kök düğüm → müdahale adımları (orchestrator) → kayıt."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from config import MAX_INTERVENTIONS_PER_BRANCH, MAX_TIMELINE_SPAN_YEARS, Settings
from core.decision_tree import DecisionTree
from core.llm_client import BaseLLM, LLMError, build_llm
from core.orchestrator import FlowState, Orchestrator, ProgressFn
from core.quota_manager import QuotaExceededError
from core.retriever import Retriever
from core.schemas import HistorianInput, ScenarioOutput, TimelineEvent, ValidationReport
from core.state import SimulationNode, new_id, now_iso, real_timeline_from_chunks
from core.validator import RuleValidator
from database.storage import Storage

MAX_INTERVENTION_CHARS = 600
ROOT_YEAR_SLACK = 10  # ilk müdahale olay yılından en fazla bu kadar önce/sonra olabilir


class StepRejected(ValueError):
    """Adım çalıştırılmadan reddedildi (girdi/derinlik/tarih hatası)."""


@dataclass
class StepResult:
    success: bool
    node: SimulationNode | None
    status: str  # passed | critic_warnings | rule_failed | error
    rule_report: ValidationReport | None = None
    critic: dict | None = None
    rounds: list[dict] = field(default_factory=list)
    exec_log: list[dict] = field(default_factory=list)
    error: str | None = None
    run_id: str = ""
    api_calls_in_step: int = 0
    candidate: SimulationNode | None = None  # kaydedilmemiş olsa da son aday (deney ölçümü için)
    final_report: ValidationReport | None = None


class SimulationEngine:
    def __init__(self, settings: Settings | None = None, storage: Storage | None = None,
                 llm: BaseLLM | None = None, retriever: Retriever | None = None):
        self.settings = settings or Settings()
        self.storage = storage or Storage(self.settings.db_path)
        self.retriever = retriever or Retriever()
        self.events = {e["id"]: e for e in self.retriever.events}
        self.storage.seed(self.retriever.events, self.retriever.chunks)
        self._llm = llm
        self.validator = RuleValidator(set(self.retriever.by_id))

    @property
    def llm(self) -> BaseLLM:
        if self._llm is None:
            kwargs = {}
            if self.settings.mode == "live":
                from core.quota_manager import QuotaManager
                kwargs = {"quota": QuotaManager(self.settings.rpm_limit, self.settings.rpd_limit,
                                                daily_count_loader=self.storage.api_calls_today),
                          "usage_logger": self.storage.log_api_usage}
            self._llm = build_llm(self.settings, **kwargs)
        return self._llm

    @property
    def mode(self) -> str:
        return getattr(self._llm, "mode", None) or self.settings.mode

    # ------------------------------------------------------------ simulation lifecycle
    def real_timeline(self, event_id: str) -> list[TimelineEvent]:
        return real_timeline_from_chunks(self.retriever.event_chunks(event_id))

    def start_simulation(self, event_id: str, title: str | None = None) -> tuple[str, SimulationNode]:
        if event_id not in self.events:
            raise StepRejected(f"Bilinmeyen olay: {event_id}")
        ev = self.events[event_id]
        sim_id = new_id("sim")
        root = SimulationNode(
            node_id=new_id("node"), parent_id=None, simulation_id=sim_id, historical_event_id=event_id,
            intervention=None, intervention_year=None, depth=0, timeline=self.real_timeline(event_id),
            validation_status="root", source_ids=[c.source_id for c in self.retriever.event_chunks(event_id)],
            suggested_interventions=ev["preset_interventions"], mode=self.mode,
            alternative_state="Gerçek tarih (kaynaklı kayıtlar).",
        )
        self.storage.create_simulation(sim_id, event_id, title or ev["name_tr"], self.mode,
                                       getattr(self.llm, "model_name", "-"), root)
        return sim_id, root

    def load_tree(self, sim_id: str) -> DecisionTree:
        return DecisionTree.from_nodes(sim_id, self.storage.load_nodes(sim_id))

    def allowed_year_range(self, tree: DecisionTree, parent_id: str) -> tuple[int, int]:
        parent = tree.get(parent_id)
        ev = self.events[parent.historical_event_id]
        if parent.is_root:
            return ev["year"] - ROOT_YEAR_SLACK, ev["year"] + ROOT_YEAR_SLACK
        return int(parent.intervention_year), int(parent.window_end)

    # ------------------------------------------------------------ one step
    def run_step(self, sim_id: str, parent_id: str, intervention: str, year: int,
                 decision_source: str = "free", progress: ProgressFn | None = None,
                 max_revisions: int | None = None, rule_feedback: bool = True) -> StepResult:
        """rule_feedback=False ve max_revisions=0: Deney C (kural denetimi ve düzeltme döngüsü yok)."""
        tree = self.load_tree(sim_id)
        parent = tree.get(parent_id)
        intervention = (intervention or "").strip()
        if not intervention:
            raise StepRejected("Müdahale metni boş olamaz.")
        if len(intervention) > MAX_INTERVENTION_CHARS:
            raise StepRejected(f"Müdahale en fazla {MAX_INTERVENTION_CHARS} karakter olabilir.")
        if parent.depth >= MAX_INTERVENTIONS_PER_BRANCH:
            raise StepRejected(f"Bu dalda en fazla {MAX_INTERVENTIONS_PER_BRANCH} müdahale yapılabilir. "
                               "Önceki bir düğümden yeni dal oluşturabilirsiniz.")
        lo, hi = self.allowed_year_range(tree, parent_id)
        if not lo <= int(year) <= hi:
            raise StepRejected(f"Müdahale yılı {lo}–{hi} aralığında olmalı.")
        year = int(year)
        ev = self.events[parent.historical_event_id]
        node_id = new_id("node")
        window_start = parent.window_start if parent.window_start is not None else year
        window_end = parent.window_end if parent.window_end is not None else year + MAX_TIMELINE_SPAN_YEARS
        real_events = tree.get(tree.root_id).timeline

        # RAG: gerçek tarih (olay kimliği + tarih aralığı filtresi)
        query = f"{ev['name_tr']} {intervention}"
        retrieved = self.retriever.search(query, k=6, event_id=ev["id"], year_range=(ev["year"] - 30, window_end))
        if not retrieved:
            retrieved = self.retriever.event_chunks(ev["id"])[:6]

        iv_event = TimelineEvent(
            id=f"{node_id}_iv", year=year, title=f"Müdahale: {intervention[:90]}", description=intervention,
            kind="intervention", horizon="short", certainty="high", source_ids=[],
            caused_by=[], rationale="Kullanıcı kararı (varsayımsal kırılma noktası).")
        kept = [e for e in parent.timeline if e.year < year or e.kind == "intervention"]

        historian_input = HistorianInput(event_id=ev["id"], event_name=ev["name_tr"], event_year=ev["year"],
                                         intervention=intervention, intervention_year=year, retrieved=retrieved)
        scenario_base = dict(
            event_id=ev["id"], event_name=ev["name_tr"], intervention=intervention, intervention_year=year,
            intervention_event_id=iv_event.id, window_start=window_start, window_end=window_end,
            prior_timeline=kept, decision_history=parent.decision_history, id_prefix=node_id.split("_")[-1],
        )

        def build_candidate(s: FlowState) -> SimulationNode:
            sc: ScenarioOutput = s["scenario"]
            prior_links = [l for l in parent.causal_links
                           if l.cause_id in {e.id for e in kept} and l.effect_id in {e.id for e in kept}]
            timeline = sorted(kept + [iv_event] + list(sc.new_events), key=lambda e: (e.year, e.kind != "historical"))
            h = s["historian"]
            return SimulationNode(
                node_id=node_id, parent_id=parent_id, simulation_id=sim_id, historical_event_id=ev["id"],
                intervention=intervention, intervention_year=year, depth=parent.depth + 1,
                timeline=timeline, causal_links=prior_links + list(sc.causal_links),
                consequences=[i.model_dump() for i in s["impact"].impacts] if s.get("impact") else [],
                agent_outputs={"historian": h.model_dump(), "scenario": sc.model_dump(),
                               "retrieved": [c.model_dump() for c in retrieved]},
                validation_status="pending",
                source_ids=sorted({sid for cl in h.verified_facts + h.causes + h.consequences for sid in cl.source_ids}),
                decision_history=parent.decision_history + [intervention],
                suggested_interventions=sc.suggested_interventions, alternative_state=sc.alternative_state,
                window_start=window_start, window_end=window_end, mode=self.mode,
            )

        tree_for_validation = tree

        def validate(candidate: SimulationNode) -> ValidationReport:
            if not rule_feedback:  # Deney C: kural sonucu akışı etkilemez (ölçüm ayrıca yapılır)
                return ValidationReport(passed=True, checks_run=[], issues=[])
            return self.validator.validate(candidate, tree_for_validation, real_events)

        run_id = uuid.uuid4().hex[:12]
        orch = Orchestrator(self.llm, build_candidate, validate, progress,
                            **({"max_revisions": max_revisions} if max_revisions is not None else {}))
        quota = getattr(self.llm, "quota", None)
        if quota is not None:
            quota.begin_step()
        stopped_note = None
        try:
            final = orch.run(historian_input, scenario_base)
        except (LLMError, QuotaExceededError) as exc:
            msg = getattr(exc, "user_message", None) or str(exc)
            lc = orch.last_complete
            if lc is not None and lc["rule_report"].passed:
                # Düzeltme turu sırasında bütçe/API hatası: son TAM turun sonucu korunur (denetçi bulgularıyla).
                final = {**lc, "final_status": "stopped"}
                stopped_note = f"Düzeltme turu tamamlanamadı ({msg}); önceki turun sonucu kaydedildi."
            else:
                # Kullanılabilir tam tur yok: hiçbir düğüm yazılmaz, yalnızca yürütme ve tur kayıtları tutulur
                self.storage.log_executions(run_id, sim_id, None, orch.exec_log, self.mode)
                for r in orch.rounds_log:
                    self.storage.log_validation(run_id, None, r["round"], "rule", r["rule_errors"] == 0, r["rule_errors"],
                                                r["rule_warnings"], r["rule_issues"])
                    self.storage.log_validation(run_id, None, r["round"], "critic", r["critic_errors"] == 0,
                                                r["critic_errors"], r["critic_warnings"], r["critic_issues"])
                return StepResult(False, None, "error", exec_log=orch.exec_log, error=f"{msg} ({str(exc)[:200]})",
                                  run_id=run_id, api_calls_in_step=getattr(quota, "step_count", 0),
                                  rounds=[{k: v for k, v in r.items() if not k.endswith("_issues")} for r in orch.rounds_log])

        report: ValidationReport = final["rule_report"]
        critic = final["critic"]
        status = final["final_status"]
        node = final["candidate"]
        true_report = self.validator.validate(node, tree_for_validation, real_events)
        if not rule_feedback:
            report = true_report
        rounds = [{k: v for k, v in r.items() if not k.endswith("_issues")} for r in final.get("rounds", [])]
        saved_node = None
        if report.passed:
            node.validation_status = "passed" if status == "passed" else "critic_warnings"
            if status == "stopped":
                node.validation_status = "critic_warnings" if critic.issues else "passed"
            node.validation_report = {"rule": report.model_dump(), "critic": critic.model_dump(), "rounds": rounds}
            node.agent_outputs["impact"] = final["impact"].model_dump()
            node.agent_outputs["critic"] = critic.model_dump()
            self.storage.save_step(node, decision_source)
            saved_node = node
        self.storage.log_executions(run_id, sim_id, saved_node.node_id if saved_node else None, orch.exec_log, self.mode)
        for r in orch.rounds_log:  # her turun bulguları ayrı ayrı kaydedilir
            self.storage.log_validation(run_id, saved_node.node_id if saved_node else None, r["round"], "rule",
                                        r["rule_errors"] == 0, r["rule_errors"], r["rule_warnings"], r["rule_issues"])
            self.storage.log_validation(run_id, saved_node.node_id if saved_node else None, r["round"], "critic",
                                        r["critic_errors"] == 0, r["critic_errors"], r["critic_warnings"], r["critic_issues"])
        return StepResult(
            success=saved_node is not None, node=saved_node,
            status=(saved_node.validation_status if saved_node else "rule_failed"),
            rule_report=report, critic=critic.model_dump(), rounds=rounds, exec_log=orch.exec_log,
            error=stopped_note if saved_node else "Senaryo kural tabanlı denetimden geçemedi; düğüm kaydedilmedi.",
            run_id=run_id, api_calls_in_step=getattr(quota, "step_count", 0),
            candidate=node, final_report=true_report,
        )
