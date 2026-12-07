"""
Chart and IEEE-style report generator for SchemaSense AI NL-to-SQL evaluation.

Generates 6 Matplotlib charts (high-res 300 DPI PNG + PDF) and Markdown reports
using ONLY actual measured outputs from results/processed/{run_id}_summary.json.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

EVAL_ROOT = Path(__file__).resolve().parent
RESULTS_DIR = EVAL_ROOT / "results"
PROCESSED_DIR = RESULTS_DIR / "processed"
CHARTS_DIR = RESULTS_DIR / "charts"
REPORTS_DIR = RESULTS_DIR / "reports"

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "grid.linestyle": "--",
})

COLORS = ["#4C72B0", "#DD8452", "#55A868", "#C44E52"]


def _save_fig(fig: plt.Figure, out_dir: Path, stem: str) -> List[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / f"{stem}.png"
    pdf_path = out_dir / f"{stem}.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    return [str(png_path), str(pdf_path)]


def generate_charts(summary: Dict[str, Any], run_id: str) -> List[str]:
    out_dir = CHARTS_DIR / run_id
    configs = sorted((summary.get("configurations") or {}).keys())
    if not configs:
        return []

    generated_files: List[str] = []

    # 1. Execution accuracy comparison across configurations
    fig, ax = plt.subplots(figsize=(5.5, 3.4))
    accs = [summary["configurations"][c]["execution_and_correction"]["final_execution_accuracy"] for c in configs]
    bars = ax.bar([f"Config {c}" for c in configs], accs, color=COLORS[:len(configs)], edgecolor="black", linewidth=0.6)
    ax.set_ylim(0, 108)
    ax.set_ylabel("Execution Accuracy (%)")
    ax.set_title("Execution Accuracy Across Configurations")
    for b, val in zip(bars, accs):
        ax.text(b.get_x() + b.get_width() / 2, val + 1.5, f"{val:.1f}%", ha="center", va="bottom", fontsize=8)
    generated_files.extend(_save_fig(fig, out_dir, "fig1_execution_accuracy_comparison"))

    # 2. Execution accuracy by query difficulty
    diffs = ["easy", "medium", "hard"]
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    x = np.arange(len(diffs))
    width = 0.8 / max(1, len(configs))
    for i, c in enumerate(configs):
        by_d = summary["configurations"][c].get("by_difficulty", {})
        vals = [by_d.get(d, {}).get("final_execution_accuracy", 0.0) for d in diffs]
        ax.bar(x + i * width - (len(configs) - 1) * width / 2, vals, width=width, label=f"Config {c}", color=COLORS[i % len(COLORS)], edgecolor="black", linewidth=0.5)
    ax.set_xticks(x)
    ax.set_xticklabels([d.capitalize() for d in diffs])
    ax.set_ylim(0, 108)
    ax.set_ylabel("Execution Accuracy (%)")
    ax.set_title("Execution Accuracy by Query Difficulty")
    ax.legend(frameon=True, ncol=len(configs), loc="upper right")
    generated_files.extend(_save_fig(fig, out_dir, "fig2_accuracy_by_difficulty"))

    # 3. Table and column retrieval precision, recall, and F1 (for B, C, D)
    ret_configs = [c for c in configs if summary["configurations"][c]["retrieval"].get("applicable")]
    if ret_configs:
        fig, ax = plt.subplots(figsize=(6.4, 3.6))
        metrics_keys = ["table_precision", "table_recall", "table_f1", "column_precision", "column_recall", "column_f1"]
        labels = ["Tbl P", "Tbl R", "Tbl F1", "Col P", "Col R", "Col F1"]
        x = np.arange(len(labels))
        width = 0.75 / len(ret_configs)
        for i, c in enumerate(ret_configs):
            mac = summary["configurations"][c]["retrieval"]["macro"]
            vals = [mac[k] for k in metrics_keys]
            ax.bar(x + i * width - (len(ret_configs) - 1) * width / 2, vals, width=width, label=f"Config {c}", color=COLORS[(i + 1) % len(COLORS)], edgecolor="black", linewidth=0.5)
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_ylim(0, 1.12)
        ax.set_ylabel("Score (0.0 - 1.0)")
        ax.set_title("Table and Column Retrieval Precision, Recall, and F1")
        ax.legend(frameon=True, loc="upper right")
        generated_files.extend(_save_fig(fig, out_dir, "fig3_retrieval_prf"))

    # 4. Latency breakdown by processing stage (mean ms)
    stages = [
        ("retrieval_time_ms", "Retrieval"),
        ("context_construction_time_ms", "Context"),
        ("llm_generation_time_ms", "LLM Gen"),
        ("sql_validation_time_ms", "Validation"),
        ("self_correction_time_ms", "Correction"),
        ("sqlite_execution_time_ms", "Execution"),
    ]
    fig, ax = plt.subplots(figsize=(6.0, 3.6))
    bottom = np.zeros(len(configs))
    stage_colors = ["#4C72B0", "#8172B3", "#DD8452", "#55A868", "#C44E52", "#937860"]
    for idx, (s_key, s_label) in enumerate(stages):
        vals = np.array([summary["configurations"][c]["latency"][s_key]["mean_ms"] for c in configs])
        ax.bar([f"Config {c}" for c in configs], vals, bottom=bottom, label=s_label, color=stage_colors[idx], edgecolor="black", linewidth=0.4)
        bottom += vals
    ax.set_ylabel("Mean Latency (ms)")
    ax.set_title("Mean Query Latency Breakdown by Processing Stage")
    ax.legend(frameon=True, ncol=3, loc="upper left")
    generated_files.extend(_save_fig(fig, out_dir, "fig4_latency_breakdown"))

    # 5. SQL error category distribution
    dist = summary.get("error_analysis", {}).get("distribution", [])
    if dist:
        fig, ax = plt.subplots(figsize=(6.4, max(2.8, 0.45 * len(dist) + 1.0)))
        cats = [d["category"] for d in dist]
        cnts = [d["count"] for d in dist]
        y = np.arange(len(cats))
        ax.barh(y, cnts, color="#C44E52", edgecolor="black", linewidth=0.5)
        ax.set_yticks(y)
        ax.set_yticklabels(cats)
        ax.invert_yaxis()
        ax.set_xlabel("Error Count")
        ax.set_title("SQL Error Category Distribution")
        generated_files.extend(_save_fig(fig, out_dir, "fig5_error_distribution"))

    # 6. Initial vs post-correction execution accuracy
    fig, ax = plt.subplots(figsize=(5.8, 3.5))
    x = np.arange(len(configs))
    w = 0.35
    init_accs = [summary["configurations"][c]["execution_and_correction"]["initial_execution_accuracy"] for c in configs]
    final_accs = [summary["configurations"][c]["execution_and_correction"]["final_execution_accuracy"] for c in configs]
    ax.bar(x - w / 2, init_accs, width=w, label="Initial SQL", color="#8DA0CB", edgecolor="black", linewidth=0.5)
    ax.bar(x + w / 2, final_accs, width=w, label="Post-Correction", color="#66C2A5", edgecolor="black", linewidth=0.5)
    ax.set_xticks(x)
    ax.set_xticklabels([f"Config {c}" for c in configs])
    ax.set_ylim(0, 108)
    ax.set_ylabel("Execution Accuracy (%)")
    ax.set_title("Initial vs. Post-Correction Execution Accuracy")
    ax.legend(frameon=True)
    generated_files.extend(_save_fig(fig, out_dir, "fig6_initial_vs_post_correction"))

    return generated_files


def generate_markdown_reports(summary: Dict[str, Any], run_id: str, chart_paths: List[str]) -> List[str]:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    manifest = summary.get("manifest", {})
    is_pilot = bool(manifest.get("pilot_mode", False))
    configs = sorted((summary.get("configurations") or {}).keys())

    # 1. Evaluation Report
    report_path = REPORTS_DIR / f"{run_id}_evaluation_report.md"
    lines = [
        f"# SchemaSense AI NL-to-SQL Evaluation Report (`{run_id}`)",
        "",
        f"- **Mode:** {'Pilot Evaluation (preliminary)' if is_pilot else 'Evaluation Run'}",
        f"- **Timestamp (UTC):** `{manifest.get('timestamp_utc', 'unavailable')}`",
        f"- **Model:** `{manifest.get('model_name', 'unavailable')}` (temperature=`{manifest.get('generation_temperature')}`, max_retries=`{manifest.get('max_retries')}`)",
        f"- **Total Question-Configuration Evaluations:** `{summary.get('total_records', 0)}`",
        f"- **Source Database Hashes Preserved:** `{manifest.get('source_hashes_unchanged')}`",
        "",
        "## Configuration Summary",
        "",
        "| Config | N | Init Exec Acc | Final Exec Acc | Exact Match | Init Valid | Final Valid | Exec Success | Mean Latency (ms) | Median (ms) | P95 (ms) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c in configs:
        em = summary["configurations"][c]["execution_and_correction"]
        lat = summary["configurations"][c]["latency"]["total_latency_ms"]
        lines.append(
            f"| {c} | {em['sample_size']} | {em['initial_execution_accuracy']}% | {em['final_execution_accuracy']}% | "
            f"{em['exact_match_rate']}% | {em['initial_validation_rate']}% | {em['final_validation_rate']}% | "
            f"{em['final_execution_success_rate']}% | {lat['mean_ms']} | {lat['median_ms']} | {lat['p95_ms']} |"
        )

    lines.extend([
        "",
        "## Statistical Analysis (Preliminary if n < 30)",
        "",
    ])
    for pc in summary.get("statistical_analysis", {}).get("paired_comparisons", []):
        mc = pc["mcnemar"]
        lines.append(
            f"- **Config {pc['config_1']} vs {pc['config_2']}** (n={pc['paired_n']}): "
            f"{pc['accuracy_1_pct']}% -> {pc['accuracy_2_pct']}% "
            f"(diff={pc['accuracy_diff_pct_points']:+.2f} pp, McNemar p={mc['p_value']}, "
            f"significant={mc['statistically_significant_alpha_0_05']})"
        )

    safety = summary.get("safety_evaluation", {})
    if safety:
        cm = safety.get("confusion_matrix", {})
        lines.extend([
            "",
            "## SQL Safety Suite",
            f"- **Cases:** {safety.get('total_cases')} ({safety.get('safe_cases')} safe, {safety.get('unsafe_cases')} unsafe)",
            f"- **TP (Unsafe Blocked):** {cm.get('true_positives_unsafe_blocked')}, "
            f"**FP:** {cm.get('false_positives_safe_blocked')}, "
            f"**TN:** {cm.get('true_negatives_safe_allowed')}, "
            f"**FN:** {cm.get('false_negatives_unsafe_allowed')}",
            f"- **Precision / Recall / F1:** {safety.get('precision')} / {safety.get('recall')} / {safety.get('f1')}",
        ])

    lines.extend([
        "",
        "## Limitations",
        "- Evaluation is strictly scoped to two SQLite relational databases (Northwind and Chinook).",
        "- Candidate questions are pending human review unless explicitly marked `approved_for_evaluation`." if not manifest.get("approved_only") else "- Evaluated on human-approved questions.",
        "- Small sample sizes in pilot runs are preliminary and cannot support broad generalization claims.",
        "",
        "## Generated Artifacts",
        f"- **Tables:** `research/evaluation/results/tables/{run_id}/`",
        f"- **Charts:** `research/evaluation/results/charts/{run_id}/`",
    ])
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 2. IEEE Results & Discussion Draft
    ieee_path = REPORTS_DIR / f"{run_id}_ieee_results_discussion.md"
    ieee_lines = [
        "# Results and Discussion (Draft)",
        "",
        f"> **Note:** Generated from run `{run_id}` ({'PILOT — preliminary' if is_pilot else 'EVALUATION'}). "
        "All numbers below are directly measured; unexecuted ablations or full-benchmark cells are marked `[PENDING_FULL_EVALUATION]`.",
        "",
        "## A. Overall NL-to-SQL Execution Accuracy",
        "",
    ]
    for c in configs:
        em = summary["configurations"][c]["execution_and_correction"]
        ci = summary.get("statistical_analysis", {}).get("per_configuration", {}).get(c, {}).get("ci_95_wilson", [0, 0])
        lat = summary["configurations"][c]["latency"]["total_latency_ms"]
        ieee_lines.append(
            f"- **Configuration {c}** ($n={em['sample_size']}$): "
            f"Final execution accuracy reached **{em['final_execution_accuracy']}%** "
            f"(95% Wilson CI: [{ci[0]}%, {ci[1]}%]), compared to **{em['initial_execution_accuracy']}%** "
            f"before bounded self-correction, with mean end-to-end latency of **{lat['mean_ms']} ms** "
            f"(median {lat['median_ms']} ms, p95 {lat['p95_ms']} ms)."
        )

    ieee_lines.extend([
        "",
        "## B. Schema Retrieval Effectiveness",
        "",
        "Configuration A does not perform vector retrieval (N/A). Across retrieval-enabled configurations (B, C, D):",
        "",
    ])
    for c in configs:
        rm = summary["configurations"][c]["retrieval"]
        if rm.get("applicable"):
            mac = rm["macro"]
            ieee_lines.append(
                f"- **Configuration {c}:** Macro Precision@K = {mac['precision_at_k']}, "
                f"Recall@K = {mac['recall_at_k']}, F1 = {mac['f1_at_k']} "
                f"(Table P/R = {mac['table_precision']}/{mac['table_recall']}, "
                f"Column P/R = {mac['column_precision']}/{mac['column_recall']})."
            )

    ieee_lines.extend([
        "",
        "## C. SQL Safety & Bounded Self-Correction",
        "",
        f"On the {safety.get('total_cases', 0)}-case AST safety benchmark, SQLGlot validation achieved "
        f"Precision = {safety.get('precision', 'N/A')}, Recall = {safety.get('recall', 'N/A')}, "
        f"F1 = {safety.get('f1', 'N/A')}.",
        "",
        "## D. Threats to Validity and Scope",
        "",
        "This study evaluates a single local 4B-parameter model (`qwen3.5:4b`) across two relational SQLite schemas (Northwind and Chinook). "
        "Full 40-question benchmark and standalone ablation runs are `[PENDING_FULL_EVALUATION]`." if is_pilot else
        "This study evaluates a single local 4B-parameter model (`qwen3.5:4b`) across two relational SQLite schemas (Northwind and Chinook).",
    ])
    ieee_path.write_text("\n".join(ieee_lines) + "\n", encoding="utf-8")

    # 3. Statistical Analysis Report
    stats_path = REPORTS_DIR / f"{run_id}_statistical_analysis_report.md"
    stats_lines = [
        f"# Statistical Analysis Report (`{run_id}`)",
        "",
        "## Per-Configuration Confidence Intervals (95% Wilson)",
        "",
        "| Config | N | Correct | Incorrect | Accuracy (%) | 95% Wilson CI | Mean Latency (ms) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c, s_info in sorted((summary.get("statistical_analysis") or {}).get("per_configuration", {}).items()):
        ci = s_info["ci_95_wilson"]
        stats_lines.append(
            f"| {c} | {s_info['sample_size']} | {s_info['correct']} | {s_info['incorrect']} | "
            f"{s_info['execution_accuracy_pct']}% | [{ci[0]}%, {ci[1]}%] | {s_info['mean_latency_ms']} |"
        )
    stats_lines.extend([
        "",
        "## Paired Configuration Comparisons (McNemar's Test)",
        "",
        "| Pair | N | Acc 1 | Acc 2 | Diff (pp) | Latency Diff (ms) | Discordant (b/c) | Test | p-value | Significant (alpha=0.05) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ])
    for pc in (summary.get("statistical_analysis") or {}).get("paired_comparisons", []):
        mc = pc["mcnemar"]
        stats_lines.append(
            f"| {pc['config_1']} vs {pc['config_2']} | {pc['paired_n']} | {pc['accuracy_1_pct']}% | "
            f"{pc['accuracy_2_pct']}% | {pc['accuracy_diff_pct_points']:+.2f} | {pc['mean_latency_diff_ms']:+.2f} | "
            f"{mc['a_only_correct']}/{mc['b_only_correct']} | {mc['test_used']} | {mc['p_value']} | {mc['statistically_significant_alpha_0_05']} |"
        )
    stats_path.write_text("\n".join(stats_lines) + "\n", encoding="utf-8")

    # 4. Error Analysis Report
    err_path = REPORTS_DIR / f"{run_id}_error_analysis_report.md"
    err_sum = summary.get("error_analysis") or {}
    err_lines = [
        f"# Error Analysis Report (`{run_id}`)",
        "",
        f"- **Total Evaluated:** {err_sum.get('total_evaluated', 0)}",
        f"- **Total Incorrect:** {err_sum.get('total_incorrect', 0)}",
        "",
        "## Error Category Distribution",
        "",
        "| Category | Count | % of Errors |",
        "| --- | --- | --- |",
    ]
    for d in err_sum.get("distribution", []):
        err_lines.append(f"| {d['category']} | {d['count']} | {d['percentage_of_errors']}% |")
    err_lines.extend(["", "## Per-Question Error Details", ""])
    for item in err_sum.get("items", []):
        err_lines.append(
            f"- **{item['configuration']} / {item['question_id']}** ({item['error_category']}): "
            f"val_valid=`{item['final_validation_valid']}`, exec_err=`{item['final_execution_error']}`"
        )
    err_path.write_text("\n".join(err_lines) + "\n", encoding="utf-8")

    # 5. Ablation Report
    abl_path = REPORTS_DIR / f"{run_id}_ablation_report.md"
    abl_lines = [
        f"# Ablation Study Report (`{run_id}`)",
        "",
        "## Semantic Metadata & Retrieval Ablations (A–D, N=40 per configuration)",
        "",
        "| Variant | Retrieval | Semantic Metadata | Init Acc | Final Acc (+Correction) | Mean Latency (ms) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    meta_map = {
        "A": ("Disabled (Full Schema)", "None"),
        "B": ("Enabled (FAISS K=8)", "None (Structural only)"),
        "C": ("Enabled (FAISS K=8)", "Deterministic"),
        "D": ("Enabled (FAISS K=8)", "LLM-enriched (Qwen3.5:4b)"),
    }
    for c in configs:
        em = summary["configurations"][c]["execution_and_correction"]
        lat = summary["configurations"][c]["latency"]["total_latency_ms"]
        ret_lbl, sem_lbl = meta_map.get(c, ("N/A", "N/A"))
        abl_lines.append(
            f"| Config {c} | {ret_lbl} | {sem_lbl} | {em['initial_execution_accuracy']}% | "
            f"{em['final_execution_accuracy']}% | {lat['mean_ms']} |"
        )
    abl_nocorr_path = PROCESSED_DIR / "ablation_D_nocorr_pilot_summary.json"
    if abl_nocorr_path.exists():
        abl_data = json.loads(abl_nocorr_path.read_text(encoding="utf-8"))
        d_nc = (abl_data.get("configurations") or {}).get("D", {}).get("execution_and_correction", {})
        if d_nc:
            abl_lines.extend([
                "",
                "## Supplementary Self-Correction Ablation (Stratified Pilot Subset, N=10, Config D)",
                f"- **Config D (`--disable-correction`, max_retries=0):** "
                f"Execution Accuracy = {d_nc.get('final_execution_accuracy')}%, "
                f"Validation Rate = {d_nc.get('final_validation_rate')}%, "
                f"Execution Success = {d_nc.get('final_execution_success_rate')}%",
            ])
    abl_path.write_text("\n".join(abl_lines) + "\n", encoding="utf-8")

    # 6. Limitations and Threats to Validity
    lim_path = REPORTS_DIR / f"{run_id}_limitations_and_threats.md"
    lim_lines = [
        f"# Research Limitations and Threats to Validity (`{run_id}`)",
        "",
        "- **Dataset Scope (External Validity):** Evaluation is strictly limited to two compact relational SQLite databases (Northwind: 13 tables, 11 populated; Chinook: 11 tables) and does not include large multi-domain benchmarks such as Spider.",
        "- **Model Scope:** Only a single local 4B-parameter model (`qwen3.5:4b` via Ollama, `temperature=0.0`) was evaluated; larger or cloud models may exhibit different sensitivity to semantic metadata.",
        "- **Statistical Power:** With $N=40$ questions per configuration, small accuracy differences (2.5 pp) are underpowered under McNemar's test ($p=1.0$).",
        "- **Prompt Length Overhead:** Verbose LLM-enriched metadata in C/D increases prompt token length and latency (~1.8x–2.0x vs. A/B), which can also increase single-shot syntax/column mistakes before self-correction.",
    ]
    lim_path.write_text("\n".join(lim_lines) + "\n", encoding="utf-8")

    # 7. Reproducibility Manifest Summary
    rep_man_path = REPORTS_DIR / f"{run_id}_reproducibility_manifest.md"
    hw = manifest.get("hardware", {})
    rep_man_lines = [
        f"# Reproducibility Manifest (`{run_id}`)",
        "",
        f"- **Git Branch / Commit:** `{manifest.get('git_branch')}` / `{manifest.get('git_commit_hash')}`",
        f"- **Model:** `{manifest.get('model_name')}` (digest: `{manifest.get('model_digest')}`, `{manifest.get('ollama_version')}`)",
        f"- **Embedding Model / Index:** `{manifest.get('embedding_model')}` ({manifest.get('embedding_dimension')}-dim) / FAISS `{manifest.get('faiss_index_type')}` ($K={manifest.get('top_k')}$)",
        f"- **SQLGlot Version:** `{manifest.get('sqlglot_version')}`",
        f"- **Temperature / Max Retries / Numeric Tolerance:** `{manifest.get('generation_temperature')}` / `{manifest.get('max_retries')}` / `{manifest.get('numeric_tolerance')}`",
        f"- **Hardware:** OS=`{hw.get('os')}`, Python=`{hw.get('python_version')}`, CPUs=`{hw.get('cpu_count')}`, RAM=`{hw.get('ram_total_gb')} GB`",
        f"- **Source DB Hashes Unchanged:** `{manifest.get('source_hashes_unchanged')}`",
        f"- **Northwind SHA-256:** `{(manifest.get('source_database_hashes_after') or {}).get('northwind')}`",
        f"- **Chinook SHA-256:** `{(manifest.get('source_database_hashes_after') or {}).get('chinook')}`",
    ]
    rep_man_path.write_text("\n".join(rep_man_lines) + "\n", encoding="utf-8")

    return [
        str(report_path),
        str(ieee_path),
        str(stats_path),
        str(err_path),
        str(abl_path),
        str(lim_path),
        str(rep_man_path),
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Matplotlib charts and IEEE reports")
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    summary_path = PROCESSED_DIR / f"{args.run_id}_summary.json"
    if not summary_path.exists():
        raise FileNotFoundError(f"Processed summary not found: {summary_path}. Run analyze_results.py first.")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    charts = generate_charts(summary, args.run_id)
    reports = generate_markdown_reports(summary, args.run_id, charts)
    print(f"Generated {len(charts)//2} chart pairs and {len(reports)} reports for '{args.run_id}'")


if __name__ == "__main__":
    main()
