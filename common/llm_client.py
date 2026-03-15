"""
LLM client for interacting with OpenAI and Anthropic APIs.
"""

import time
from typing import Any, Dict

import requests


def _is_anthropic(api_url: str) -> bool:
    """Check if the API URL is for Anthropic."""
    return "anthropic.com" in api_url


def call_llm(
    api_url: str,
    api_key: str,
    model: str,
    prompt: str,
    system_prompt: str = "You are a helpful assistant.",
    temperature: float = 0.2,
    max_tokens: int = 8192,
    max_retries: int = 5,
) -> str:
    """
    Call an LLM API (OpenAI or Anthropic) with automatic retry logic.

    Args:
        api_url: The API endpoint URL
        api_key: API key for authentication
        model: Model name (e.g., 'gpt-4', 'claude-3-5-sonnet-20241022')
        prompt: The user prompt/query
        system_prompt: System instruction for the model
        temperature: Sampling temperature (0.0 to 1.0)
        max_tokens: Maximum tokens in the response
        max_retries: Number of retries for rate limiting

    Returns:
        The model's text response

    Raises:
        RuntimeError: If all retries are exhausted
    """
    anthropic = _is_anthropic(api_url)

    if anthropic:
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            # Enables up to 128K output tokens on supported models (e.g. claude-3-7-sonnet+)
            "anthropic-beta": "output-128k-2025-02-19",
            "Content-Type": "application/json",
        }
        payload: Dict[str, Any] = {
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "system": system_prompt,
            "messages": [{"role": "user", "content": prompt}],
        }
    else:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
        }

    for attempt in range(max_retries):
        response = requests.post(api_url, headers=headers, json=payload, timeout=300)
        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 0))
            wait = retry_after if retry_after > 0 else (2**attempt) * 5
            print(f"Rate limited. Retrying in {wait}s (attempt {attempt + 1}/{max_retries})...")
            time.sleep(wait)
            continue
        response.raise_for_status()
        data = response.json()
        if anthropic:
            stop_reason = data.get("stop_reason")
            if stop_reason == "max_tokens":
                print(
                    f"WARNING: LLM response was truncated (stop_reason=max_tokens). "
                    f"The output may be incomplete. Consider increasing max_tokens."
                )
            return data["content"][0]["text"]
        finish_reason = data.get("choices", [{}])[0].get("finish_reason")
        if finish_reason == "length":
            print(
                f"WARNING: LLM response was truncated (finish_reason=length). "
                f"The output may be incomplete. Consider increasing max_tokens."
            )
        return data["choices"][0]["message"]["content"]

    raise RuntimeError(f"LLM API request failed after {max_retries} retries due to rate limiting.")
