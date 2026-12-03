"""E2: ground-truth agreement on 240 synthetic contracts + charts.

Reads a corpus-pass JSONL (from run_corpus_pass.py) and computes TP/FP/FN/TN,
precision, recall, F1 for 4 rule-vs-ground-truth pairs, plus recall by
category. Writes experiments/results/e2_metrics.json and charts.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

jsonl_path = Path(sys.argv[1])
rows = [json.loads(line) for line in jsonl_path.open(encoding="utf-8")]
print(f"rows={len(rows)}")

PAIRS = [
    ("RISK_LIABILITY_001", "has_uncapped_liability", lambda r: bool(r["has_uncapped_liability"])),
    ("RISK_RENEWAL_001", "auto_renew", lambda r: bool(r["auto_renew"])),
    ("RISK_ARB_001", "arbitration_seat in {Singapore, London}",
     lambda r: r["arbitration_seat"] in ("Singapore", "London")),
    ("RISK_GOV_001", "governing_law not containing 'India'",
     lambda r: "india" not in str(r["governing_law"]).lower()),
]


def prf(tp: int, fp: int, fn: int) -> dict:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {"precision": round(precision, 3), "recall": round(recall, 3), "f1": round(f1, 3)}


results = {}
for rule_id, gt_label, gt_fn in PAIRS:
    tp = fp = fn = tn = 0
    by_cat: dict[str, dict[str, int]] = {}
    for r in rows:
        if "error" in r:
            continue
        pred = rule_id in r["rule_ids"]
        gt = gt_fn(r)
        cat = r["category"]
        d = by_cat.setdefault(cat, {"n": 0, "n_gt_pos": 0, "tp": 0, "fn": 0})
        d["n"] += 1
        if gt:
            d["n_gt_pos"] += 1
        if pred and gt:
            tp += 1
            d["tp"] += 1
        elif pred and not gt:
            fp += 1
        elif not pred and gt:
            fn += 1
            d["fn"] += 1
        else:
            tn += 1
    metrics = {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "n": tp + fp + fn + tn,
               "gt_label": gt_label, **prf(tp, fp, fn)}
    metrics["recall_by_category"] = {
        cat: {"n": d["n"], "n_gt_pos": d["n_gt_pos"], "tp": d["tp"], "fn": d["fn"],
              "recall": round(d["tp"] / (d["tp"] + d["fn"]), 3) if (d["tp"] + d["fn"]) else None}
        for cat, d in sorted(by_cat.items())
    }
    results[rule_id] = metrics
    print(rule_id, json.dumps({k: v for k, v in metrics.items() if k != "recall_by_category"}))

out = Path("experiments/results/e2_metrics.json")
out.write_text(json.dumps(results, indent=2), encoding="utf-8")
print(f"wrote {out}")

# Chart 1: precision / recall / F1 per rule
rules = list(results)
x = range(len(rules))
fig, ax = plt.subplots(figsize=(9, 5))
w = 0.25
ax.bar([i - w for i in x], [results[r]["precision"] for r in rules], w, label="Precision")
ax.bar(list(x), [results[r]["recall"] for r in rules], w, label="Recall")
ax.bar([i + w for i in x], [results[r]["f1"] for r in rules], w, label="F1")
ax.set_xticks(list(x))
ax.set_xticklabels([r.replace("RISK_", "") for r in rules], fontsize=8)
ax.set_ylim(0, 1.05)
ax.set_title("E2: rule vs ground-truth agreement (240 synthetic contracts)")
ax.legend()
fig.tight_layout()
fig.savefig("experiments/results/charts/e2_agreement.png", dpi=120)

# Chart 2: recall by category per rule
cats = sorted({c for r in rules for c in results[r]["recall_by_category"]})
fig, ax = plt.subplots(figsize=(11, 5))
w = 0.2
for k, rule in enumerate(rules):
    vals = [results[rule]["recall_by_category"].get(c, {}).get("recall") or 0.0 for c in cats]
    ax.bar([i + (k - 1.5) * w for i in range(len(cats))], vals, w, label=rule.replace("RISK_", ""))
ax.set_xticks(range(len(cats)))
ax.set_xticklabels(cats, fontsize=8, rotation=20)
ax.set_ylim(0, 1.05)
ax.set_title("E2: recall by synthetic category (n_gt_pos in e2_metrics.json)")
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig("experiments/results/charts/e2_recall_by_category.png", dpi=120)
print("charts written")
