"""
RepoProof GitHub API client.

Handles public GitHub API requests, optional authentication,
rate limits, transient failures and unexpected responses.
"""

import base64
import os
import time
from datetime import datetime, timezone

import requests


class GitHubAPIError(Exception):
    """A readable error returned by the GitHub API client."""

    def __init__(self, message, status_code=502):
        super().__init__(message)
        self.status_code = status_code


class GitHubClient:

    BASE_URL = "https://api.github.com"

    def __init__(self, token=None, timeout=12, retries=1):

        self.token = token or os.getenv("GITHUB_TOKEN")
        self.timeout = timeout
        self.retries = max(0, retries)

    def _headers(self):

        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "RepoProof-GitHub-Analyzer"
        }

        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        return headers

    @staticmethod
    def _rate_limit_message(response):

        reset = response.headers.get("X-RateLimit-Reset")
        retry_after = response.headers.get("Retry-After")

        if retry_after:
            return (
                "GitHub has temporarily limited requests. "
                f"Please wait approximately {retry_after} seconds and try again."
            )

        if reset:
            try:
                reset_time = datetime.fromtimestamp(
                    int(reset),
                    tz=timezone.utc
                )

                readable_time = reset_time.strftime(
                    "%d %b %Y, %H:%M UTC"
                )

                return (
                    "GitHub API rate limit reached. "
                    f"The limit is expected to reset at {readable_time}."
                )

            except (ValueError, TypeError, OverflowError, OSError):
                pass

        return (
            "GitHub API rate limit reached. "
            "Please try again later."
        )

    def _get(self, path, allow_missing=False):

        url = f"{self.BASE_URL}{path}"

        for attempt in range(self.retries + 1):

            try:

                response = requests.get(
                    url,
                    headers=self._headers(),
                    timeout=self.timeout
                )

            except requests.Timeout:

                if attempt < self.retries:
                    time.sleep(0.4 * (attempt + 1))
                    continue

                raise GitHubAPIError(
                    "GitHub took too long to respond. Please try again.",
                    504
                )

            except requests.ConnectionError:

                if attempt < self.retries:
                    time.sleep(0.4 * (attempt + 1))
                    continue

                raise GitHubAPIError(
                    "Could not connect to GitHub. Check your internet connection.",
                    503
                )

            except requests.RequestException:

                raise GitHubAPIError(
                    "A network error occurred while contacting GitHub.",
                    503
                )

            status = response.status_code

            # Missing optional resources are allowed.
            if status == 404 and allow_missing:
                return None

            if status == 404:
                raise GitHubAPIError(
                    "That public GitHub user or repository was not found.",
                    404
                )

            # GitHub rate limits.
            if status == 429:
                raise GitHubAPIError(
                    self._rate_limit_message(response),
                    429
                )

            if status == 403:

                remaining = response.headers.get(
                    "X-RateLimit-Remaining"
                )

                if remaining == "0":
                    raise GitHubAPIError(
                        self._rate_limit_message(response)
                        + " An optional GitHub token increases the API limit.",
                        429
                    )

                raise GitHubAPIError(
                    "GitHub refused this request. "
                    "It may be a temporary secondary rate limit.",
                    403
                )

            if status == 401:
                raise GitHubAPIError(
                    "GitHub authentication failed. "
                    "Check your optional token configuration.",
                    401
                )

            # Retry temporary GitHub server errors.
            if status in (500, 502, 503, 504):

                if attempt < self.retries:
                    time.sleep(0.4 * (attempt + 1))
                    continue

                raise GitHubAPIError(
                    "GitHub is temporarily experiencing problems. "
                    "Please try again shortly.",
                    503
                )

            if not response.ok:
                raise GitHubAPIError(
                    f"GitHub returned an unexpected response ({status}).",
                    502
                )

            try:
                return response.json()

            except ValueError:
                raise GitHubAPIError(
                    "GitHub returned an unreadable response. Please retry.",
                    502
                )

        raise GitHubAPIError(
            "GitHub could not complete the request.",
            503
        )

    def get_user(self, username):
        return self._get(f"/users/{username}")

    def get_user_repositories(self, username):

        data = self._get(
            f"/users/{username}/repos?sort=updated&per_page=30&type=public"
        )

        if not isinstance(data, list):
            raise GitHubAPIError(
                "GitHub returned an unexpected repository list.",
                502
            )

        return [
            repo for repo in data
            if isinstance(repo, dict) and not repo.get("fork")
        ]

    def get_repository(self, owner, name):
        return self._get(f"/repos/{owner}/{name}")

    def get_readme(self, owner, name):

        result = self._get(
            f"/repos/{owner}/{name}/readme",
            allow_missing=True
        )

        if not result:
            return ""

        if not isinstance(result, dict):
            return ""

        content = result.get("content", "")
        encoding = result.get("encoding", "")

        if not content or encoding != "base64":
            return ""

        try:

            decoded = base64.b64decode(
                content,
                validate=False
            )

            return decoded.decode(
                "utf-8",
                errors="replace"
            )

        except (ValueError, TypeError):
            return ""

    def get_root_contents(self, owner, name):

        result = self._get(
            f"/repos/{owner}/{name}/contents",
            allow_missing=True
        )

        return result if isinstance(result, list) else []

    def get_workflows(self, owner, name):

        data = self._get(
            f"/repos/{owner}/{name}/actions/workflows",
            allow_missing=True
        )

        if not isinstance(data, dict):
            return []

        workflows = data.get("workflows", [])

        return workflows if isinstance(workflows, list) else []

    def get_recent_commits(self, owner, name, limit=30):

        limit = max(1, min(int(limit), 100))

        result = self._get(
            f"/repos/{owner}/{name}/commits?per_page={limit}",
            allow_missing=True
        )

        return result if isinstance(result, list) else []
