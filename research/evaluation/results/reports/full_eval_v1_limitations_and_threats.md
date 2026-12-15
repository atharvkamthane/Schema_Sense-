# Research Limitations and Threats to Validity (`full_eval_v1`)

- **Dataset Scope (External Validity):** Evaluation is strictly limited to two compact relational SQLite databases (Northwind: 13 tables, 11 populated; Chinook: 11 tables) and does not include large multi-domain benchmarks such as Spider.
- **Model Scope:** Only a single local 4B-parameter model (`qwen3.5:4b` via Ollama, `temperature=0.0`) was evaluated; larger or cloud models may exhibit different sensitivity to semantic metadata.
- **Statistical Power:** With $N=40$ questions per configuration, small accuracy differences (2.5 pp) are underpowered under McNemar's test ($p=1.0$).
- **Prompt Length Overhead:** Verbose LLM-enriched metadata in C/D increases prompt token length and latency (~1.8x–2.0x vs. A/B), which can also increase single-shot syntax/column mistakes before self-correction.
