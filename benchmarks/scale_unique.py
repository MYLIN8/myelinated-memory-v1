"""Time warm recall over distinct records with broad and selective queries."""
import json
import statistics

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from myelinate import MyelinatedMemory


def measure(bm25, size=100000):
    start = time.perf_counter()
    engine = MyelinatedMemory(in_memory=True, bm25=bm25)
    for i in range(size):
        engine.add("Project p%d region r%d owner user%d ticket t%d" %
                   (i % 50, i % 17, i % 200, i), memory_id=str(i), now=i)
    assert engine.size() == size
    result = {"stored": size, "ingest_s": time.perf_counter() - start}
    for name, template in [("broad", "p%d r%d"), ("selective", "t%d user%d")]:
        samples = []
        for i in range(31):
            query = template % (i, i % 17)
            start = time.perf_counter()
            recall = engine.recall(query=query, now=size+i)
            samples.append(1000 * (time.perf_counter() - start))
            assert recall.chars <= recall.budget
        result[name] = {"first_ms": samples[0], "median_ms": statistics.median(samples[1:]),
                        "p95_ms": sorted(samples[1:])[28]}
    return result


if __name__ == "__main__":
    print(json.dumps({"M14": measure(False), "M15": measure(True)}, indent=2))
