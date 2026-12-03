"""Parse pytest junit XML (E1): totals, failures, errors, skips, failing names."""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET

path = sys.argv[1]
root = ET.parse(path).getroot()
suites = root.findall("testsuite") if root.tag == "testsuites" else [root]

totals = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0, "time": 0.0}
failing = []
for suite in suites:
    for k in ("tests", "failures", "errors", "skipped"):
        totals[k] += int(suite.get(k, 0))
    totals["time"] += float(suite.get("time", 0.0))
    for case in suite.findall("testcase"):
        fail = case.find("failure")
        err = case.find("error")
        skip = case.find("skipped")
        name = f"{case.get('classname', '')}::{case.get('name', '')}"
        if fail is not None:
            failing.append(("FAILED", name, (fail.get("message") or "")[:120]))
        elif err is not None:
            failing.append(("ERROR", name, (err.get("message") or "")[:120]))
        elif skip is not None:
            pass

print(f"total={totals['tests']} passed={totals['tests'] - totals['failures'] - totals['errors'] - totals['skipped']} "
      f"failed={totals['failures']} errors={totals['errors']} skipped={totals['skipped']} time_sec={totals['time']:.1f}")
print(f"failing_or_erroring={len(failing)}")
for kind, name, msg in failing:
    print(f"{kind} {name} :: {msg}")
