"""E5: speed and scaling stats + scatter chart from a corpus pass JSONL."""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
rows_ok = [r for r in rows if "error" not in r]
times = sorted(r["elapsed_sec"] for r in rows_ok)
n = len(times)
stats = {
    "n": n,
    "errors": len(rows) - n,
    "mean_sec": round(statistics.mean(times), 4),
    "median_sec": round(statistics.median(times), 4),
    "p95_sec": round(times[min(n - 1, int(0.95 * n))], 4),
    "max_sec": round(times[-1], 4),
    "min_sec": round(times[0], 4),
    "total_sum_sec": round(sum(times), 2),
}
print(json.dumps(stats, indent=2))
Path("experiments/results/e5_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")

fig, ax = plt.subplots(figsize=(7, 5))
ax.scatter([r["chars"] for r in rows_ok], [r["elapsed_sec"] for r in rows_ok], s=12, alpha=0.7)
ax.set_xlabel("contract length (characters)")
ax.set_ylabel("analysis time (seconds)")
ax.set_title(f"E5: analyse_path latency vs contract size (n={n} synthetic contracts)")
fig.tight_layout()
fig.savefig("experiments/results/charts/e5_speed.png", dpi=120)
print("chart written")
