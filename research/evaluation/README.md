# SchemaSense AI — NL-to-SQL Research Evaluation Framework

A reproducible, resource-conscious experimental framework for evaluating whether SchemaSense AI's deterministic and LLM-enriched semantic metadata and FAISS schema retrieval improve the execution accuracy, retrieval quality, and reliability of local LLM-based (`qwen3.5:4b` via Ollama) Text-to-SQL generation.

## Architecture & Directory Structure

```text
research/evaluation/
├── README.md                    # Usage & commands
├── protocol.md                  # Research protocol & variables
├── methodology.md               # IEEE-style methodology draft
├── config/
│   └── evaluation_config.json   # Shared controlled hyperparameters
├── datasets/
│   ├── source/                  # Immutable originals (northwind.sqlite, chinook.sqlite)
│   ├── working/                 # Per-run isolated working copies
│   ├── dataset_manifest.json    # SHA-256 hashes, schemas, integrity & completeness checks
│   ├── northwind_questions.jsonl
│   ├── chinook_questions.jsonl
│   └── question_review.md       # Human review checklist
├── metadata/                    # Isolated evaluation metadata stores (B, C, D)
├── indexes/                     # Isolated FAISS indexes (B, C, D)
├── adapters/                    # Configurations A, B, C, D
├── metrics/                     # Execution accuracy, retrieval, latency, validation, safety
├── results/
│   ├── raw/                     # Per-question JSONL + run manifests
│   ├── processed/               # Aggregated metrics & statistical summaries
│   ├── tables/                  # IEEE Tables I–VII (CSV + Markdown)
│   ├── charts/                  # Matplotlib figures (300 DPI PNG + PDF)
│   └── reports/                 # Generated evaluation reports & IEEE Results drafts
└── tests/                       # Unit & integration tests (synthetic fixtures)
```

## Dependencies

Uses the existing `Backend/backend/.venv` Python 3.10 environment (`fastapi`, `sqlglot`, `faiss-cpu`, `sentence-transformers`, `scipy`, `numpy`, `pandas`, `matplotlib`, `requests`) and local Ollama (`qwen3.5:4b`).

## Commands

Run from the repository root (`Schema_Sense-`):

### 1. Inspect Datasets & Generate Manifest
```powershell
.\Backend\backend\.venv\Scripts\python.exe -m research.evaluation.dataset_inspector
```

### 2. Verify Gold SQL & Generate Human Review Checklist
```powershell
.\Backend\backend\.venv\Scripts\python.exe -m research.evaluation.verify_questions
```

### 3. Run Evaluation Framework Unit Tests
```powershell
.\Backend\backend\.venv\Scripts\python.exe -m unittest discover -s research/evaluation/tests -p "test_*.py" -v
```

### 4. Run Smoke Test (1 question per dataset, Configs A & D)
```powershell
.\Backend\backend\.venv\Scripts\python.exe -m research.evaluation.run_evaluation --dataset all --configuration A --limit 1 --run-id smoke_test
```

### 5. Run Pilot Evaluation (5 Northwind + 5 Chinook, Configs A, B, C, D, Sequential)
```powershell
.\Backend\backend\.venv\Scripts\python.exe -m research.evaluation.run_evaluation --dataset all --configuration all --pilot --max-retries 2 --run-id pilot_v1
```

### 6. Resume an Interrupted Run
```powershell
.\Backend\backend\.venv\Scripts\python.exe -m research.evaluation.run_evaluation --dataset all --configuration all --pilot --resume --run-id pilot_v1
```

### 7. Analyze Results, Generate Tables (I–VII), Charts (PNG/PDF), and Reports
```powershell
.\Backend\backend\.venv\Scripts\python.exe -m research.evaluation.analyze_results --run-id pilot_v1
.\Backend\backend\.venv\Scripts\python.exe -m research.evaluation.generate_reports --run-id pilot_v1
```

### 8. Full Evaluation (40 questions x 4 configs = 160 runs; run only after pilot review)
```powershell
.\Backend\backend\.venv\Scripts\python.exe -m research.evaluation.run_evaluation --dataset all --configuration all --max-retries 2 --run-id full_eval_v1
```

### 9. Self-Correction Ablation (Disable Correction)
```powershell
.\Backend\backend\.venv\Scripts\python.exe -m research.evaluation.run_evaluation --dataset all --configuration D --disable-correction --run-id ablation_D_nocorr
```
