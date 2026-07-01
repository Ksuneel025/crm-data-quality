"""
dq_runner.py
------------
Runs all data quality rules against the dataset.
Scores each record and produces summary output.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from dq_rules import RULES

DATA_DIR = Path(__file__).parent.parent / "data"
REPORTS_DIR = Path(__file__).parent.parent / "reports"
EXCEPTION_DIR = REPORTS_DIR / "exception_reports"

DATA_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
EXCEPTION_DIR.mkdir(parents=True, exist_ok=True)

SEVERITY_WEIGHTS = {"High": 3, "Medium": 2, "Low": 1}


def run_all_rules(df: pd.DataFrame) -> pd.DataFrame:
    """Apply all rules and add a pass/fail column per rule."""
    results = df.copy()

    for rule_id, (rule_fn, category, severity, description) in RULES.items():
        col_name = f"rule_{rule_id}"
        try:
            results[col_name] = rule_fn(df)
        except Exception as e:
            print(f"  ERROR running rule {rule_id}: {e}")
            results[col_name] = True   # Don't penalise for rule errors

    return results


def calculate_dq_score(df_with_rules: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate a weighted Data Quality Score for each record (0–100).
    High severity failures deduct more points than Low severity.
    """
    rule_cols = [c for c in df_with_rules.columns if c.startswith("rule_")]
    total_weight = sum(
        SEVERITY_WEIGHTS[RULES[col.replace("rule_", "")][2]]
        for col in rule_cols
        if col.replace("rule_", "") in RULES
    )

    def score_row(row):
        penalty = 0
        for col in rule_cols:
            rule_id = col.replace("rule_", "")
            if rule_id in RULES and not row[col]:
                severity = RULES[rule_id][2]
                penalty += SEVERITY_WEIGHTS[severity]
        return round(max(0, (1 - penalty / total_weight) * 100), 1)

    df_with_rules["dq_score"] = df_with_rules.apply(score_row, axis=1)

    df_with_rules["dq_band"] = pd.cut(
        df_with_rules["dq_score"],
        bins=[0, 60, 80, 95, 100],
        labels=["Poor", "Fair", "Good", "Excellent"],
        include_lowest=True
    )

    return df_with_rules


def generate_summary_report(df_with_rules: pd.DataFrame) -> pd.DataFrame:
    """Produce a per-rule summary showing pass rate and failure count."""
    rule_cols = [c for c in df_with_rules.columns if c.startswith("rule_")]
    n = len(df_with_rules)
    rows = []

    for col in rule_cols:
        rule_id = col.replace("rule_", "")
        if rule_id not in RULES:
            continue
        _, category, severity, description = RULES[rule_id]
        pass_count = df_with_rules[col].sum()
        fail_count = n - pass_count
        pass_rate = round(pass_count / n * 100, 2) if n > 0 else 0

        rows.append({
            "rule_id":      rule_id,
            "category":     category,
            "severity":     severity,
            "description":  description,
            "total_records": n,
            "pass_count":   int(pass_count),
            "fail_count":   int(fail_count),
            "pass_rate_pct": pass_rate,
            "status":       "OK" if pass_rate >= 95 else ("WARN" if pass_rate >= 80 else "FAIL")
        })

    return pd.DataFrame(rows).sort_values(["severity", "pass_rate_pct"], ascending=[False, True])


def write_quality_log(summary_df: pd.DataFrame, df_with_rules: pd.DataFrame):
    """Update the Data Quality Issues Log markdown file."""
    log_path = REPORTS_DIR / "data_quality_log.md"
    overall_score = df_with_rules["dq_score"].mean().round(1)
    poor_records = (df_with_rules["dq_band"] == "Poor").sum()
    fail_rules = summary_df[summary_df["status"] == "FAIL"]

    with open(log_path, "w") as f:
        f.write("# Data Quality Issues Log\n\n")
        f.write(f"**Project:** CRM Data Quality Framework  \n")
        f.write(f"**Last run:** {datetime.now().strftime('%Y-%m-%d %H:%M')}  \n")
        f.write(f"**Total records assessed:** {len(df_with_rules)}  \n")
        f.write(f"**Overall average DQ score:** {overall_score}/100  \n")
        f.write(f"**Records rated 'Poor':** {poor_records} ({round(poor_records/len(df_with_rules)*100,1)}%)  \n")
        f.write(f"**Rules failing (<95% pass rate):** {len(fail_rules)}\n\n")
        f.write("---\n\n")
        f.write("## Rule Results\n\n")
        f.write("| Rule ID | Category | Severity | Description | Pass Rate | Status |\n")
        f.write("|---------|----------|----------|-------------|-----------|--------|\n")

        for _, row in summary_df.iterrows():
            f.write(
                f"| {row['rule_id']} | {row['category']} | {row['severity']} "
                f"| {row['description']} | {row['pass_rate_pct']}% | {row['status']} |\n"
            )

        f.write("\n---\n\n")
        f.write("## DQ Score Distribution\n\n")
        band_counts = df_with_rules["dq_band"].value_counts()
        for band in ["Excellent", "Good", "Fair", "Poor"]:
            count = band_counts.get(band, 0)
            pct = round(count / len(df_with_rules) * 100, 1)
            f.write(f"- **{band}:** {count} records ({pct}%)\n")

    print(f"\nData Quality Log updated: {log_path}")


if __name__ == "__main__":
    input_path = DATA_DIR / "synthetic" / "crm_synthetic.csv"

    if not input_path.exists():
        print(f"Synthetic data not found at {input_path}")
        print("Please run generate_data.py first.")
    else:
        print(f"Loading data from {input_path}...")
        df = pd.read_csv(input_path)
        print(f"Loaded {len(df)} records\n")

        print("Running data quality rules...")
        df_results = run_all_rules(df)

        print("Calculating DQ scores...")
        df_results = calculate_dq_score(df_results)

        print("Generating summary report...")
        summary = generate_summary_report(df_results)

        # Save outputs
        df_results.to_csv(DATA_DIR / "processed" / "crm_scored.csv", index=False)
        summary.to_csv(REPORTS_DIR / "dq_rule_summary.csv", index=False)

        write_quality_log(summary, df_results)

        # Save exception reports per rule
        rule_cols = [c for c in df_results.columns if c.startswith("rule_")]
        for col in rule_cols:
            failures = df_results[~df_results[col]]
            if len(failures) > 0:
                rule_id = col.replace("rule_", "")
                failures.to_csv(EXCEPTION_DIR / f"exceptions_{rule_id}.csv", index=False)

        print(f"\n=== SUMMARY ===")
        print(summary[["rule_id", "fail_count", "pass_rate_pct", "status"]].to_string(index=False))
        print(f"\nAverage DQ Score: {df_results['dq_score'].mean():.1f}/100")
        print(f"Exception reports saved to: {EXCEPTION_DIR}")
