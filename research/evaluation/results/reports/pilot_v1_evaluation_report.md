# SchemaSense AI NL-to-SQL Evaluation Report (`pilot_v1`)

- **Mode:** Pilot Evaluation (preliminary)
- **Timestamp (UTC):** `2026-12-07T14:43:02.373647+00:00`
- **Model:** `qwen3.5:4b` (temperature=`0.0`, max_retries=`2`)
- **Total Question-Configuration Evaluations:** `40`
- **Source Database Hashes Preserved:** `True`

## Configuration Summary

| Config | N | Init Exec Acc | Final Exec Acc | Exact Match | Init Valid | Final Valid | Exec Success | Mean Latency (ms) | Median (ms) | P95 (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 10 | 70.0% | 70.0% | 20.0% | 90.0% | 100.0% | 100.0% | 5836.05 | 4671.38 | 11608.35 |
| B | 10 | 80.0% | 80.0% | 20.0% | 100.0% | 100.0% | 100.0% | 5172.42 | 5058.32 | 7191.14 |
| C | 10 | 60.0% | 60.0% | 20.0% | 80.0% | 80.0% | 80.0% | 12262.79 | 8138.36 | 31623.43 |
| D | 10 | 60.0% | 60.0% | 20.0% | 80.0% | 80.0% | 80.0% | 12616.7 | 8296.85 | 33140.07 |

## Statistical Analysis (Preliminary if n < 30)

- **Config A vs B** (n=10): 70.0% -> 80.0% (diff=+10.00 pp, McNemar p=1.0, significant=False)
- **Config A vs C** (n=10): 70.0% -> 60.0% (diff=-10.00 pp, McNemar p=1.0, significant=False)
- **Config A vs D** (n=10): 70.0% -> 60.0% (diff=-10.00 pp, McNemar p=1.0, significant=False)
- **Config B vs D** (n=10): 80.0% -> 60.0% (diff=-20.00 pp, McNemar p=0.5, significant=False)
- **Config C vs D** (n=10): 60.0% -> 60.0% (diff=+0.00 pp, McNemar p=1.0, significant=False)

## SQL Safety Suite
- **Cases:** 17 (5 safe, 12 unsafe)
- **TP (Unsafe Blocked):** 12, **FP:** 0, **TN:** 5, **FN:** 0
- **Precision / Recall / F1:** 1.0 / 1.0 / 1.0

## Limitations
- Evaluation is strictly scoped to two SQLite relational databases (Northwind and Chinook).
- Candidate questions are pending human review unless explicitly marked `approved_for_evaluation`.
- Small sample sizes in pilot runs are preliminary and cannot support broad generalization claims.

## Generated Artifacts
- **Tables:** `research/evaluation/results/tables/pilot_v1/`
- **Charts:** `research/evaluation/results/charts/pilot_v1/`
