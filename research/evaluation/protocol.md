# Research Protocol — SchemaSense AI NL-to-SQL Evaluation

## 1. Research Question
**Does semantic metadata generation and context-aware schema retrieval improve the execution accuracy, schema retrieval quality, and reliability of local LLM-based Text-to-SQL generation?**

## 2. Hypotheses
- **H1 (Execution Accuracy):** Providing FAISS-retrieved semantic context (Configurations C and D) improves final SQL execution accuracy over raw full-schema prompting (Configuration A) and structural-only retrieval (Configuration B).
- **H2 (Retrieval Quality):** Enriching schema documents with deterministic (C) and LLM-generated (D) semantic descriptions/aliases increases table and column recall/precision@K compared to structural-only embeddings (B).
- **H3 (Self-Correction):** Bounded SQLGlot-guided self-correction (up to 2 retries) increases final execution accuracy and SQL validity over initial single-shot generation across all configurations.
- **H4 (Latency Trade-off):** Retrieval and semantic metadata introduce measurable but bounded per-query overhead when metadata generation and indexing are performed offline once per dataset.

## 3. Experimental Variables
- **Independent Variable:** Schema context & retrieval configuration (A, B, C, D) and self-correction toggle (0 vs. 2 retries).
- **Controlled Variables:**
  - Local LLM: `qwen3.5:4b` via Ollama
  - Generation parameters: `temperature = 0.0`, `top_p = 0.9`, `num_predict = 256`
  - Prompt templates: `nl2sql.build_sql_prompt` and `nl2sql.build_correction_prompt`
  - Validation: `sql_validator.validate_sql` (SQLGlot SQLite AST)
  - Execution: read-only SQLite (`mode=ro`, `PRAGMA query_only = ON`, 5.0s progress-handler timeout, `max_rows = 500`)
  - Retrieval hyperparameters (B, C, D): `all-MiniLM-L6-v2` (384-dim), FAISS `IndexFlatIP`, `top_k = 8`, 1-hop FK expansion
  - Result comparison: `numeric_tolerance = 1e-4`, order-sensitive only when `order_matters = true`
- **Dependent Variables:** Initial & final Execution Accuracy, Exact Match, SQLGlot Validation Rate, Execution Success Rate, Retrieval Precision/Recall/F1@K, Stage-wise Latency (mean, median, p95), Error Distribution.

## 4. Datasets & Verification
Strictly scoped to **Northwind** (`northwind.sqlite`) and **Chinook** (`chinook.sqlite`) in `datasets/source/`. Originals are hashed (SHA-256) before and after every run and never modified.

## 5. Resource Constraints & Integrity
All inference is strictly sequential (one Ollama request at a time). Checkpointing appends each completed record immediately to JSONL so interrupted runs resume cleanly without duplicate evaluations.
