"""Corpus pass driver: E2/E5 (booster on) and E6 (booster off).

Analyses all 240 synthetic contracts via app.services.analyzer.analyse_path,
recording ground-truth fields, observed rule ids, per-contract timing, and
size. Writes one JSON record per line plus a progress log.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True, help="output JSONL path")
ap.add_argument("--log", required=True, help="progress log path")
ap.add_argument("--booster", choices=["on", "off"], default="on")
args = ap.parse_args()

if args.booster == "off":
    import app.services.analyzer as _a
    _a._augment_with_ml_risks = lambda clauses, flags: flags

from app.core.config import get_settings
from app.services.analyzer import analyse_path

settings = get_settings()
log = open(args.log, "w", encoding="utf-8")


def say(msg: str) -> None:
    print(msg, flush=True)
    log.write(msg + "\n")
    log.flush()


say(f"CONFIG enable_ml_encoder={settings.enable_ml_encoder} "
    f"enable_ocr_fallback={settings.enable_ocr_fallback} booster={args.booster}")

idx = json.load(open("data/fake_contracts/contracts_index.json", encoding="utf-8"))
say(f"index_entries={len(idx)}")

out = open(args.out, "w", encoding="utf-8")
t_all = time.perf_counter()
errors = 0
for i, entry in enumerate(idx):
    path = Path(entry["file_path"])
    chars = len(path.read_text(encoding="utf-8"))
    rec = {
        "index": entry["index"],
        "file_path": entry["file_path"],
        "category": entry["category"],
        "has_uncapped_liability": entry["has_uncapped_liability"],
        "auto_renew": entry["auto_renew"],
        "arbitration_seat": entry["arbitration_seat"],
        "governing_law": entry["governing_law"],
        "clause_count_gt": entry["clause_count"],
        "chars": chars,
    }
    t0 = time.perf_counter()
    try:
        res = analyse_path(path, contract_id=f"exp_{entry['index']:03d}")
        rec["elapsed_sec"] = round(time.perf_counter() - t0, 4)
        rec["rule_ids"] = sorted({r.rule_id for r in res.risks})
        rec["ml_finding_count"] = sum(1 for r in res.risks if r.rule_id == "ML_RISK_001")
        rec["risk_ids"] = sorted(r.risk_id for r in res.risks)
        rec["clause_count"] = len(res.clauses)
        rec["obligation_count"] = len(res.obligations)
    except Exception as exc:  # record exact error and continue (brief rule 6)
        errors += 1
        rec["elapsed_sec"] = round(time.perf_counter() - t0, 4)
        rec["error"] = f"{type(exc).__name__}: {exc}"
    out.write(json.dumps(rec) + "\n")
    out.flush()
    say(f"[{i + 1}/{len(idx)}] {entry['file_path']} {rec['elapsed_sec']}s "
        f"rules={len(rec.get('rule_ids', []))} err={rec.get('error', '')}")
out.close()
say(f"DONE contracts={len(idx)} errors={errors} TOTAL_WALL_SEC={time.perf_counter() - t_all:.2f}")
log.close()
