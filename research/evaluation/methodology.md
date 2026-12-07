# Methodology (IEEE Draft)

## A. SchemaSense NL-to-SQL Architecture
SchemaSense AI combines offline schema profiling with online vector retrieval and AST-validated SQL generation. During dataset preparation, table statistics, primary/foreign keys, and semantic descriptions are persisted to an isolated metadata store and encoded into 384-dimensional L2-normalized dense vectors using `all-MiniLM-L6-v2`, indexed with FAISS `IndexFlatIP`. At query time, top-$K$ ($K=8$) schema elements are retrieved, expanded by 1-hop foreign-key neighbors, and formatted into a grounded SQLite prompt for local inference using `qwen3.5:4b` via Ollama (`temperature=0.0`). Candidate SQL is parsed and validated using SQLGlot's SQLite AST checker prior to read-only execution, with up to two bounded self-correction attempts on validation or runtime errors.

## B. Experimental Design & Configurations
To isolate the contributions of vector retrieval, deterministic metadata, and LLM-enriched metadata under identical model and safety controls, we evaluate four configurations:
1. **Configuration A (Raw Schema Baseline):** Full structural SQLite schema (tables, columns, types, PKs, declared FKs) without semantic descriptions or vector retrieval.
2. **Configuration B (Structural Retrieval):** Structural-only schema corpus indexed with `all-MiniLM-L6-v2` and retrieved via FAISS ($K=8$, 1-hop expansion).
3. **Configuration C (Deterministic Semantic Metadata):** Deterministic statistical and rule-based table/column descriptions, roles, and aliases indexed via FAISS.
4. **Configuration D (Full SchemaSense Framework):** LLM-enriched semantic metadata generated once and frozen per dataset, indexed via FAISS.

All configurations share the exact same LLM (`qwen3.5:4b`), prompt structure, SQLGlot AST validation policy, read-only SQLite execution guard, and bounded retry budget ($\le 2$).

## C. Datasets and Gold SQL Verification
Experiments are conducted on two relational SQLite benchmarks: **Northwind** (13 tables, 11 populated, 13 declared FKs) and **Chinook** (11 tables, 11 declared FKs), with 20 questions per database (7 Easy, 7 Medium, 6 Hard; 40 total). Every Gold SQL query is validated through SQLGlot and executed against an isolated read-only database copy to record canonical expected results. Questions are tracked with explicit human-review status (`pending_human_review` until manually approved).

## D. Evaluation Metrics & Statistical Analysis
Primary correctness is measured by **Execution Accuracy** (initial and post-correction), comparing normalized result sets with configurable numeric tolerance ($10^{-4}$) and order sensitivity where semantically required; truncated results are never marked correct. Secondary metrics include SQLGlot-normalized **Exact Match**, **SQL Validation Rate**, **Execution Success Rate**, **Retrieval Precision/Recall/F1@K** (marked N/A for Configuration A), stage-wise **Latency** (mean, median, p95, separating one-time metadata preparation), and a separate 17-case **SQL Safety** confusion matrix. Paired binary outcomes are compared using 95% Wilson confidence intervals and McNemar's test.

## E. Scope Limitation
This initial evaluation is limited to two relational SQLite databases (Northwind and Chinook) and a single local 4B-parameter model (`qwen3.5:4b`). Results should not be generalized to large multi-domain benchmarks (e.g., Spider) or larger cloud models without further experiments.
