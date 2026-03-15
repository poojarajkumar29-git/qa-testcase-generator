"""
Confluence API client for interacting with Atlassian Confluence.
"""

from typing import Any, Dict, Optional

import requests
from requests.auth import HTTPBasicAuth


class ConfluenceClient:
    """Client for interacting with Confluence REST API."""

    def __init__(self, base_url: str, email: str, api_token: str) -> None:
        """
        Initialize the Confluence client.

        Args:
            base_url: Base URL of your Confluence instance (e.g., https://your-domain.atlassian.net)
            email: Your Atlassian account email
            api_token: Your Atlassian API token
        """
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.auth = HTTPBasicAuth(email, api_token)
        self.session.headers.update({"Accept": "application/json"})

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """Make a GET request to the Confluence API."""
        response = self.session.get(f"{self.base_url}{path}", params=params, timeout=60)
        response.raise_for_status()
        return response.json()

    def get_page(self, page_id: str) -> Any:
        """
        Fetch a Confluence page by its ID.

        Args:
            page_id: The Confluence page ID

        Returns:
            JSON response containing page data
        """
        return self._get(
            f"/wiki/rest/api/content/{page_id}",
            params={"expand": "body.storage,version"},
        )
