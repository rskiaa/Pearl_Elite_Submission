"""Command-line entry point for the Pearl legal issue summarization pipeline."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.evaluator import evaluate_dataframe, render_evaluation_report
from src.summarizer import LegalSummarizer
from src.utils import INPUT_CSV, MODEL, OUTPUT_CSV, setup_logging


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Pearl legal issue summaries.")
    parser.add_argument("--input", type=Path, default=INPUT_CSV)
    parser.add_argument("--output", type=Path, default=OUTPUT_CSV)
    parser.add_argument("--batch-size", type=int, default=10)
    parser.add_argument("--prompt-version", default="v5_production")
    parser.add_argument("--offline", action="store_true", help="Use deterministic local baseline.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    logger = setup_logging()
    logger.info("Startup: model=%s input=%s output=%s offline=%s", MODEL, args.input, args.output, args.offline)

    df = pd.read_csv(args.input)
    if df.empty:
        raise ValueError(f"Input file is empty: {args.input}")
    text_column = "QuestionText" if "QuestionText" in df.columns else df.columns[0]

    summarizer = LegalSummarizer(
        prompt_version=args.prompt_version,
        offline=args.offline,
        logger=logger,
    )
    output = summarizer.summarize_dataframe(df, text_column=text_column, batch_size=args.batch_size)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(args.output, index=False)
    logger.info("Wrote output CSV: %s", args.output)

    metrics = evaluate_dataframe(output, text_column=text_column)
    render_evaluation_report(metrics, Path("reports/evaluation_report.md"))
    logger.info("Wrote evaluation report: reports/evaluation_report.md")


if __name__ == "__main__":
    main()

