"""Paired retrieval evaluation. Run public_locomo.py once before this script."""
import json
import platform

import judge
import metrics
import public_locomo
import run_bench
import stats
from common import DEFAULT_BUDGET
from engines import build_arms


def compare(seed, arms):
    cases = run_bench.load_scenarios(["curated", "synthetic", "staleness", "locomo"],
                                     3, 20, seed)
    rows, ledger = run_bench.evaluate(cases, arms, judge.OracleJudge(), DEFAULT_BUDGET, 0)
    if any(c["errored"] or c["skipped"] for c in ledger.values()):
        raise RuntimeError("Incomplete evaluation")
    summary = {}
    scores = []
    for arm in arms:
        records = rows[arm.name]
        scores.append({r["query_id"]: metrics.ndcg(r) for r in records if r["evidence_ids"]})
        summary[arm.name] = metrics.summarize(records)
        summary[arm.name]["public_hit_rate"] = metrics.summarize(
            [r for r in records if r["source"] == run_bench.TIER_LABELS["locomo"]])["hit_rate"]
    old, new = scores
    if old.keys() != new.keys():
        raise RuntimeError("Unpaired query IDs")
    ids = sorted(old)
    summary["paired_ndcg"] = stats.paired_summary([new[i] for i in ids], [old[i] for i in ids])
    return summary


if __name__ == "__main__":
    if not public_locomo.available():
        raise SystemExit("Run python3 benchmarks/public_locomo.py first")
    arms = [a for a in build_arms() if a.name.startswith(("M14 ", "M15 "))]
    print(json.dumps({
        "python": platform.python_version(), "platform": platform.system(),
        "budget": DEFAULT_BUDGET,
        "quality": {seed: compare(seed, arms) for seed in (0, 3, 4)},
        "scale": [run_bench.scale_rows(arms, n, 60, 0) for n in (10000, 50000)],
    }, indent=2))
