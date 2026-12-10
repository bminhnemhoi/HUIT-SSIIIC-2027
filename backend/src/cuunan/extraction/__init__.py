"""Tầng L0 — trích xuất có kiểu: quy tắc (offline) + LLM (Ollama/Anthropic/tương thích OpenAI) có bộ đệm."""

from cuunan.extraction.llm import (
    AnthropicClient,
    JsonCache,
    LlmClient,
    LlmError,
    LlmFields,
    OllamaClient,
    OpenAICompatibleClient,
)
from cuunan.extraction.rules import RuleFindings, analyse
from cuunan.extraction.service import ExtractionOutcome, ExtractionService

__all__ = [
    "AnthropicClient",
    "ExtractionOutcome",
    "ExtractionService",
    "JsonCache",
    "LlmClient",
    "LlmError",
    "LlmFields",
    "OllamaClient",
    "OpenAICompatibleClient",
    "RuleFindings",
    "analyse",
]
