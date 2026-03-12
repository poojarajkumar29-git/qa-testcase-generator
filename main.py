import argparse
import csv
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from openpyxl import Workbook
from requests.auth import HTTPBasicAuth


DEFAULT_FIELDS = ",".join(
    [
        "summary",
        "description",
        "status",
        "issuetype",
        "priority",
        "labels",
        "assignee",
        "reporter",
        "subtasks",
        "issuelinks",
        "attachment",
        "comment",
        "parent",
        "components",
    ]
)


def clean_html(value: Optional[str]) -> str:
    if not value:
        return ""
    soup = BeautifulSoup(value, "html.parser")
    text = soup.get_text("\n")
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def compact_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=True, indent=2)


class AtlassianClient:
    def __init__(self, base_url: str, email: str, api_token: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.auth = HTTPBasicAuth(email, api_token)
        self.session.headers.update({"Accept": "application/json"})

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        response = self.session.get(f"{self.base_url}{path}", params=params, timeout=60)
        response.raise_for_status()
        return response.json()

    def get_issue(self, issue_key: str) -> Any:
        return self._get(
            f"/rest/api/3/issue/{issue_key}",
            params={"fields": DEFAULT_FIELDS, "expand": "renderedFields"},
        )

    def get_remote_links(self, issue_key: str) -> Any:
        return self._get(f"/rest/api/3/issue/{issue_key}/remotelink")

    def get_confluence_page(self, page_id: str) -> Any:
        return self._get(
            f"/wiki/rest/api/content/{page_id}",
            params={"expand": "body.storage,version"},
        )


def extract_confluence_page_ids(remote_links: Any) -> Any:
    page_ids: List[str] = []
    for link in remote_links:
        global_id = link.get("globalId", "")
        match = re.search(r"pageId=(\d+)", global_id)
        if not match:
            url = link.get("object", {}).get("url", "")
            match = re.search(r"pageId=(\d+)", url)
        if match:
            page_ids.append(match.group(1))
    return list(dict.fromkeys(page_ids))


def build_issue_summary(issue: Any) -> Any:
    fields = issue.get("fields", {})
    rendered = issue.get("renderedFields", {})

    def issue_brief(item: Any) -> Any:
        item_fields = item.get("fields", {})
        return {
            "key": item.get("key"),
            "summary": item_fields.get("summary"),
            "status": item_fields.get("status", {}).get("name"),
            "priority": item_fields.get("priority", {}).get("name"),
            "issue_type": item_fields.get("issuetype", {}).get("name"),
        }

    links = []
    for link in fields.get("issuelinks", []) or []:
        link_type = link.get("type", {}).get("name")
        if link.get("inwardIssue"):
            links.append(
                {
                    "relationship": link_type,
                    "direction": "inward",
                    "issue": issue_brief(link["inwardIssue"]),
                }
            )
        if link.get("outwardIssue"):
            links.append(
                {
                    "relationship": link_type,
                    "direction": "outward",
                    "issue": issue_brief(link["outwardIssue"]),
                }
            )

    subtasks = [issue_brief(item) for item in fields.get("subtasks", []) or []]

    comments = []
    for comment in (fields.get("comment", {}) or {}).get("comments", []) or []:
        body = comment.get("body")
        if isinstance(body, dict):
            body_text = compact_json(body)
        else:
            body_text = clean_html(body)
        comments.append(
            {
                "author": comment.get("author", {}).get("displayName"),
                "created": comment.get("created"),
                "body": body_text,
            }
        )

    return {
        "key": issue.get("key"),
        "summary": fields.get("summary"),
        "status": fields.get("status", {}).get("name"),
        "priority": fields.get("priority", {}).get("name"),
        "issue_type": fields.get("issuetype", {}).get("name"),
        "labels": fields.get("labels", []),
        "components": [item.get("name") for item in fields.get("components", []) or []],
        "assignee": fields.get("assignee", {}).get("displayName") if fields.get("assignee") else None,
        "reporter": fields.get("reporter", {}).get("displayName") if fields.get("reporter") else None,
        "parent": issue_brief(fields.get("parent")) if fields.get("parent") else None,
        "description": clean_html(rendered.get("description") or fields.get("description")),
        "subtasks": subtasks,
        "linked_issues": links,
        "comments": comments,
    }


def build_confluence_summary(page: Any) -> Any:
    return {
        "id": page.get("id"),
        "title": page.get("title"),
        "version": (page.get("version") or {}).get("number"),
        "body": clean_html(((page.get("body") or {}).get("storage") or {}).get("value")),
    }


def read_prompt_template(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def build_prompt(template: str, jira_summary: Any, linked_context: Any) -> str:
    return template.format(
        jira_key=jira_summary["key"],
        jira_context=compact_json(jira_summary),
        linked_context=compact_json(linked_context),
    )


def extract_csv_text(llm_text: str) -> str:
    fenced = re.search(r"```(?:csv)?\s*(.*?)```", llm_text, re.DOTALL)
    if fenced:
        return fenced.group(1).strip()
    return llm_text.strip()


def _is_anthropic(api_url: str) -> bool:
    return "anthropic.com" in api_url


def call_llm(api_url: str, api_key: str, model: str, prompt: str, max_retries: int = 5) -> str:
    anthropic = _is_anthropic(api_url)

    if anthropic:
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        payload: Dict[str, Any] = {
            "model": model,
            "max_tokens": 8192,
            "temperature": 0.2,
            "system": "Return only valid CSV. Do not include markdown fences or explanations.",
            "messages": [{"role": "user", "content": prompt}],
        }
    else:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "temperature": 0.2,
            "messages": [
                {
                    "role": "system",
                    "content": "Return only valid CSV. Do not include markdown fences or explanations.",
                },
                {"role": "user", "content": prompt},
            ],
        }

    for attempt in range(max_retries):
        response = requests.post(api_url, headers=headers, json=payload, timeout=300)
        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 0))
            wait = retry_after if retry_after > 0 else (2 ** attempt) * 5
            print(f"Rate limited. Retrying in {wait}s (attempt {attempt + 1}/{max_retries})...")
            time.sleep(wait)
            continue
        response.raise_for_status()
        data = response.json()
        if anthropic:
            return data["content"][0]["text"]
        return data["choices"][0]["message"]["content"]
    raise RuntimeError(f"LLM API request failed after {max_retries} retries due to rate limiting.")


def write_csv(path: Path, text: str) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        f.write(text)


def write_xlsx_from_csv(csv_path: Path, xlsx_path: Path) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Testcases"

    with csv_path.open("r", encoding="utf-8", newline="") as file_obj:
        reader = csv.reader(file_obj)
        for row in reader:
            sheet.append(row)

    workbook.save(xlsx_path)


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def log(msg: str) -> None:
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate QA testcases from Jira and Confluence.")
    parser.add_argument("--jira", required=True, help="Jira issue key, for example ES-99888")
    parser.add_argument("--output-dir", default=os.getenv("OUTPUT_DIR", "output"))
    parser.add_argument("--prompt", default=os.getenv("PROMPT_TEMPLATE", "prompts/testcase_prompt.txt"))
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    args = parse_args()

    base_url = os.environ["ATLASSIAN_BASE_URL"]
    email = os.environ["ATLASSIAN_EMAIL"]
    api_token = os.environ["ATLASSIAN_API_TOKEN"]
    llm_api_url = os.environ["LLM_API_URL"]
    llm_api_key = os.environ["LLM_API_KEY"]
    llm_model = os.environ["LLM_MODEL"]

    output_dir = Path(args.output_dir)
    prompt_path = Path(args.prompt)
    ensure_dir(output_dir)

    atlassian = AtlassianClient(base_url, email, api_token)

    log(f"Fetching Jira issue {args.jira}...")
    t0 = time.time()
    issue = atlassian.get_issue(args.jira)
    log(f"Jira issue fetched ({time.time() - t0:.1f}s)")
    log(f"Title: {issue.get('fields', {}).get('summary', 'N/A')}")

    log("Fetching remote links...")
    t0 = time.time()
    remote_links = atlassian.get_remote_links(args.jira)
    page_ids = extract_confluence_page_ids(remote_links)
    log(f"Found {len(remote_links)} remote link(s), {len(page_ids)} Confluence page(s) ({time.time() - t0:.1f}s)")

    confluence_pages = []
    for page_id in page_ids:
        log(f"Fetching Confluence page {page_id}...")
        t0 = time.time()
        confluence_pages.append(atlassian.get_confluence_page(page_id))
        log(f"Confluence page fetched ({time.time() - t0:.1f}s)")

    log("Building context and prompt...")
    jira_summary = build_issue_summary(issue)
    linked_context = {
        "remote_links": remote_links,
        "confluence_pages": [build_confluence_summary(page) for page in confluence_pages],
    }
    prompt_template = read_prompt_template(prompt_path)
    prompt = build_prompt(prompt_template, jira_summary, linked_context)
    prompt_tokens_approx = len(prompt) // 4
    log(f"Prompt ready (~{prompt_tokens_approx} tokens). Calling {llm_model}... (this usually takes 30-90s)")

    t0 = time.time()
    llm_response = call_llm(llm_api_url, llm_api_key, llm_model, prompt)
    log(f"LLM response received ({time.time() - t0:.1f}s)")

    csv_text = extract_csv_text(llm_response)

    csv_path = output_dir / f"testcases_{args.jira}.csv"
    xlsx_path = output_dir / f"testcases_{args.jira}.xlsx"

    write_csv(csv_path, csv_text)
    write_xlsx_from_csv(csv_path, xlsx_path)

    log(f"Done! Generated: {csv_path}")
    log(f"Done! Generated: {xlsx_path}")


if __name__ == "__main__":
    main()
