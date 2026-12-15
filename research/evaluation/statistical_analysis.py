"""
Statistical Analysis for SchemaSense AI NL-to-SQL experiments.

Computes Wilson score 95% confidence intervals, paired configuration accuracy
comparisons, exact/asymptotic McNemar's test for paired binary correctness outcomes,
and paired latency comparisons. Marks small/pilot samples explicitly as preliminary.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy.stats import binomtest, chi2


def wilson_confidence_interval(successes: int, total: int, z: float = 1.959964) -> Tuple[float, float]:
    """Computes 95% Wilson score confidence interval (returned as percentages 0..100)."""
    if total == 0:
        return (0.0, 0.0)
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    low = max(0.0, center - half) * 100.0
    high = min(1.0, center + half) * 100.0
    return (round(low, 2), round(high, 2))


def mcnemar_test(outcomes_a: List[bool], outcomes_b: List[bool]) -> Dict[str, Any]:
    """
    Performs McNemar's test on paired binary correctness outcomes.
    Uses exact binomial test when discordant pairs (b + c) < 25, otherwise continuity-corrected chi-square.
    """
    if len(outcomes_a) != len(outcomes_b):
        raise ValueError("Paired outcome lists must have identical length.")
    n = len(outcomes_a)
    both_correct = sum(1 for a, b in zip(outcomes_a, outcomes_b) if a and b)
    both_wrong = sum(1 for a, b in zip(outcomes_a, outcomes_b) if not a and not b)
    a_only = sum(1 for a, b in zip(outcomes_a, outcomes_b) if a and not b)  # b in standard notation
    b_only = sum(1 for a, b in zip(outcomes_a, outcomes_b) if not a and b)  # c in standard notation
    discordant = a_only + b_only

    if discordant == 0:
        return {
            "n": n,
            "both_correct": both_correct,
            "a_only_correct": a_only,
            "b_only_correct": b_only,
            "both_wrong": both_wrong,
            "discordant_pairs": 0,
            "test_used": "none_identical_outcomes",
            "p_value": 1.0,
            "statistically_significant_alpha_0_05": False,
        }

    if discordant < 25:
        res = binomtest(min(a_only, b_only), n=discordant, p=0.5, alternative="two-sided")
        p_val = float(res.pvalue)
        test_name = "exact_binomial_mcnemar"
    else:
        stat = ((abs(a_only - b_only) - 1.0) ** 2) / discordant
        p_val = float(1.0 - chi2.cdf(stat, df=1))
        test_name = "continuity_corrected_mcnemar_chi2"

    return {
        "n": n,
        "both_correct": both_correct,
        "a_only_correct": a_only,
        "b_only_correct": b_only,
        "both_wrong": both_wrong,
        "discordant_pairs": discordant,
        "test_used": test_name,
        "p_value": round(p_val, 6),
        "statistically_significant_alpha_0_05": bool(p_val < 0.05 and n >= 20),
    }


def compute_statistical_summary(records_by_config: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
    per_config: Dict[str, Any] = {}
    for cfg, recs in sorted(records_by_config.items()):
        n = len(recs)
        correct = sum(1 for r in recs if r.get("final_execution_accurate"))
        acc = round(100.0 * correct / n, 2) if n > 0 else 0.0
        ci_low, ci_high = wilson_confidence_interval(correct, n)
        latencies = [float((r.get("timings") or {}).get("total_latency_ms", 0.0)) for r in recs]
        per_config[cfg] = {
            "sample_size": n,
            "correct": correct,
            "incorrect": n - correct,
            "execution_accuracy_pct": acc,
            "ci_95_wilson": [ci_low, ci_high],
            "mean_latency_ms": round(float(np.mean(latencies)), 2) if latencies else 0.0,
            "preliminary_only": n < 30,
        }

    # Paired comparisons against baseline A and between C and D
    paired_comparisons: List[Dict[str, Any]] = []
    configs = sorted(records_by_config.keys())
    index_by_cfg = {
        cfg: {(r["dataset"], r["question_id"]): r for r in recs}
        for cfg, recs in records_by_config.items()
    }

    pairs_to_test = []
    if "A" in configs:
        for other in configs:
            if other != "A":
                pairs_to_test.append(("A", other))
    if "B" in configs and "C" in configs:
        pairs_to_test.append(("B", "C"))
    if "B" in configs and "D" in configs:
        pairs_to_test.append(("B", "D"))
    if "C" in configs and "D" in configs:
        pairs_to_test.append(("C", "D"))

    for c1, c2 in pairs_to_test:
        common_keys = sorted(set(index_by_cfg[c1].keys()) & set(index_by_cfg[c2].keys()))
        if not common_keys:
            continue
        out1 = [bool(index_by_cfg[c1][k].get("final_execution_accurate")) for k in common_keys]
        out2 = [bool(index_by_cfg[c2][k].get("final_execution_accurate")) for k in common_keys]
        lat1 = [float((index_by_cfg[c1][k].get("timings") or {}).get("total_latency_ms", 0.0)) for k in common_keys]
        lat2 = [float((index_by_cfg[c2][k].get("timings") or {}).get("total_latency_ms", 0.0)) for k in common_keys]
        mc = mcnemar_test(out1, out2)
        paired_comparisons.append({
            "config_1": c1,
            "config_2": c2,
            "paired_n": len(common_keys),
            "accuracy_1_pct": round(100.0 * sum(out1) / len(out1), 2),
            "accuracy_2_pct": round(100.0 * sum(out2) / len(out2), 2),
            "accuracy_diff_pct_points": round(100.0 * (sum(out2) - sum(out1)) / len(out1), 2),
            "mean_latency_diff_ms": round(float(np.mean(lat2) - np.mean(lat1)), 2),
            "mcnemar": mc,
        })

    return {
        "per_configuration": per_config,
        "paired_comparisons": paired_comparisons,
        "note": "Pilot or small-sample comparisons (n < 30) are preliminary and should not be over-interpreted.",
    }
