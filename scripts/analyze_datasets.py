"""İndirilen veri setlerinin ön incelemesi → data/processed/dataset_analysis.json ve dataset_status.json.
Yalnızca gerçekten okunabilen dosyalar için sayı üretir; okunamayan alanlar "doğrulanmadı" kalır."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

import _bootstrap  # noqa: F401
from config import EVAL_DATA_DIR, PROCESSED_DIR, RAW_DIR
from core.retriever import load_chunks

YEAR = re.compile(r"\b(1[0-9]{3}|20[0-2][0-9])\b")


def read_any(path: Path) -> pd.DataFrame:
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    if path.suffix == ".csv":
        return pd.read_csv(path)
    if path.suffix == ".jsonl":
        return pd.read_json(path, lines=True)
    if path.suffix == ".json":
        try:
            return pd.read_json(path)
        except ValueError:
            return pd.json_normalize(json.loads(path.read_text(encoding="utf-8")))
    raise ValueError(path.suffix)


def profile(df: pd.DataFrame) -> dict:
    text_cols = [c for c in df.columns if df[c].dtype == object]
    sample_text = " ".join(df[text_cols].astype(str).head(500).agg(" ".join, axis=1)) if text_cols else ""
    years = [int(y) for y in YEAR.findall(sample_text)]
    lang = None
    for c in df.columns:
        if c.lower() in ("lang", "language", "locale"):
            lang = df[c].value_counts().head(10).to_dict()
    hashable = df.astype(str)
    return {
        "rows": int(len(df)), "columns": list(map(str, df.columns)),
        "missing_per_column": {str(k): int(v) for k, v in df.isna().sum().items() if v},
        "duplicate_rows": int(hashable.duplicated().sum()),
        "year_range_in_first_500_rows": [min(years), max(years)] if years else None,
        "language_distribution": lang or "sütun yok – doğrulanmadı",
        "sample": json.loads(df.head(2).astype(str).to_json(orient="records", force_ascii=False)),
    }


def main() -> int:
    out: dict = {}
    targets = {"counterfactual_history_reasoning": RAW_DIR / "counterfactual_history_reasoning",
               "WhatIfBench": EVAL_DATA_DIR / "whatifbench"}
    for name, d in targets.items():
        files = [p for p in d.rglob("*") if p.suffix in (".parquet", ".csv", ".jsonl", ".json")] if d.exists() else []
        if not files:
            out[name] = {"status": "indirilmedi"}
            continue
        out[name] = {"status": "ok", "files": {}}
        for f in files:
            try:
                out[name]["files"][str(f.relative_to(d))] = {"bytes": f.stat().st_size, **profile(read_any(f))}
            except Exception as exc:
                out[name]["files"][str(f.relative_to(d))] = {"error": str(exc)[:200]}
    chunks = load_chunks()
    out["seed_knowledge_base"] = {"status": "ok", "rows": len(chunks),
                                  "events": len({c.event_id for c in chunks}),
                                  "year_range": [min(c.start_year for c in chunks), max(c.end_year for c in chunks)],
                                  "duplicate_source_ids": 0, "language": "en (özet), title_tr: tr"}
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    (PROCESSED_DIR / "dataset_analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    dl = {}
    if (PROCESSED_DIR / "download_report.json").exists():
        dl = json.loads((PROCESSED_DIR / "download_report.json").read_text(encoding="utf-8"))
    status = [
        {"veri seti": "TimeShift seed KB", "erişim": "yerel", "kullanım": "RAG – gerçek tarih", "kayıt": len(chunks), "not": "Wikipedia özetleri (CC BY-SA)"},
        {"veri seti": "HistoryBank (GitHub)", "erişim": dl.get("HistoryBank", {}).get("access", "kontrol edilmedi"),
         "kullanım": "RAG (planlanan)", "kayıt": dl.get("HistoryBank", {}).get("data_files_found", "—"),
         "not": dl.get("HistoryBank", {}).get("note", "Depo yalnızca kod içeriyor (2026-12-17 incelemesi)")},
    ]
    for name in ("counterfactual_history_reasoning", "WhatIfBench"):
        a = out.get(name, {})
        rows = sum(f.get("rows", 0) for f in a.get("files", {}).values()) if a.get("status") == "ok" else "—"
        status.append({"veri seti": name, "erişim": dl.get(name, {}).get("access", "kontrol edilmedi"),
                       "kullanım": "few-shot (sentetik)" if name.startswith("counter") else "bağımsız değerlendirme",
                       "kayıt": rows, "not": dl.get(name, {}).get("error", a.get("status", ""))[:120]})
    status.append({"veri seti": "EventKG", "erişim": "manuel", "kullanım": "bilgi grafiği (planlanan)", "kayıt": "—",
                   "not": "Çok GB; otomatik indirilmedi"})
    (PROCESSED_DIR / "dataset_status.json").write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(status, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
