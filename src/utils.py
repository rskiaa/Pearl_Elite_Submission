"""Shared configuration, logging, and formatting helpers."""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path

from dotenv import load_dotenv

MODEL = "gpt-4.1-mini"
TEMPERATURE = 0
INPUT_CSV = Path("data/inputs.csv")
OUTPUT_CSV = Path("output.csv")
LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "application.log"

ESTIMATED_INPUT_COST_PER_1M = 0.40
ESTIMATED_OUTPUT_COST_PER_1M = 1.60


def setup_logging() -> logging.Logger:
    """Configure file and console logging once."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("pearl")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        file_handler = logging.FileHandler(LOG_FILE)
        file_handler.setFormatter(formatter)
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    return logger


def load_api_key(required: bool = True) -> str | None:
    """Load and validate the OpenAI API key."""
    load_dotenv(dotenv_path=Path(".env"), override=False)
    api_key = os.getenv("OPENAI_API_KEY")
    if required and not api_key:
        raise EnvironmentError(
            "OPENAI_API_KEY not found. Create a .env file based on .env.example."
        )
    return api_key


def normalize_one_line(text: str, max_words: int = 12) -> str:
    """Normalize model text into a compact one-line headline."""
    cleaned = re.sub(r"\s+", " ", str(text or "")).strip()
    cleaned = cleaned.rstrip(".")
    words = cleaned.split()
    if len(words) > max_words:
        cleaned = " ".join(words[:max_words])
    return cleaned


def format_headline(summary: str, state: str = "") -> str:
    """Convert structured output into the final headline format."""
    headline = normalize_one_line(summary)
    state = str(state or "").strip().upper()
    if state:
        return f"{headline} ({state})"
    return headline


def estimate_tokens(text: str) -> int:
    """Cheap deterministic token estimate for logging and cost controls."""
    return max(1, round(len(str(text)) / 4))


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    """Estimate API cost using configured model rates."""
    return (
        input_tokens / 1_000_000 * ESTIMATED_INPUT_COST_PER_1M
        + output_tokens / 1_000_000 * ESTIMATED_OUTPUT_COST_PER_1M
    )
