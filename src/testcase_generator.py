"""
Generate test cases using LLM based on Jira and Confluence context.
"""

import re
from pathlib import Path
from typing import Any

from common.llm_client import call_llm
from common.utils import compact_json


def read_prompt_template(path: Path) -> str:
    """
    Read the prompt template from a file.

    Args:
        path: Path to the prompt template file

    Returns:
        Template content as string
    """
    return path.read_text(encoding="utf-8")


def build_prompt(template: str, jira_summary: Any, linked_context: Any) -> str:
    """
    Build the final prompt by filling in the template with context.

    Args:
        template: Prompt template string
        jira_summary: Structured Jira issue summary
        linked_context: Structured context from linked resources

    Returns:
        Complete prompt string
    """
    return template.format(
        jira_key=jira_summary["key"],
        jira_context=compact_json(jira_summary),
        linked_context=compact_json(linked_context),
    )


def extract_csv_text(llm_text: str) -> str:
    """
    Extract CSV content from LLM response, handling markdown fences.

    Args:
        llm_text: Raw LLM response text

    Returns:
        Clean CSV text
    """
    fenced = re.search(r"```(?:csv)?\s*(.*?)```", llm_text, re.DOTALL)
    if fenced:
        return fenced.group(1).strip()
    return llm_text.strip()


def generate_testcases(
    api_url: str,
    api_key: str,
    model: str,
    prompt: str,
) -> str:
    """
    Generate test cases using LLM.

    Args:
        api_url: LLM API endpoint
        api_key: API key for authentication
        model: Model name to use
        prompt: Complete prompt with context

    Returns:
        CSV text containing generated test cases
    """
    system_prompt = "Return only valid CSV. Do not include markdown fences or explanations."
    llm_response = call_llm(
        api_url=api_url,
        api_key=api_key,
        model=model,
        prompt=prompt,
        system_prompt=system_prompt,
        temperature=0.2,
        max_tokens=16000,
    )
    return extract_csv_text(llm_response)
