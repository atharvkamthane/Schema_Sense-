# Results and Discussion (Draft)

> **Note:** Generated from run `full_eval_v1` (EVALUATION). All numbers below are directly measured; unexecuted ablations or full-benchmark cells are marked `[PENDING_FULL_EVALUATION]`.

## A. Overall NL-to-SQL Execution Accuracy

- **Configuration A** ($n=40$): Final execution accuracy reached **77.5%** (95% Wilson CI: [62.5%, 87.68%]), compared to **77.5%** before bounded self-correction, with mean end-to-end latency of **6551.11 ms** (median 5114.71 ms, p95 15478.39 ms).
- **Configuration B** ($n=40$): Final execution accuracy reached **80.0%** (95% Wilson CI: [65.24%, 89.5%]), compared to **77.5%** before bounded self-correction, with mean end-to-end latency of **5894.72 ms** (median 5048.06 ms, p95 8598.93 ms).
- **Configuration C** ($n=40$): Final execution accuracy reached **80.0%** (95% Wilson CI: [65.24%, 89.5%]), compared to **75.0%** before bounded self-correction, with mean end-to-end latency of **11652.77 ms** (median 8125.05 ms, p95 34679.29 ms).
- **Configuration D** ($n=40$): Final execution accuracy reached **77.5%** (95% Wilson CI: [62.5%, 87.68%]), compared to **70.0%** before bounded self-correction, with mean end-to-end latency of **10858.84 ms** (median 8213.11 ms, p95 30697.45 ms).

## B. Schema Retrieval Effectiveness

Configuration A does not perform vector retrieval (N/A). Across retrieval-enabled configurations (B, C, D):

- **Configuration B:** Macro Precision@K = 0.3954, Recall@K = 0.8027, F1 = 0.4916 (Table P/R = 0.3104/0.9771, Column P/R = 0.3668/0.7443).
- **Configuration C:** Macro Precision@K = 0.4169, Recall@K = 0.8144, F1 = 0.5099 (Table P/R = 0.2524/1.0, Column P/R = 0.3988/0.7382).
- **Configuration D:** Macro Precision@K = 0.413, Recall@K = 0.8027, F1 = 0.5065 (Table P/R = 0.2537/1.0, Column P/R = 0.3956/0.7138).

## C. SQL Safety & Bounded Self-Correction

On the 17-case AST safety benchmark, SQLGlot validation achieved Precision = 1.0, Recall = 1.0, F1 = 1.0.

## D. Threats to Validity and Scope

This study evaluates a single local 4B-parameter model (`qwen3.5:4b`) across two relational SQLite schemas (Northwind and Chinook).
