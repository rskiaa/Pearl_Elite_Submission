"""Regenerate the evaluation report from an existing output CSV."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.evaluator import evaluate_dataframe, render_evaluation_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate Pearl generated summaries.")
    parser.add_argument("--input", type=Path, default=Path("output.csv"))
    parser.add_argument("--report", type=Path, default=Path("reports/evaluation_report.md"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    df = pd.read_csv(args.input)
    text_column = "QuestionText" if "QuestionText" in df.columns else df.columns[0]
    metrics = evaluate_dataframe(df, text_column=text_column)
    render_evaluation_report(metrics, args.report)
    print(metrics.as_dict())


if __name__ == "__main__":
    main()

