"""Automated evaluation for generated legal issue headlines."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .state_extractor import extract_state


@dataclass(frozen=True)
class EvaluationMetrics:
    records: int
    average_summary_words: float
    max_summary_words: int
    one_line_rate: float
    state_extraction_accuracy: float
    hallucination_rate: float
    consistency_score: float

    def as_dict(self) -> dict[str, float | int]:
        return {
            "records": self.records,
            "average_summary_words": round(self.average_summary_words, 2),
            "max_summary_words": self.max_summary_words,
            "one_line_rate": round(self.one_line_rate, 3),
            "state_extraction_accuracy": round(self.state_extraction_accuracy, 3),
            "hallucination_rate": round(self.hallucination_rate, 3),
            "consistency_score": round(self.consistency_score, 3),
        }


def evaluate_dataframe(df: pd.DataFrame, text_column: str = "QuestionText") -> EvaluationMetrics:
    if "generated_summary" not in df.columns:
        raise ValueError("Expected generated_summary column in output dataframe.")

    generated = df["generated_summary"].fillna("").astype(str)
    summary_words = generated.str.replace(r"\([A-Z]{2}\)$", "", regex=True).str.split().map(len)
    one_line_rate = float((~generated.str.contains(r"[\r\n]", regex=True)).mean())

    expected_states = df[text_column].fillna("").astype(str).map(lambda value: extract_state(value)[0])
    generated_states = df.get("state", pd.Series([""] * len(df))).fillna("").astype(str).str.upper()

    expected_present = expected_states != ""
    correct_state = generated_states == expected_states
    if expected_present.any():
        state_accuracy = float(correct_state[expected_present].mean())
    else:
        state_accuracy = 1.0

    hallucinations = (generated_states != "") & (generated_states != expected_states)
    hallucination_rate = float(hallucinations.mean())

    valid_length = summary_words.between(4, 14)
    no_hallucination = ~hallucinations
    consistency_score = float((valid_length & no_hallucination & (generated != "")).mean())

    return EvaluationMetrics(
        records=len(df),
        average_summary_words=float(summary_words.mean()),
        max_summary_words=int(summary_words.max()),
        one_line_rate=one_line_rate,
        state_extraction_accuracy=state_accuracy,
        hallucination_rate=hallucination_rate,
        consistency_score=consistency_score,
    )


def render_evaluation_report(metrics: EvaluationMetrics, output_path: Path) -> None:
    values = metrics.as_dict()
    chart_rows = [
        ("One-line rate", metrics.one_line_rate),
        ("State accuracy", metrics.state_extraction_accuracy),
        ("No hallucination", 1 - metrics.hallucination_rate),
        ("Consistency", metrics.consistency_score),
    ]
    chart = "\n".join(
        f"| {name} | {value:.1%} | {'#' * round(value * 20)} |"
        for name, value in chart_rows
    )
    content = f"""# Evaluation Report

## Results

| Metric | Value |
| --- | ---: |
| Records | {values["records"]} |
| Average summary words | {values["average_summary_words"]} |
| Max summary words | {values["max_summary_words"]} |
| One-line rate | {metrics.one_line_rate:.1%} |
| State extraction accuracy | {metrics.state_extraction_accuracy:.1%} |
| Hallucination rate | {metrics.hallucination_rate:.1%} |
| Consistency score | {metrics.consistency_score:.1%} |

## Charts

| Metric | Score | Bar |
| --- | ---: | --- |
{chart}

## Findings

- The evaluator treats explicit state evidence from the input as the reference signal.
- State accuracy measures recall when the input contains high-confidence state evidence.
- Hallucination rate measures generated states that are not supported by conservative extraction.
- Consistency rewards non-empty one-line headlines with appropriate length and no unsupported state.

## Failure Mode Notes

- Some city-only references are intentionally omitted unless the city is distinctive in this dataset.
- Non-US jurisdictions are not converted into US state codes.
- Abbreviations such as "IN", "OR", "ME", and "HI" are handled conservatively because they often appear as ordinary words.
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")

