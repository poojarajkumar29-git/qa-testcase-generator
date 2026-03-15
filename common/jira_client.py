"""
Jira API client for interacting with Atlassian Jira.
"""

from typing import Any, Dict, Optional

import requests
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


class JiraClient:
    """Client for interacting with Jira REST API."""

    def __init__(self, base_url: str, email: str, api_token: str) -> None:
        """
        Initialize the Jira client.

        Args:
            base_url: Base URL of your Jira instance (e.g., https://your-domain.atlassian.net)
            email: Your Atlassian account email
            api_token: Your Atlassian API token
        """
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.auth = HTTPBasicAuth(email, api_token)
        self.session.headers.update({"Accept": "application/json"})

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """Make a GET request to the Jira API."""
        response = self.session.get(f"{self.base_url}{path}", params=params, timeout=60)
        response.raise_for_status()
        return response.json()

    def get_issue(self, issue_key: str, fields: str = DEFAULT_FIELDS) -> Any:
        """
        Fetch a Jira issue by its key.

        Args:
            issue_key: The Jira issue key (e.g., 'PROJ-123')
            fields: Comma-separated list of fields to retrieve

        Returns:
            JSON response containing issue data
        """
        return self._get(
            f"/rest/api/3/issue/{issue_key}",
            params={"fields": fields, "expand": "renderedFields"},
        )

    def get_remote_links(self, issue_key: str) -> Any:
        """
        Get remote links (e.g., Confluence pages) associated with a Jira issue.

        Args:
            issue_key: The Jira issue key

        Returns:
            List of remote link objects
        """
        return self._get(f"/rest/api/3/issue/{issue_key}/remotelink")
