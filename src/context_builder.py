"""
Build context from Jira and Confluence data for test case generation.
"""

import re
from typing import Any, List

from common.utils import clean_html, compact_json


def extract_confluence_page_ids(remote_links: Any) -> List[str]:
    """
    Extract Confluence page IDs from Jira remote links.

    Args:
        remote_links: List of remote link objects from Jira

    Returns:
        List of unique Confluence page IDs
    """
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
    """
    Build a structured summary of a Jira issue.

    Args:
        issue: Raw Jira issue object

    Returns:
        Structured dictionary with relevant issue information
    """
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
    """
    Build a structured summary of a Confluence page.

    Args:
        page: Raw Confluence page object

    Returns:
        Structured dictionary with relevant page information
    """
    return {
        "id": page.get("id"),
        "title": page.get("title"),
        "version": (page.get("version") or {}).get("number"),
        "body": clean_html(((page.get("body") or {}).get("storage") or {}).get("value")),
    }
