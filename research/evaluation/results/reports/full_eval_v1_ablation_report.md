# Ablation Study Report (`full_eval_v1`)

## Semantic Metadata & Retrieval Ablations (A–D, N=40 per configuration)

| Variant | Retrieval | Semantic Metadata | Init Acc | Final Acc (+Correction) | Mean Latency (ms) |
| --- | --- | --- | --- | --- | --- |
| Config A | Disabled (Full Schema) | None | 77.5% | 77.5% | 6551.11 |
| Config B | Enabled (FAISS K=8) | None (Structural only) | 77.5% | 80.0% | 5894.72 |
| Config C | Enabled (FAISS K=8) | Deterministic | 75.0% | 80.0% | 11652.77 |
| Config D | Enabled (FAISS K=8) | LLM-enriched (Qwen3.5:4b) | 70.0% | 77.5% | 10858.84 |

## Supplementary Self-Correction Ablation (Stratified Pilot Subset, N=10, Config D)
- **Config D (`--disable-correction`, max_retries=0):** Execution Accuracy = 60.0%, Validation Rate = 90.0%, Execution Success = 90.0%
