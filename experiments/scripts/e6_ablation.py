"""E6: ML booster ablation — compare booster-on vs booster-off corpus passes."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

on = [json.loads(l) for l in open("experiments/results/raw/e2e5_pass_on.jsonl", encoding="utf-8")]
off = [json.loads(l) for l in open("experiments/results/raw/e6_pass_off.jsonl", encoding="utf-8")]
assert len(on) == len(off) == 240

tot_on = sum(len(r.get("risk_ids", [])) for r in on)
tot_off = sum(len(r.get("risk_ids", [])) for r in off)
ml_on = sum(r.get("ml_finding_count", 0) for r in on)
ml_off = sum(r.get("ml_finding_count", 0) for r in off)

changed = 0
examples = []
for a, b in zip(on, off):
    if set(a.get("risk_ids", [])) != set(b.get("risk_ids", [])):
        changed += 1
        if len(examples) < 5:
            examples.append({"file": a["file_path"],
                             "only_on": sorted(set(a.get("risk_ids", [])) - set(b.get("risk_ids", [])))[:3],
                             "only_off": sorted(set(b.get("risk_ids", [])) - set(a.get("risk_ids", [])))[:3]})

summary = {
    "booster_on": {"total_findings": tot_on, "ml_findings": ml_on},
    "booster_off": {"total_findings": tot_off, "ml_findings": ml_off},
    "contracts_changed": changed,
    "examples": examples,
}
Path("experiments/results/e6_ablation.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))

fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(["Booster ON", "Booster OFF"], [tot_on, tot_off], color=["#4c72b0", "#c44e52"], label="Total findings")
ax.bar(["Booster ON", "Booster OFF"], [ml_on, ml_off], color=["#55a868", "#dd8452"], label="ML_RISK_001 findings")
ax.set_title(f"E6: ML booster ablation on 240 synthetic contracts (changed risk-id sets: {changed})")
ax.legend()
fig.tight_layout()
fig.savefig("experiments/results/charts/e6_ablation.png", dpi=120)
print("chart written")
