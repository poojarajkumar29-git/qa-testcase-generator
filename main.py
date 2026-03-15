"""
QA Test Case Generator - CLI Entry Point

This tool generates structured QA test cases from Jira tickets using AI.
It fetches Jira issue data, linked Confluence pages, and uses an LLM to
generate comprehensive test cases exported as CSV and Excel files.
"""

import argparse
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

# Add project root to Python path so that common/ and src/ are importable
sys.path.insert(0, str(Path(__file__).parent))

from common.confluence_client import ConfluenceClient
from common.excel_exporter import write_csv, write_xlsx_from_csv
from common.jira_client import JiraClient
from common.utils import ensure_dir, log

from src.context_builder import (
    build_confluence_summary,
    build_issue_summary,
    extract_confluence_page_ids,
)
from src.testcase_generator import (
    build_prompt,
    generate_testcases,
    read_prompt_template,
)


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate QA testcases from Jira and Confluence."
    )
    parser.add_argument(
        "--jira",
        required=True,
        help="Jira issue key, for example ES-99888",
    )
    parser.add_argument(
        "--output-dir",
        default=os.getenv("OUTPUT_DIR", "output"),
        help="Directory to save generated files",
    )
    parser.add_argument(
        "--prompt",
        default=os.getenv("PROMPT_TEMPLATE", "prompts/testcase_prompt.txt"),
        help="Path to prompt template file",
    )
    return parser.parse_args()


def main() -> None:
    """Main entry point for the test case generator."""
    load_dotenv()
    args = parse_args()

    # Load configuration from environment
    base_url = os.environ["ATLASSIAN_BASE_URL"]
    email = os.environ["ATLASSIAN_EMAIL"]
    api_token = os.environ["ATLASSIAN_API_TOKEN"]
    llm_api_url = os.environ["LLM_API_URL"]
    llm_api_key = os.environ["LLM_API_KEY"]
    llm_model = os.environ["LLM_MODEL"]

    output_dir = Path(args.output_dir)
    prompt_path = Path(args.prompt)
    ensure_dir(output_dir)

    # Initialize clients
    jira_client = JiraClient(base_url, email, api_token)
    confluence_client = ConfluenceClient(base_url, email, api_token)

    # Fetch Jira issue
    log(f"Fetching Jira issue {args.jira}...")
    t0 = time.time()
    issue = jira_client.get_issue(args.jira)
    log(f"Jira issue fetched ({time.time() - t0:.1f}s)")
    log(f"Title: {issue.get('fields', {}).get('summary', 'N/A')}")

    # Fetch remote links and Confluence pages
    log("Fetching remote links...")
    t0 = time.time()
    remote_links = jira_client.get_remote_links(args.jira)
    page_ids = extract_confluence_page_ids(remote_links)
    log(
        f"Found {len(remote_links)} remote link(s), "
        f"{len(page_ids)} Confluence page(s) ({time.time() - t0:.1f}s)"
    )

    confluence_pages = []
    for page_id in page_ids:
        log(f"Fetching Confluence page {page_id}...")
        t0 = time.time()
        confluence_pages.append(confluence_client.get_page(page_id))
        log(f"Confluence page fetched ({time.time() - t0:.1f}s)")

    # Build context and prompt
    log("Building context and prompt...")
    jira_summary = build_issue_summary(issue)
    linked_context = {
        "remote_links": remote_links,
        "confluence_pages": [build_confluence_summary(page) for page in confluence_pages],
    }
    prompt_template = read_prompt_template(prompt_path)
    prompt = build_prompt(prompt_template, jira_summary, linked_context)
    prompt_tokens_approx = len(prompt) // 4
    log(
        f"Prompt ready (~{prompt_tokens_approx} tokens). "
        f"Calling {llm_model}... (this usually takes 30-90s)"
    )

    # Generate test cases using LLM
    t0 = time.time()
    csv_text = generate_testcases(llm_api_url, llm_api_key, llm_model, prompt)
    log(f"LLM response received ({time.time() - t0:.1f}s)")

    # Export results
    csv_path = output_dir / f"testcases_{args.jira}.csv"
    xlsx_path = output_dir / f"testcases_{args.jira}.xlsx"

    write_csv(csv_path, csv_text)
    write_xlsx_from_csv(csv_path, xlsx_path)

    log(f"Done! Generated: {csv_path}")
    log(f"Done! Generated: {xlsx_path}")


if __name__ == "__main__":
    main()
