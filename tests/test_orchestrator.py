from core.orchestrator import Orchestrator


def test_agents_are_distinct():
    from agents.critic import CriticAgent
    from agents.historian import HistorianAgent
    from agents.impact_analyzer import ImpactAnalyzerAgent
    from agents.scenario_generator import ScenarioGeneratorAgent
    agents = [HistorianAgent(), ScenarioGeneratorAgent(), ImpactAnalyzerAgent(), CriticAgent()]
    prompts = {a.system_prompt() for a in agents}
    assert len(prompts) == 4
    assert len({a.input_model for a in agents}) == 4 and len({a.output_model for a in agents}) == 4


def test_workflow_order_and_call_count(make_engine):
    eng = make_engine()
    sim, root = eng.start_simulation("french_revolution")
    r = eng.run_step(sim, root.node_id, "Necker görevde kalır", 1789)
    assert r.success and r.status == "passed"
    assert [x["agent"] for x in r.exec_log] == ["historian", "scenario_generator", "impact_analyzer", "critic", "rule_validator"]
    assert eng.llm.calls == ["historian", "scenario_generator", "impact_analyzer", "critic"]


def test_correction_loop_fixes_error(make_engine):
    eng = make_engine(faults={"scenario_chronology": 1})
    sim, root = eng.start_simulation("french_revolution")
    r = eng.run_step(sim, root.node_id, "Kral anayasayı kabul eder", 1789)
    assert r.success and len(r.rounds) == 2
    assert r.rounds[0]["rule_errors"] > 0 and r.rounds[1]["rule_errors"] == 0


def test_correction_loop_max_two_rounds(make_engine):
    eng = make_engine(faults={"scenario_bad_link": 99})
    sim, root = eng.start_simulation("french_revolution")
    r = eng.run_step(sim, root.node_id, "Varennes başarılı", 1791)
    assert not r.success and r.node is None and r.status == "rule_failed"
    assert len(r.rounds) == 3  # ilk deneme + 2 düzeltme
    llm_calls = len(eng.llm.calls)
    assert llm_calls == 1 + 3 * 3 == 10  # adım başına en fazla 10 istek
    assert len(eng.load_tree(sim)) == 1  # başarısız düğüm ağaca eklenmedi


def test_critic_failure_still_bounded(make_engine):
    eng = make_engine(faults={"critic_fail": 99})
    sim, root = eng.start_simulation("ww1_outbreak")
    r = eng.run_step(sim, root.node_id, "Suikast başarısız", 1914)
    assert len(r.rounds) == 3
    assert r.success and r.status == "critic_warnings"  # yapısal kurallar geçti, denetçi uyarıları görünür


def test_langgraph_mermaid_has_conditional_edge(engine):
    o = Orchestrator(engine.llm, lambda s: None, lambda n: None)
    m = o.mermaid()
    assert "rule_validator" in m and "scenario_generator" in m


def test_budget_exhausted_during_revision_keeps_last_complete_round(make_engine):
    """Düzeltme turunda bütçe biterse önceki tam turun (kurallardan geçmiş) sonucu kaydedilir."""
    from core.mock_llm import MockLLM
    from core.quota_manager import StepBudgetExceeded

    class BudgetLLM(MockLLM):
        def generate(self, agent, *a, **k):
            if len(self.calls) >= 6:  # 1 historian + 3 ajan + 2 çağrı sonra bütçe biter
                raise StepBudgetExceeded("bütçe doldu")
            return super().generate(agent, *a, **k)

    eng = make_engine()
    eng._llm = BudgetLLM("test", faults={"critic_fail": 99})
    sim, root = eng.start_simulation("sputnik_launch")
    r = eng.run_step(sim, root.node_id, "R-7 patlar", 1957)
    assert r.success and r.node is not None and r.status == "critic_warnings"
    assert "önceki turun sonucu" in r.error
    assert len(eng.load_tree(sim)) == 2
    with eng.storage.tx() as con:
        rows = con.execute("SELECT COUNT(*) FROM validation_results WHERE run_id=?", (r.run_id,)).fetchone()[0]
    assert rows == 2  # tur 0: kural + denetçi kaydı
