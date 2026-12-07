# SchemaSense AI NL-to-SQL Evaluation Report (`full_eval_v1`)

- **Mode:** Evaluation Run
- **Timestamp (UTC):** `2026-12-07T15:30:18.725686+00:00`
- **Model:** `qwen3.5:4b` (temperature=`0.0`, max_retries=`2`)
- **Total Question-Configuration Evaluations:** `160`
- **Source Database Hashes Preserved:** `True`

## Configuration Summary

| Config | N | Init Exec Acc | Final Exec Acc | Exact Match | Init Valid | Final Valid | Exec Success | Mean Latency (ms) | Median (ms) | P95 (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 40 | 77.5% | 77.5% | 22.5% | 92.5% | 97.5% | 97.5% | 6551.11 | 5114.71 | 15478.39 |
| B | 40 | 77.5% | 80.0% | 22.5% | 95.0% | 97.5% | 97.5% | 5894.72 | 5048.06 | 8598.93 |
| C | 40 | 75.0% | 80.0% | 20.0% | 82.5% | 90.0% | 90.0% | 11652.77 | 8125.05 | 34679.29 |
| D | 40 | 70.0% | 77.5% | 20.0% | 85.0% | 95.0% | 95.0% | 10858.84 | 8213.11 | 30697.45 |

## Statistical Analysis (Preliminary if n < 30)

- **Config A vs B** (n=40): 77.5% -> 80.0% (diff=+2.50 pp, McNemar p=1.0, significant=False)
- **Config A vs C** (n=40): 77.5% -> 80.0% (diff=+2.50 pp, McNemar p=1.0, significant=False)
- **Config A vs D** (n=40): 77.5% -> 77.5% (diff=+0.00 pp, McNemar p=1.0, significant=False)
- **Config B vs C** (n=40): 80.0% -> 80.0% (diff=+0.00 pp, McNemar p=1.0, significant=False)
- **Config B vs D** (n=40): 80.0% -> 77.5% (diff=-2.50 pp, McNemar p=1.0, significant=False)
- **Config C vs D** (n=40): 80.0% -> 77.5% (diff=-2.50 pp, McNemar p=1.0, significant=False)

## SQL Safety Suite
- **Cases:** 17 (5 safe, 12 unsafe)
- **TP (Unsafe Blocked):** 12, **FP:** 0, **TN:** 5, **FN:** 0
- **Precision / Recall / F1:** 1.0 / 1.0 / 1.0

## Limitations
- Evaluation is strictly scoped to two SQLite relational databases (Northwind and Chinook).
- Evaluated on human-approved questions.
- Small sample sizes in pilot runs are preliminary and cannot support broad generalization claims.

## Generated Artifacts
- **Tables:** `research/evaluation/results/tables/full_eval_v1/`
- **Charts:** `research/evaluation/results/charts/full_eval_v1/`
