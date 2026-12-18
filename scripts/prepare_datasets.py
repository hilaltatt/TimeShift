"""Veri alt kümelerini hazırlar.

1) counterfactual_history_reasoning → prompts/few_shot_scenario.json
   Yalnızca KISA yapı alanları alınır (senaryo/müdahale + kısa sonuç). Uzun muhakeme metinleri
   (reasoning/thinking vb.) kopyalanmaz. Bu veri SENTETİKTİR, RAG'e girmez.
2) WhatIfBench → data/evaluation/whatifbench_history.jsonl (tarih/toplum alt kümeleri).
   Bu dosya hiçbir prompt, RAG veya few-shot dosyasına eklenmez.
"""
from __future__ import annotations

import json
import sys

import _bootstrap  # noqa: F401
from analyze_datasets import read_any
from config import EVAL_DATA_DIR, PROMPTS_DIR, RAW_DIR

LONG_FIELDS = ("reason", "think", "chain", "cot", "analysis", "explanation")
HIST_HINTS = ("history", "histor", "social", "society", "politic", "tarih")


def pick(row: dict, *cands) -> str | None:
    for k, v in row.items():
        if any(c in k.lower() for c in cands) and not any(l in k.lower() for l in LONG_FIELDS):
            if isinstance(v, str) and 10 < len(v) < 600:
                return v
    return None


def build_few_shot(max_examples: int = 3) -> bool:
    d = RAW_DIR / "counterfactual_history_reasoning"
    files = [p for p in d.rglob("*") if p.suffix in (".parquet", ".jsonl", ".json", ".csv")] if d.exists() else []
    if not files:
        print("counterfactual veri seti yok → elle yazılmış yer tutucu few-shot korunuyor.")
        return False
    df = read_any(files[0])
    print("counterfactual sütunları:", list(df.columns))
    ex = []
    for row in df.to_dict(orient="records"):
        scen = pick(row, "scenario", "question", "counterfactual", "premise", "prompt")
        cons = pick(row, "consequence", "outcome", "answer", "result")
        if scen and cons:
            ex.append({"source": "strickvl/counterfactual_history_reasoning (sentetik)",
                       "intervention": scen[:300], "short_outcome": cons[:300]})
        if len(ex) >= max_examples:
            break
    if not ex:
        print("Uygun kısa alan bulunamadı; sütun adlarını kontrol edip pick() eşleşmelerini güncelleyin.")
        return False
    (PROMPTS_DIR / "few_shot_scenario.json").write_text(json.dumps({
        "_meta": {"status": "dataset_derived", "dataset": "strickvl/counterfactual_history_reasoning",
                  "note": "Sentetik örnekler; yalnızca yapı örneği. Gerçek tarih kaynağı değildir. Uzun muhakeme metinleri alınmadı."},
        "examples": ex}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(ex)} few-shot örneği yazıldı.")
    return True


def build_whatif_subset() -> bool:
    d = EVAL_DATA_DIR / "whatifbench"
    files = [p for p in d.rglob("*") if p.suffix in (".parquet", ".jsonl", ".json", ".csv")] if d.exists() else []
    if not files:
        print("WhatIfBench yok → bağımsız değerlendirme alt kümesi oluşturulmadı.")
        return False
    out = EVAL_DATA_DIR / "whatifbench_history.jsonl"
    n = 0
    with out.open("w", encoding="utf-8") as fh:
        for f in files:
            df = read_any(f)
            for row in df.to_dict(orient="records"):
                blob = " ".join(str(v) for v in row.values()).lower()
                if any(h in blob for h in HIST_HINTS) or any(h in f.name.lower() for h in HIST_HINTS):
                    fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
                    n += 1
    print(f"WhatIfBench tarih/toplum alt kümesi: {n} kayıt → {out}")
    return True


if __name__ == "__main__":
    build_few_shot()
    build_whatif_subset()
    sys.exit(0)
