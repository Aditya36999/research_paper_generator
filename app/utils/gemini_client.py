"""
gemini_client.py — Centralised Gemini API wrapper.

Provides:
  - generate()        : plain text generation with retry + backoff
  - generate_json()   : generation with automatic JSON extraction
  - strip_fences()    : remove markdown code fences from a response
"""

import json
import logging
import re
import time

import google.generativeai as genai

from app.config import settings

logger = logging.getLogger(__name__)

genai.configure(api_key=settings.GEMINI_API_KEY)

_MODEL_NAME = "gemini-2.5-flash"
_model = genai.GenerativeModel(_MODEL_NAME)

_RETRY_ATTEMPTS = 3
_RETRY_BASE_DELAY = 2.0   # seconds; doubles each attempt


# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------

def generate(
    prompt: str,
    max_tokens: int = 8192,
    temperature: float = 0.85,
) -> str:
    """
    Call Gemini and return the response text.
    Retries up to _RETRY_ATTEMPTS times with exponential back-off.
    """
    config = {
        "max_output_tokens": max_tokens,
        "temperature": temperature,
        "top_p": 0.95,
    }
    last_error: Exception | None = None
    for attempt in range(1, _RETRY_ATTEMPTS + 1):
        try:
            response = _model.generate_content(prompt, generation_config=config)
            return response.text.strip()
        except Exception as exc:
            last_error = exc
            wait = _RETRY_BASE_DELAY * (2 ** (attempt - 1))
            logger.warning("Gemini attempt %d/%d failed (%s). Retrying in %.1fs…",
                           attempt, _RETRY_ATTEMPTS, exc, wait)
            time.sleep(wait)

    raise RuntimeError(f"Gemini API failed after {_RETRY_ATTEMPTS} attempts: {last_error}")


def generate_json(
    prompt: str,
    max_tokens: int = 4096,
    temperature: float = 0.4,
) -> dict | list:
    """
    Call Gemini expecting a JSON response.
    Strips markdown fences and extracts the first JSON object/array found.
    Returns a parsed Python object, or raises ValueError on failure.
    """
    raw = generate(prompt, max_tokens=max_tokens, temperature=temperature)
    return _extract_json(raw)


def strip_fences(text: str) -> str:
    """Remove leading/trailing markdown code fences."""
    text = text.strip()
    text = re.sub(r"^```[a-z]*\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _extract_json(raw: str) -> dict | list:
    cleaned = strip_fences(raw)
    # Try direct parse first
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    # Try to find the first {...} or [...] block
    for pattern in (r"(\{.*\})", r"(\[.*\])"):
        match = re.search(pattern, cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                continue
    raise ValueError(f"No valid JSON found in Gemini response:\n{raw[:300]}")
