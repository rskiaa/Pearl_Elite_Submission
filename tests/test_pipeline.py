import json

import pandas as pd
import pytest

from src.summarizer import LegalSummarizer, NonRetryableAPIError
from src.utils import load_api_key


class FakeResponse:
    output_text = json.dumps(
        {
            "summary": "Eviction writ after rent payment",
            "state": "ME",
            "confidence": 0.93,
        }
    )


class FakeResponses:
    def create(self, **kwargs):
        assert kwargs["model"] == "gpt-4.1-mini"
        assert kwargs["temperature"] == 0
        return FakeResponse()


class FakeClient:
    responses = FakeResponses()


class QuotaResponses:
    def create(self, **kwargs):
        raise RuntimeError("Error code: 429 - insufficient_quota")


class QuotaClient:
    responses = QuotaResponses()


def test_missing_api_key_validation(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(EnvironmentError, match="OPENAI_API_KEY not found"):
        load_api_key(required=True)


def test_summarizer_parses_structured_output_with_mock_client():
    summarizer = LegalSummarizer(client=FakeClient())
    result = summarizer.summarize_text("Can a Maine landlord stop a writ after payment?")
    assert result.summary == "Eviction writ after rent payment"
    assert result.state == "ME"
    assert result.headline == "Eviction writ after rent payment (ME)"


def test_offline_batch_pipeline_outputs_required_columns():
    df = pd.DataFrame({"QuestionText": ["Tenant eviction dispute in Nevada"]})
    summarizer = LegalSummarizer(offline=True)
    output = summarizer.summarize_dataframe(df, text_column="QuestionText", batch_size=1)
    assert "generated_summary" in output.columns
    assert "confidence" in output.columns
    assert output.loc[0, "state"] == "NV"


def test_non_retryable_api_error_stops_batch():
    df = pd.DataFrame({"QuestionText": ["Question one", "Question two"]})
    summarizer = LegalSummarizer(client=QuotaClient())
    with pytest.raises(NonRetryableAPIError):
        summarizer.summarize_dataframe(df, text_column="QuestionText", batch_size=1)
