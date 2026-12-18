"""LangGraph tabanlı koşullu çoklu ajan iş akışı.

START → historian → scenario_generator → impact_analyzer → critic → rule_validator → END
                         ↑______________________________________________|
                 (critic veya kural hatası varsa, en fazla MAX_REVISION_ROUNDS tur)
"""
from __future__ import annotations

import operator
import time
from typing import Annotated, Any, Callable, TypedDict

from langgraph.graph import END, START, StateGraph

from agents.critic import CriticAgent
from agents.historian import HistorianAgent
from agents.impact_analyzer import ImpactAnalyzerAgent
from agents.scenario_generator import ScenarioGeneratorAgent
from config import MAX_REVISION_ROUNDS
from core.llm_client import BaseLLM
from core.schemas import (
    CriticInput, CriticOutput, HistorianInput, HistorianOutput, ImpactInput, ImpactOutput, ScenarioInput,
    ScenarioOutput, ValidationReport,
)
from core.state import SimulationNode

AGENT_ORDER = ["historian", "scenario_generator", "impact_analyzer", "critic", "rule_validator"]


class FlowState(TypedDict, total=False):
    historian_input: HistorianInput
    scenario_base: dict
    historian: HistorianOutput
    scenario: ScenarioOutput
    impact: ImpactOutput
    critic: CriticOutput
    candidate: SimulationNode
    rule_report: ValidationReport
    revision_round: int
    feedback: list[str]
    rounds: Annotated[list[dict], operator.add]
    final_status: str


ProgressFn = Callable[[str, str, dict], None]


class Orchestrator:
    def __init__(self, llm: BaseLLM,
                 build_candidate: Callable[[FlowState], SimulationNode],
                 validate: Callable[[SimulationNode], ValidationReport],
                 progress: ProgressFn | None = None,
                 max_revisions: int = MAX_REVISION_ROUNDS):
        self.llm = llm
        self.build_candidate = build_candidate
        self.validate = validate
        self.progress = progress or (lambda *_: None)
        self.max_revisions = max_revisions
        self.historian = HistorianAgent()
        self.scenario_agent = ScenarioGeneratorAgent()
        self.impact_agent = ImpactAnalyzerAgent()
        self.critic_agent = CriticAgent()
        self.exec_log: list[dict] = []
        self.rounds_log: list[dict] = []   # her turun kural/denetçi bulguları (hata olsa da korunur)
        self.last_complete: dict | None = None  # son TAM tamamlanan turun sonucu
        self.graph = self._build_graph()

    # ------------------------------------------------------------- helpers
    def _run_agent(self, name: str, fn: Callable[[], Any], rnd: int) -> Any:
        self.progress(name, "running", {"round": rnd})
        t0 = time.perf_counter()
        try:
            run = fn()
        except Exception as exc:
            rec = {"agent": name, "round": rnd, "status": "error", "duration_s": time.perf_counter() - t0,
                   "error": f"{type(exc).__name__}: {str(exc)[:300]}"}
            self.exec_log.append(rec)
            self.progress(name, "error", rec)
            raise
        rec = {"agent": name, "round": rnd, "status": "ok", "duration_s": round(run.duration_s, 3),
               "cached": run.cached, "attempts": run.attempts, "input_tokens": run.input_tokens,
               "output_tokens": run.output_tokens}
        self.exec_log.append(rec)
        self.progress(name, "done", rec)
        return run.output

    # ------------------------------------------------------------- nodes
    def _historian(self, s: FlowState) -> dict:
        out = self._run_agent("historian", lambda: self.historian.run(self.llm, s["historian_input"]), 0)
        return {"historian": out}

    def _scenario(self, s: FlowState) -> dict:
        rnd = s.get("revision_round", 0)
        h: HistorianOutput = s["historian"]
        base = dict(s["scenario_base"])
        id_prefix = base.pop("id_prefix")
        if rnd:
            id_prefix = f"{id_prefix}r{rnd}"
        inp = ScenarioInput(
            **base, historian_summary=h.background,
            historical_facts=(h.verified_facts + h.causes)[:8],
            critic_feedback=s.get("feedback", []),
        )
        out = self._run_agent("scenario_generator",
                              lambda: self.scenario_agent.run(self.llm, inp, {"id_prefix": id_prefix}), rnd)
        return {"scenario": out}

    def _impact(self, s: FlowState) -> dict:
        rnd = s.get("revision_round", 0)
        sc: ScenarioOutput = s["scenario"]
        inp = ImpactInput(event_name=s["scenario_base"]["event_name"],
                          intervention=s["scenario_base"]["intervention"],
                          alternative_state=sc.alternative_state, timeline=sc.new_events,
                          historical_background=s["historian"].background)
        out = self._run_agent("impact_analyzer", lambda: self.impact_agent.run(self.llm, inp), rnd)
        return {"impact": out}

    def _critic(self, s: FlowState) -> dict:
        rnd = s.get("revision_round", 0)
        cand = self.build_candidate(s)
        base = s["scenario_base"]
        hi: HistorianInput = s["historian_input"]
        inp = CriticInput(
            event_name=base["event_name"], intervention=base["intervention"],
            intervention_year=base["intervention_year"], decision_history=cand.decision_history,
            historical_facts=s["historian"].verified_facts, timeline=cand.timeline,
            causal_links=cand.causal_links, impacts=s["impact"].impacts,
            valid_source_ids=[c.source_id for c in hi.retrieved],
        )
        out = self._run_agent("critic", lambda: self.critic_agent.run(self.llm, inp), rnd)
        return {"critic": out, "candidate": cand}

    def _rule_validator(self, s: FlowState) -> dict:
        rnd = s.get("revision_round", 0)
        self.progress("rule_validator", "running", {"round": rnd})
        t0 = time.perf_counter()
        report = self.validate(s["candidate"])
        critic: CriticOutput = s["critic"]
        critic_errors = [i for i in critic.issues if i.severity == "error"]
        rec = {"agent": "rule_validator", "round": rnd, "status": "ok",
               "duration_s": round(time.perf_counter() - t0, 4), "cached": False, "attempts": 0}
        self.exec_log.append(rec)
        self.progress("rule_validator", "done", rec)
        round_info = {"round": rnd, "critic_errors": len(critic_errors), "rule_errors": len(report.errors),
                      "rule_warnings": len(report.warnings),
                      "critic_warnings": len(critic.issues) - len(critic_errors)}
        update: dict = {"rule_report": report, "rounds": [round_info]}
        self.rounds_log.append({**round_info, "rule_issues": [i.model_dump() for i in report.issues],
                                "critic_issues": [i.model_dump() for i in critic.issues]})
        self.last_complete = {"candidate": s["candidate"], "rule_report": report, "critic": critic,
                              "impact": s["impact"], "rounds": [dict(r) for r in self.rounds_log]}
        if report.passed and not critic_errors:
            update["final_status"] = "passed"
        elif rnd < self.max_revisions:
            fb = [f"[Kural {i.rule}] {i.message} ({i.target})" for i in report.errors]
            fb += [f"[Denetçi {i.issue_type}] {i.description} → {i.suggestion} ({i.target_id})" for i in critic_errors]
            update["feedback"] = fb
            update["revision_round"] = rnd + 1
        else:
            update["final_status"] = "rule_failed" if not report.passed else "critic_failed"
        return update

    @staticmethod
    def _route(s: FlowState) -> str:
        return END if s.get("final_status") else "scenario_generator"

    def _build_graph(self):
        g = StateGraph(FlowState)
        g.add_node("historian", self._historian)
        g.add_node("scenario_generator", self._scenario)
        g.add_node("impact_analyzer", self._impact)
        g.add_node("critic", self._critic)
        g.add_node("rule_validator", self._rule_validator)
        g.add_edge(START, "historian")
        g.add_edge("historian", "scenario_generator")
        g.add_edge("scenario_generator", "impact_analyzer")
        g.add_edge("impact_analyzer", "critic")
        g.add_edge("critic", "rule_validator")
        g.add_conditional_edges("rule_validator", self._route, {"scenario_generator": "scenario_generator", END: END})
        return g.compile()

    def run(self, historian_input: HistorianInput, scenario_base: dict) -> FlowState:
        init: FlowState = {"historian_input": historian_input, "scenario_base": scenario_base,
                           "revision_round": 0, "feedback": [], "rounds": []}
        return self.graph.invoke(init, {"recursion_limit": 40})

    def mermaid(self) -> str:
        return self.graph.get_graph().draw_mermaid()
