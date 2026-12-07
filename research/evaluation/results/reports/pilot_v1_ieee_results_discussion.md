# Results and Discussion (Draft)

> **Note:** Generated from run `pilot_v1` (PILOT — preliminary). All numbers below are directly measured; unexecuted ablations or full-benchmark cells are marked `[PENDING_FULL_EVALUATION]`.

## A. Overall NL-to-SQL Execution Accuracy

- **Configuration A** ($n=10$): Final execution accuracy reached **70.0%** (95% Wilson CI: [39.68%, 89.22%]), compared to **70.0%** before bounded self-correction, with mean end-to-end latency of **5836.05 ms** (median 4671.38 ms, p95 11608.35 ms).
- **Configuration B** ($n=10$): Final execution accuracy reached **80.0%** (95% Wilson CI: [49.02%, 94.33%]), compared to **80.0%** before bounded self-correction, with mean end-to-end latency of **5172.42 ms** (median 5058.32 ms, p95 7191.14 ms).
- **Configuration C** ($n=10$): Final execution accuracy reached **60.0%** (95% Wilson CI: [31.27%, 83.18%]), compared to **60.0%** before bounded self-correction, with mean end-to-end latency of **12262.79 ms** (median 8138.36 ms, p95 31623.43 ms).
- **Configuration D** ($n=10$): Final execution accuracy reached **60.0%** (95% Wilson CI: [31.27%, 83.18%]), compared to **60.0%** before bounded self-correction, with mean end-to-end latency of **12616.7 ms** (median 8296.85 ms, p95 33140.07 ms).

## B. Schema Retrieval Effectiveness

Configuration A does not perform vector retrieval (N/A). Across retrieval-enabled configurations (B, C, D):

- **Configuration B:** Macro Precision@K = 0.3721, Recall@K = 0.9357, F1 = 0.4937 (Table P/R = 0.2762/1.0, Column P/R = 0.3926/0.905).
- **Configuration C:** Macro Precision@K = 0.3771, Recall@K = 0.8881, F1 = 0.4917 (Table P/R = 0.2007/1.0, Column P/R = 0.3919/0.835).
- **Configuration D:** Macro Precision@K = 0.354, Recall@K = 0.8381, F1 = 0.463 (Table P/R = 0.2007/1.0, Column P/R = 0.3419/0.735).

## C. SQL Safety & Bounded Self-Correction

On the 17-case AST safety benchmark, SQLGlot validation achieved Precision = 1.0, Recall = 1.0, F1 = 1.0.

## D. Threats to Validity and Scope

This study evaluates a single local 4B-parameter model (`qwen3.5:4b`) across two relational SQLite schemas (Northwind and Chinook). Full 40-question benchmark and standalone ablation runs are `[PENDING_FULL_EVALUATION]`.
