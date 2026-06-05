import pytest

from src.prompt_manager import PromptManager


def test_prompt_manager_exposes_five_versions():
    versions = PromptManager.versions()
    assert len(versions) >= 5
    assert "v5_production" in versions


def test_production_prompt_requires_json_and_state_caution():
    prompt = PromptManager("v5_production").system_prompt()
    assert "valid JSON" in prompt
    assert "Never hallucinate a state" in prompt


def test_unknown_prompt_version_raises():
    with pytest.raises(ValueError):
        PromptManager("missing").system_prompt()

