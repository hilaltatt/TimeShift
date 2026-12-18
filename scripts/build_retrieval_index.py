"""TF-IDF indeksini kurar ve etiketli sorgu kümesiyle RAG Recall@K / Precision@K ölçer.

Etiketler data/evaluation/rag_queries.json içindedir (proje ekibince elle etiketlendi).
Bu ölçüm LLM içermez; tamamen deterministiktir ve gerçek bir ölçümdür.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

import _bootstrap  # noqa: F401
from config import EVAL_DATA_DIR, RESULTS_DIR
from core.retriever import Retriever


def evaluate(r: Retriever, queries: list[dict], ks=(1, 3, 5)) -> dict:
    res = {}
    for k in ks:
        rec_ev, prec_src, rec_src = [], [], []
        for q in queries:
            hits = r.search(q["query"], k=k)
            ids = [h.source_id for h in hits]
            rec_ev.append(float(any(h.event_id == q["event_id"] for h in hits)))
            rel = set(q.get("relevant_source_ids", []))
            if rel:
                tp = len(rel & set(ids))
                rec_src.append(tp / len(rel))
                prec_src.append(tp / k)
        res[f"k={k}"] = {"event_hit_rate": round(sum(rec_ev) / len(rec_ev), 3),
                         "source_recall": round(sum(rec_src) / len(rec_src), 3) if rec_src else None,
                         "source_precision": round(sum(prec_src) / len(prec_src), 3) if prec_src else None}
    return res


def main() -> int:
    r = Retriever()
    queries = json.loads((EVAL_DATA_DIR / "rag_queries.json").read_text(encoding="utf-8"))
    stats = {"n_chunks": len(r.chunks), "vocabulary": len(r.vectorizer.vocabulary_), "n_queries": len(queries),
             "metrics": evaluate(r, queries), "measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "note": "Sorgular Türkçe, bilgi tabanı İngilizce. Ölçüm LLM içermez."}
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "rag_retrieval_eval.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
