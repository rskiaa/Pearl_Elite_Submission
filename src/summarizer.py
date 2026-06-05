"""OpenAI-backed and offline legal issue summarization pipeline."""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from typing import Any

import pandas as pd
from openai import OpenAI
from tqdm import tqdm

from .prompt_manager import PromptManager
from .state_extractor import extract_state, validate_state_code
from .utils import (
    MODEL,
    TEMPERATURE,
    estimate_cost,
    estimate_tokens,
    format_headline,
    load_api_key,
    normalize_one_line,
)


@dataclass
class SummaryResult:
    summary: str
    state: str
    confidence: float
    headline: str
    input_tokens_estimate: int
    output_tokens_estimate: int
    estimated_cost_usd: float
    source: str = "openai"

    def as_dict(self) -> dict[str, Any]:
        return {
            "summary": self.summary,
            "state": self.state,
            "confidence": round(self.confidence, 3),
            "generated_summary": self.headline,
            "input_tokens_estimate": self.input_tokens_estimate,
            "output_tokens_estimate": self.output_tokens_estimate,
            "estimated_cost_usd": round(self.estimated_cost_usd, 6),
            "source": self.source,
        }


class NonRetryableAPIError(RuntimeError):
    """Raised when retrying would waste time or cost, such as auth/quota failures."""


class LegalSummarizer:
    """Deterministic summarizer with retries and structured JSON output."""

    def __init__(
        self,
        model: str = MODEL,
        prompt_version: str = "v5_production",
        max_retries: int = 3,
        retry_seconds: float = 1.0,
        offline: bool = False,
        client: OpenAI | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self.model = model
        self.prompt_manager = PromptManager(prompt_version)
        self.max_retries = max_retries
        self.retry_seconds = retry_seconds
        self.offline = offline
        self.logger = logger or logging.getLogger("pearl")
        self.client = client
        if not offline and self.client is None:
            load_api_key(required=True)
            self.client = OpenAI()

    def summarize_text(self, text: str) -> SummaryResult:
        if self.offline:
            payload = self._offline_summary(text)
            source = "offline"
        else:
            payload = self._call_openai(text)
            source = "openai"

        summary = normalize_one_line(payload.get("summary", "Legal issue intake"))
        model_state = validate_state_code(payload.get("state", ""))
        extracted_state, state_confidence = extract_state(text)
        confidence = self._coerce_confidence(payload.get("confidence", 0.75))

        state = ""
        if model_state and model_state == extracted_state and state_confidence >= 0.86:
            state = model_state
        elif source == "offline" and extracted_state and state_confidence >= 0.86:
            state = extracted_state

        if not state:
            confidence = min(confidence, 0.84)

        headline = format_headline(summary, state)
        input_tokens = estimate_tokens(text) + estimate_tokens(self.prompt_manager.system_prompt())
        output_tokens = estimate_tokens(json.dumps(payload))
        return SummaryResult(
            summary=summary,
            state=state,
            confidence=confidence,
            headline=headline,
            input_tokens_estimate=input_tokens,
            output_tokens_estimate=output_tokens,
            estimated_cost_usd=estimate_cost(input_tokens, output_tokens),
            source=source,
        )

    def summarize_dataframe(
        self,
        df: pd.DataFrame,
        text_column: str,
        batch_size: int = 10,
    ) -> pd.DataFrame:
        rows: list[dict[str, Any]] = []
        total = len(df)
        self.logger.info("Starting summarization: records=%s batch_size=%s", total, batch_size)

        for start in range(0, total, batch_size):
            batch = df.iloc[start : start + batch_size]
            self.logger.info("Processing batch rows %s-%s", start, start + len(batch) - 1)
            for _, row in tqdm(batch.iterrows(), total=len(batch), desc="Summarizing"):
                try:
                    result = self.summarize_text(str(row[text_column]))
                    rows.append(result.as_dict())
                except NonRetryableAPIError:
                    self.logger.exception("Stopping pipeline because OpenAI returned a non-retryable error.")
                    raise
                except Exception as exc:
                    self.logger.exception("Failed to summarize row: %s", exc)
                    fallback = self._failure_result(str(row[text_column]), exc)
                    rows.append(fallback.as_dict())

        output = pd.concat([df.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
        self._log_completion(output)
        return output

    def _call_openai(self, text: str) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                self.logger.info("OpenAI request attempt=%s model=%s", attempt, self.model)
                response = self.client.responses.create(
                    model=self.model,
                    temperature=TEMPERATURE,
                    input=self.prompt_manager.messages(text),
                    text={
                        "format": {
                            "type": "json_schema",
                            "name": "legal_issue_summary",
                            "schema": {
                                "type": "object",
                                "additionalProperties": False,
                                "properties": {
                                    "summary": {"type": "string"},
                                    "state": {"type": "string"},
                                    "confidence": {"type": "number"},
                                },
                                "required": ["summary", "state", "confidence"],
                            },
                            "strict": True,
                        }
                    },
                )
                return self._parse_response(response)
            except Exception as exc:
                last_error = exc
                if self._is_non_retryable_api_error(exc):
                    self.logger.error("Non-retryable OpenAI error: %s", exc)
                    raise NonRetryableAPIError(str(exc)) from exc
                self.logger.warning("OpenAI request failed attempt=%s error=%s", attempt, exc)
                if attempt < self.max_retries:
                    time.sleep(self.retry_seconds * attempt)
        raise RuntimeError(f"OpenAI summarization failed after retries: {last_error}")

    @staticmethod
    def _is_non_retryable_api_error(exc: Exception) -> bool:
        message = str(exc).lower()
        markers = [
            "insufficient_quota",
            "invalid_api_key",
            "incorrect api key",
            "authentication",
            "permission_denied",
        ]
        return any(marker in message for marker in markers)

    @staticmethod
    def _parse_response(response: Any) -> dict[str, Any]:
        raw = getattr(response, "output_text", None)
        if raw is None:
            raw = str(response)
        return json.loads(raw)

    @staticmethod
    def _coerce_confidence(value: Any) -> float:
        try:
            return max(0.0, min(1.0, float(value)))
        except (TypeError, ValueError):
            return 0.75

    def _offline_summary(self, text: str) -> dict[str, Any]:
        lowered = str(text or "").lower()
        patterns = [
            (("eviction", "writ", "tenant", "landlord", "lease"), "Landlord-tenant eviction and lease dispute"),
            (("dui", "dwi", "drinking and driving"), "DUI charge and toxicology evidence"),
            (("probate", "orphans court", "register of wills", "estate house"), "Probate court administration dispute"),
            (("trust", "trustee", "hospice", "dementia"), "Trust and estate planning issue"),
            (("divorce", "marital", "custody", "child support", "50/50"), "Family law and support dispute"),
            (("green card", "visa", "immigration", "study permit"), "Immigration application and status issue"),
            (("employment", "termination", "dismissal", "resignation"), "Employment termination and resignation issue"),
            (("contract", "license my work", "pro bono", "bar there"), "Professional licensing and contract issue"),
            (("car accident", "personal injury", "medical expenses"), "Personal injury damages after accident"),
            (("poa", "power of attorney", "guardianship"), "Power of attorney and guardianship issue"),
            (("tax", "shareholder", "business", "corporation", "mortgage"), "Business and tax compliance question"),
            (("speeding", "ticket", "citation"), "Traffic citation and points question"),
            (("blackmail", "no-contact", "protective", "abusive"), "Protective order and criminal safety issue"),
            (("school district", "teacher", "child's coat"), "School district response dispute"),
            (("firearm", "4473", "atf"), "Firearm purchase eligibility question"),
            (("nursing home", "medicaid", "social security"), "Elder care benefits planning issue"),
            (("veterinary", "vet", "dogs nails"), "Veterinary negligence and damages claim"),
        ]
        summary = "General legal issue intake"
        for keywords, candidate in patterns:
            if any(keyword in lowered for keyword in keywords):
                summary = candidate
                break
        state, state_confidence = extract_state(text)
        return {
            "summary": summary,
            "state": state if state_confidence >= 0.86 else "",
            "confidence": 0.78 if summary != "General legal issue intake" else 0.62,
        }

    def _failure_result(self, text: str, exc: Exception) -> SummaryResult:
        input_tokens = estimate_tokens(text)
        return SummaryResult(
            summary="Summarization failed for legal intake",
            state="",
            confidence=0.0,
            headline="Summarization failed for legal intake",
            input_tokens_estimate=input_tokens,
            output_tokens_estimate=0,
            estimated_cost_usd=estimate_cost(input_tokens, 0),
            source=f"error:{type(exc).__name__}",
        )

    def _log_completion(self, output: pd.DataFrame) -> None:
        records = len(output)
        input_tokens = int(output["input_tokens_estimate"].sum())
        output_tokens = int(output["output_tokens_estimate"].sum())
        cost = float(output["estimated_cost_usd"].sum())
        self.logger.info(
            "Completed summarization: records=%s input_tokens_est=%s output_tokens_est=%s cost_est=$%.6f",
            records,
            input_tokens,
            output_tokens,
            cost,
        )


def summarize(text: str) -> str:
    """Backward-compatible helper returning only the final headline."""
    return LegalSummarizer().summarize_text(text).headline
