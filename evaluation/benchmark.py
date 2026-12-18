"""Karşılaştırmalı deneyler (A/B/C/D). Kaldığı yerden devam eder; tamamlanan senaryolar tekrar çağrılmaz.

    python evaluation/benchmark.py --pilot --estimate                  # yalnızca tahmini API çağrısı
    python evaluation/benchmark.py --pilot --yes                       # 4 pilot senaryo, Live Mode
    python evaluation/benchmark.py --experiments A B C D --limit 30 --yes

Live Mode dışında (demo/test) çalıştırılırsa sonuçlar mode sütunuyla ayrı tutulur ve
akademik özet (summary.csv) yalnızca live satırlarından hesaplanır.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import DATA_DIR, EVAL_DATA_DIR, RESULTS_DIR, Settings  # noqa: E402
from core.llm_client import LLMError  # noqa: E402
from core.quota_manager import QuotaExceededError  # noqa: E402
from core.simulation_engine import SimulationEngine  # noqa: E402
from database.storage import Storage  # noqa: E402
from evaluation.baseline import run_single_llm  # noqa: E402
from evaluation.metrics import compute_all  # noqa: E402

CALLS = {"A": (1, 1), "B": (1, 1), "C": (4, 4), "D": (4, 10)}  # (min, max) senaryo başına


def load_scenarios(pilot: bool, limit: int | None) -> list[dict]:
    data = json.loads((EVAL_DATA_DIR / "pilot_scenarios.json").read_text(encoding="utf-8"))["scenarios"]
    if pilot:
        data = [s for s in data if s["pilot"]]
    return data[:limit] if limit else data


def estimate(exps: list[str], n: int) -> tuple[int, int]:
    return sum(CALLS[e][0] for e in exps) * n, sum(CALLS[e][1] for e in exps) * n


def run_one(eng: SimulationEngine, exp: str, sc: dict) -> dict:
    valid = set(eng.retriever.by_id)
    texts = {c.source_id: c.text for c in eng.retriever.chunks}
    if exp in ("A", "B"):
        node, report, meta = run_single_llm(eng, sc["event_id"], sc["intervention"], sc["year"], use_rag=exp == "B")
        m = compute_all(node, report, valid, texts)
        m.update(meta)
        m.update({"rule_errors_initial": len(report.errors), "revision_rounds": 0})
        return m
    sim, root = eng.start_simulation(sc["event_id"], title=f"[eval-{exp}] {sc['scenario_id']}")
    t0 = time.perf_counter()
    res = eng.run_step(sim, root.node_id, sc["intervention"], sc["year"],
                       max_revisions=0 if exp == "C" else None, rule_feedback=exp == "D")
    total = time.perf_counter() - t0
    if res.status == "error":
        raise RuntimeError(res.error)
    m = compute_all(res.candidate, res.final_report, valid, texts)
    per_agent = {}
    for r in res.exec_log:
        per_agent[r["agent"]] = round(per_agent.get(r["agent"], 0) + (r.get("duration_s") or 0), 3)
    m.update({
        "api_calls": res.api_calls_in_step if eng.mode == "live" else sum(1 for r in res.exec_log if r["agent"] != "rule_validator"),
        "total_time_s": round(total, 3),
        "input_tokens": sum(r.get("input_tokens") or 0 for r in res.exec_log),
        "output_tokens": sum(r.get("output_tokens") or 0 for r in res.exec_log),
        "schema_ok": 1,
        "rule_errors_initial": res.rounds[0]["rule_errors"] if res.rounds else None,
        "critic_errors_initial": res.rounds[0]["critic_errors"] if res.rounds else None,
        "critic_errors_final": res.rounds[-1]["critic_errors"] if res.rounds else None,
        "revision_rounds": max(0, len(res.rounds) - 1),
        "agent_time_s": per_agent,
    })
    return m


def write_summary(storage: Storage) -> None:
    import pandas as pd
    with storage.tx() as con:
        rows = [dict(r) for r in con.execute("SELECT * FROM evaluation_results").fetchall()]
    if not rows:
        return
    flat = []
    for r in rows:
        m = json.loads(r["metrics_json"])
        m.pop("agent_time_s", None)
        flat.append({"experiment": r["experiment"], "scenario_id": r["scenario_id"], "mode": r["mode"], "model": r["model"], **m})
    df = pd.DataFrame(flat)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(RESULTS_DIR / "benchmark_results.csv", index=False)
    (RESULTS_DIR / "benchmark_results.json").write_text(json.dumps(flat, ensure_ascii=False, indent=1), encoding="utf-8")
    num = df.select_dtypes("number").columns
    summ = df.groupby(["experiment", "mode", "model"])[list(num)].mean().round(4).reset_index()
    summ.insert(3, "n", df.groupby(["experiment", "mode", "model"]).size().values)
    summ.to_csv(RESULTS_DIR / "summary.csv", index=False)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--experiments", nargs="+", default=["A", "B", "C", "D"], choices=list(CALLS))
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--yes", action="store_true", help="tahmini API çağrısını onaylıyorum")
    ap.add_argument("--mode", choices=["live", "test"], default=None)
    args = ap.parse_args()
    settings = Settings()
    if args.mode:
        settings.mode = args.mode
    scen = load_scenarios(args.pilot, args.limit)
    storage = Storage(DATA_DIR / "evaluation_runs.db")
    eng = SimulationEngine(settings, storage=storage)
    model = eng.llm.model_name
    todo = [(e, s) for e in args.experiments for s in scen if not storage.evaluation_done(e, s["scenario_id"], eng.mode, model)]
    lo, hi = estimate([e for e, _ in todo], 1) if todo else (0, 0)
    print(f"Mod: {eng.mode} · model: {model} · bekleyen çalıştırma: {len(todo)} · tahmini API isteği: {lo}–{hi}")
    if args.estimate:
        return 0
    if eng.mode == "live" and not args.yes:
        print("Live Mode'da çalıştırmak için tahmini çağrı sayısını onaylayıp --yes ekleyin.")
        return 1
    if eng.mode != "live":
        print("UYARI: Live dışı mod. Sonuçlar mode sütunuyla ayrılır; akademik ölçüm değildir.")
    for exp, sc in todo:
        try:
            m = run_one(eng, exp, sc)
        except QuotaExceededError as exc:
            print(f"Kota doldu, durduruldu (kaldığı yerden devam edilebilir): {exc}")
            break
        except (LLMError, RuntimeError) as exc:
            m = {"error": str(exc)[:300], "schema_ok": 0}
            print(f"[{exp} {sc['scenario_id']}] hata: {str(exc)[:120]}")
        storage.save_evaluation(exp, sc["scenario_id"], eng.mode, model, m)
        print(f"[{exp} {sc['scenario_id']}] tamamlandı")
    write_summary(storage)
    print(f"Sonuçlar: {RESULTS_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
