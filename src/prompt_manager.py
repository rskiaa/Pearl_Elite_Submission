"""Prompt selection and message construction."""

from __future__ import annotations

from dataclasses import dataclass

from .prompts import DEFAULT_PROMPT_VERSION, PROMPT_VERSIONS


@dataclass(frozen=True)
class PromptManager:
    """Small prompt registry wrapper used by the pipeline and tests."""

    version: str = DEFAULT_PROMPT_VERSION

    def system_prompt(self) -> str:
        if self.version not in PROMPT_VERSIONS:
            available = ", ".join(sorted(PROMPT_VERSIONS))
            raise ValueError(f"Unknown prompt version '{self.version}'. Available: {available}")
        return PROMPT_VERSIONS[self.version]

    def messages(self, text: str) -> list[dict[str, str]]:
        return [
            {"role": "system", "content": self.system_prompt()},
            {"role": "user", "content": str(text or "")},
        ]

    @staticmethod
    def versions() -> list[str]:
        return sorted(PROMPT_VERSIONS)

