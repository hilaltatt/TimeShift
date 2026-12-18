"""Veri setlerini KONTROLLÜ indirir (varsayılan bütçe 250 MB).

Önce boyut/format bilgisini toplar, bütçeyi aşan indirmeyi kullanıcı onayı (--allow-large)
olmadan yapmaz. Değerlendirme verisi (WhatIfBench) ayrı klasöre (data/evaluation) iner ve
hiçbir prompt/RAG/few-shot dosyasına karıştırılmaz.

Kullanım:
    python scripts/download_datasets.py --inspect          # yalnızca boyut ve dosya listesi
    python scripts/download_datasets.py                    # bütçe dahilindekileri indir
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import _bootstrap  # noqa: F401
from config import EVAL_DATA_DIR, PROCESSED_DIR, RAW_DIR

BUDGET_MB = 250
HF = {
    "counterfactual_history_reasoning": {"repo": "strickvl/counterfactual_history_reasoning", "dest": RAW_DIR / "counterfactual_history_reasoning", "role": "few-shot yapı örnekleri (sentetik)"},
    "WhatIfBench": {"repo": "zju-gt/WhatIfBench", "dest": EVAL_DATA_DIR / "whatifbench", "role": "bağımsız değerlendirme"},
}
HISTORYBANK = {"url": "https://github.com/mandalbiswadip/history-bank", "dest": RAW_DIR / "history-bank"}
EVENTKG = {"url": "https://eventkg.l3s.uni-hannover.de/data.html",
           "note": "EventKG tam sürümü çok GB boyutundadır; otomatik indirilmez. Küçük alt küme için kullanıcı onayı gerekir."}


def hf_inspect(repo: str) -> dict:
    from huggingface_hub import HfApi
    api = HfApi()
    info = api.dataset_info(repo, files_metadata=True)
    files = [{"path": s.rfilename, "bytes": s.size or 0} for s in info.siblings or []]
    card = getattr(info, "card_data", None) or {}
    lic = card.get("license") if hasattr(card, "get") else None
    return {"repo": repo, "license": lic, "files": files, "total_mb": round(sum(f["bytes"] for f in files) / 1e6, 2),
            "gated": getattr(info, "gated", None)}


def hf_download(repo: str, dest: Path, files: list[dict]) -> list[str]:
    from huggingface_hub import hf_hub_download
    dest.mkdir(parents=True, exist_ok=True)
    keep = [f["path"] for f in files if f["path"].endswith((".parquet", ".json", ".jsonl", ".csv", "README.md"))]
    out = []
    for path in keep:
        out.append(hf_hub_download(repo, path, repo_type="dataset", local_dir=str(dest)))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inspect", action="store_true", help="yalnızca boyut ve dosya listesi")
    ap.add_argument("--allow-large", action="store_true", help=f"{BUDGET_MB} MB bütçesini aşmaya izin ver (kullanıcı onayı)")
    args = ap.parse_args()
    report: dict = {}
    used_mb = 0.0
    for name, cfg in HF.items():
        try:
            info = hf_inspect(cfg["repo"])
            report[name] = {"access": "ok", **info, "role": cfg["role"]}
            print(f"[{name}] {info['total_mb']} MB, {len(info['files'])} dosya, lisans={info['license']}")
        except Exception as exc:  # erişim yok / ağ engeli
            report[name] = {"access": "failed", "error": f"{type(exc).__name__}: {str(exc)[:200]}", "role": cfg["role"]}
            print(f"[{name}] ERİŞİLEMEDİ: {exc}")
            continue
        if args.inspect:
            continue
        if used_mb + info["total_mb"] > BUDGET_MB and not args.allow_large:
            print(f"  → bütçe aşılır ({used_mb + info['total_mb']:.1f} MB > {BUDGET_MB}); --allow-large olmadan indirilmedi.")
            report[name]["downloaded"] = False
            continue
        if not info.get("license"):
            print("  → lisans bilgisi bulunamadı; otomatik dahil edilmedi. Lisansı elle doğrulayıp tekrar çalıştırın.")
            report[name]["downloaded"] = False
            continue
        try:
            paths = hf_download(cfg["repo"], cfg["dest"], info["files"])
            used_mb += info["total_mb"]
            report[name]["downloaded"] = True
            report[name]["local_files"] = [str(Path(p).relative_to(Path.cwd())) if Path(p).is_relative_to(Path.cwd()) else p for p in paths]
        except Exception as exc:
            report[name]["downloaded"] = False
            report[name]["error"] = str(exc)[:200]
            print(f"  → indirme hatası: {exc}")

    # HistoryBank: yalnızca kod deposu; küçük olduğu için sığ klon
    hb = HISTORYBANK["dest"]
    if args.inspect:
        report["HistoryBank"] = {"access": "not_checked_in_inspect"}
    elif hb.exists():
        report["HistoryBank"] = {"access": "ok", "local": str(hb)}
    else:
        r = subprocess.run(["git", "clone", "--depth", "1", HISTORYBANK["url"], str(hb)], capture_output=True, text=True)
        report["HistoryBank"] = {"access": "ok" if r.returncode == 0 else "failed", "stderr": r.stderr[-200:]}
    if hb.exists():
        data_files = [p for p in hb.rglob("*") if p.suffix in (".json", ".jsonl", ".csv", ".tsv", ".parquet") and ".git" not in p.parts]
        report["HistoryBank"]["data_files_found"] = len(data_files)
        report["HistoryBank"]["note"] = ("Depoda veri dosyası yok; yalnızca Wikipedia/OnThisDay ön işleme kodu var."
                                         if not data_files else "Veri dosyaları bulundu.")
    report["EventKG"] = {"access": "manual", **EVENTKG}
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    (PROCESSED_DIR / "download_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRapor: {PROCESSED_DIR / 'download_report.json'}  ·  kullanılan bütçe ≈ {used_mb:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
