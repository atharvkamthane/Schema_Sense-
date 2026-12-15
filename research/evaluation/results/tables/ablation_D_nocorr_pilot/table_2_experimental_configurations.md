| Configuration | Context Source | Semantic Metadata | Vector Retrieval | SQL Validation | Correction Policy |
| --- | --- | --- | --- | --- | --- |
| A (Raw Schema Baseline) | Complete raw SQLite schema | None | None | SQLGlot AST | Max 2 retries |
| B (Structural Retrieval) | Structural corpus + FAISS | None | all-MiniLM-L6-v2 + FAISS | SQLGlot AST | Max 2 retries |
| C (Deterministic Semantic) | Deterministic metadata + FAISS | Deterministic | all-MiniLM-L6-v2 + FAISS | SQLGlot AST | Max 2 retries |
| D (Full SchemaSense) | LLM-enriched metadata + FAISS | LLM-enriched (Qwen3.5:4b) | all-MiniLM-L6-v2 + FAISS | SQLGlot AST | Max 2 retries |
