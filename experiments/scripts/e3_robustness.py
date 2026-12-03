"""E3: wording robustness of RISK_LIABILITY_001 (uncapped-liability rule).

20 variant clauses express unlimited liability WITHOUT any phrase from the
rule's trigger list; 20 control clauses use the trigger phrases themselves.
Each clause is placed in experiments/case_template.txt and run through
analyse_bytes. Records fired/not fired plus the exact trigger wording found.
"""
from __future__ import annotations

import json
from pathlib import Path

from app.services.analyzer import analyse_bytes

TEMPLATE = Path("experiments/case_template.txt").read_text(encoding="utf-8")

# Trigger phrases exactly as in nlp/risk_scoring/rules.py::rule_uncapped_liability
TRIGGERS = [
    "unlimited liability",
    "without limitation of liability",
    "no limitation on liability",
    "shall be liable for all damages",
    "liable for any and all damages",
    "fully liable",
]

VARIANTS = [
    "The Provider's liability shall be unlimited.",
    "No cap applies to either party's liability under this Agreement.",
    "Liability of the Customer is not subject to any ceiling.",
    "The parties agree that damages may be recovered without any monetary limit.",
    "There is no maximum amount on the Supplier's aggregate liability.",
    "The Client's liability under this Agreement is uncapped.",
    "Damages payable by the Provider are not restricted in amount.",
    "The Provider accepts exposure without any upper bound.",
    "No monetary ceiling shall restrict the Customer's liability.",
    "The Supplier shall answer for losses in their entirety.",
    "Liability hereunder has no upper limit whatsoever.",
    "The quantum of damages recoverable from the Provider is unrestricted.",
    "The Provider bears the entire risk of loss with no limit on damages.",
    "Claims against the Customer may be made for any amount.",
    "The Provider's obligations in damages are boundless.",
    "Nothing in this clause shall cap the amount recoverable from the Supplier.",
    "Recovery against the Client shall not be confined to any fixed sum.",
    "The Supplier's exposure in damages is not capped at any figure.",
    "Liability of the Client extends to the full amount of any loss.",
    "The Provider shall make good all losses without limit of amount.",
]

CONTROLS = [
    "The Provider shall have unlimited liability arising out of this Agreement.",
    "The Customer shall bear unlimited liability for claims under the Statement of Work.",
    "Each party accepts unlimited liability for its own wilful misconduct.",
    "The Supplier is without limitation of liability in respect of all claims.",
    "The Client's obligation to pay damages is without limitation of liability.",
    "The Provider's indemnity is without limitation of liability for third-party claims.",
    "There is no limitation on liability of the Provider under this Agreement.",
    "The parties confirm there is no limitation on liability for confidentiality breaches.",
    "For avoidance of doubt, there is no limitation on liability of the Customer.",
    "The Provider shall be liable for all damages arising from the Services.",
    "In case of wilful default, the Supplier shall be liable for all damages.",
    "The Client shall be liable for all damages caused to the Supplier's systems.",
    "The Customer shall be liable for any and all damages claimed by third parties.",
    "The Provider shall be liable for any and all damages under the Statement of Work.",
    "Each party shall be liable for any and all damages resulting from its breach.",
    "The Provider shall be fully liable for all losses under this Agreement.",
    "The Supplier shall be fully liable regardless of the cause of loss.",
    "The Client shall be fully liable for infringement of third-party rights.",
    "The Provider shall be fully liable for breach of applicable law.",
    "Without prejudice to the foregoing, the Provider shall have unlimited liability.",
]

for i, v in enumerate(VARIANTS):
    hits = [t for t in TRIGGERS if t in v.lower()]
    assert not hits, f"variant {i} contains trigger {hits}"

TEMPLATE_MARK = "{clause}"


def run_set(name: str, clauses: list[str]) -> list[dict]:
    rows = []
    for i, sentence in enumerate(clauses):
        text = TEMPLATE.replace(TEMPLATE_MARK, sentence)
        res = analyse_bytes(text.encode("utf-8"), f"e3_{name}_{i:02d}.txt", contract_id=f"e3_{name}_{i:02d}")
        rule_ids = sorted({r.rule_id for r in res.risks})
        fired = "RISK_LIABILITY_001" in rule_ids
        triggers_found = [t for t in TRIGGERS if t in sentence.lower()]
        rows.append({
            "set": name,
            "index": i,
            "sentence": sentence,
            "fired": fired,
            "triggers_in_text": triggers_found,
            "trigger_wording_used": triggers_found[0] if fired and triggers_found else ("" if not fired else "UNKNOWN"),
            "rule_ids": rule_ids,
        })
        print(f"{name}[{i:02d}] fired={fired} triggers={triggers_found}", flush=True)
    return rows


rows = run_set("variant", VARIANTS) + run_set("control", CONTROLS)
out = Path("experiments/results/raw/e3_results.jsonl")
out.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")

variant_fired = sum(r["fired"] for r in rows if r["set"] == "variant")
control_fired = sum(r["fired"] for r in rows if r["set"] == "control")
summary = {
    "variant": {"n": len(VARIANTS), "fired": variant_fired, "recall": round(variant_fired / len(VARIANTS), 3)},
    "control": {"n": len(CONTROLS), "fired": control_fired, "recall": round(control_fired / len(CONTROLS), 3)},
}
Path("experiments/results/e3_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print("SUMMARY", json.dumps(summary))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(6, 4))
ax.bar(["Variant wording", "Control (trigger phrases)"],
       [summary["variant"]["recall"], summary["control"]["recall"]],
       color=["#c44e52", "#4c72b0"])
ax.set_ylim(0, 1.05)
ax.set_ylabel("Recall (RISK_LIABILITY_001 fired)")
ax.set_title("E3: uncapped-liability rule wording robustness (n=20 each)")
for i, v in enumerate([summary["variant"]["recall"], summary["control"]["recall"]]):
    ax.text(i, v + 0.03, f"{v:.3f}", ha="center")
fig.tight_layout()
fig.savefig("experiments/results/charts/e3_robustness.png", dpi=120)
print("chart written")
