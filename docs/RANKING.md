# Indexed retrieval and large-store evaluation

M15 is the new default on this branch. M14 keeps the previous cosine ranker.
Both use the same exact identity rules, reinforcement, pin priority, decay and
character packer. Pass `bm25=False` to MyelinatedMemory to use M14. Existing
JSON files need no migration. The public `similarity_scores()` method still
returns cosine scores. Use `candidate_pool()` for the actual retrieval order.

## Evidence and answers

On seed 0, 209 questions with a 2,200-character budget yielded the following
[offline comparison](ranking/comparison.md). The oracle checks text containment.

| Metric | M14 | M15 |
|---|---:|---:|
| Evidence found | 187/209 | 191/209 |
| Public LoCoMo subset | 41/60 | 45/60 |
| Ranking nDCG@10 | 0.703 | 0.747 |
| Packed nDCG@10 | 0.693 | 0.723 |
| Mean reciprocal rank | 0.672 | 0.717 |
| Characters per evidence hit | 1,293 | 1,267 |
| Oracle answers correct | 114/209 | 114/209 |

All four additional hits came from LoCoMo. M3k, the BM25 control using the
engine packer, still led on packed nDCG (0.738). M4 scored higher on answer
containment (0.569). No live model judge was used. The historical benchmark
verdict remains 4/6 for its original reference arm.

Seed 0 informed parameter selection. Standard BM25 with b=0.75 scored 0.716
on ranking. Reducing b to 0.25 and filtering function words improved ordering
but dropped five oracle answers. Letting weak overlaps fill unused pool slots
recovered those answers. Negations remain informative. On seeds 3 and 4 the
ranking changed from 0.706 to 0.749 and 0.701 to 0.748 respectively.
These runs share public and curated questions. The [paired results](ranking/paired.json)
include a descriptive query bootstrap interval for the seed 0 difference
(+0.024 to +0.065). Tuning and shared conversations limit generalisation.

## Latency and costs

Local macOS, Python 3.12.16. Times are in milliseconds for in-memory recall.
The standard 60-day replay measures the median of three five-query pass maxima.
With five queries the reported p95 is the maximum, so treat it as indicative.

| Adds | Distinct stored | M14 p95 | M15 p95 |
|---:|---:|---:|---:|
| 10,000 | 10,000 | 10.78 | 1.90 |
| 50,000 | 31,276 | 35.76 | 2.92 |

The [distinct-record probe](ranking/unique.json) keeps 100,000 records and
times 30 changing queries per family after a first call. Broad queries match
thousands of notes. Selective queries match about 500.

| Family | M14 warm median | M15 warm median | M15 first call | M15 warm p95 |
|---|---:|---:|---:|---:|
| Broad | 83.23 | 3.94 | 5.17 | 4.16 |
| Selective | 76.34 | 1.42 | 24.55 | 1.52 |

M14 and M15 both skip eager fuzzy duplicate sketches in exact mode. Building
BM25 postings increased 100k ingest from 0.160 s on this revised M14 to
0.405 s on M15. A [separate run of the original engine](ranking/before.json)
at 2475f30 took 0.937 s to ingest and 98.91/92.79 ms for warm median recall.
Timing varies by machine and load. No peak RAM, disk save or MCP transport
measurements are included. File-backed writes still copy and save the store.

## How it works

An inverted index stores live term counts and document lengths. BM25 uses
k1=1.2 and b=0.25. Rare terms take priority at the 48-term cap. A full pool
keeps all ties at the cutoff for strength ordering, plus pins. Sparse queries
can reuse timestamp order within equal-score, equal-decay groups. Writes
invalidate this ordering. Boundary ties, heterogeneous scores and nonzero
strength priors can trigger full scans. Large common postings still cost time.
The synthetic 100k probe favours reuse because there are no intervening writes.

## Reproduce from the repository root

```sh
python3 benchmarks/public_locomo.py
python3 benchmarks/compare_ranking.py > /tmp/paired.json
python3 benchmarks/scale_unique.py > /tmp/unique.json
python3 benchmarks/run_bench.py --judge oracle --seed 0 --skip-scale --out /tmp/allfinal.json --report /tmp/allfinal.md
python3 benchmarks/test_repairs.py
```

The first command fetches the public dataset if missing. The remaining commands
run offline. The comparison uses only M14 and M15 for the two scale workloads.
