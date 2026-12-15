# Statistical Analysis Report (`full_eval_v1`)

## Per-Configuration Confidence Intervals (95% Wilson)

| Config | N | Correct | Incorrect | Accuracy (%) | 95% Wilson CI | Mean Latency (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| A | 40 | 31 | 9 | 77.5% | [62.5%, 87.68%] | 6551.11 |
| B | 40 | 32 | 8 | 80.0% | [65.24%, 89.5%] | 5894.72 |
| C | 40 | 32 | 8 | 80.0% | [65.24%, 89.5%] | 11652.77 |
| D | 40 | 31 | 9 | 77.5% | [62.5%, 87.68%] | 10858.84 |

## Paired Configuration Comparisons (McNemar's Test)

| Pair | N | Acc 1 | Acc 2 | Diff (pp) | Latency Diff (ms) | Discordant (b/c) | Test | p-value | Significant (alpha=0.05) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A vs B | 40 | 77.5% | 80.0% | +2.50 | -656.39 | 1/2 | exact_binomial_mcnemar | 1.0 | False |
| A vs C | 40 | 77.5% | 80.0% | +2.50 | +5101.66 | 1/2 | exact_binomial_mcnemar | 1.0 | False |
| A vs D | 40 | 77.5% | 77.5% | +0.00 | +4307.73 | 3/3 | exact_binomial_mcnemar | 1.0 | False |
| B vs C | 40 | 80.0% | 80.0% | +0.00 | +5758.04 | 3/3 | exact_binomial_mcnemar | 1.0 | False |
| B vs D | 40 | 80.0% | 77.5% | -2.50 | +4964.12 | 5/4 | exact_binomial_mcnemar | 1.0 | False |
| C vs D | 40 | 80.0% | 77.5% | -2.50 | -793.93 | 2/1 | exact_binomial_mcnemar | 1.0 | False |
