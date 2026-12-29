"""A small GitHub REST client. Public endpoints work without authentication."""
import os
import requests


class GitHubError(Exception):
    def __init__(self, message, status_code=None, retry_after=None):
        super().__init__(message)
        self.status_code = status_code
        self.retry_after = retry_after


class GitHubClient:
    BASE_URL = "https://api.github.com"

    def __init__(self, token=None, session=None):
        self.session = session or requests.Session()
        self.token = token if token is not None else os.getenv("GITHUB_TOKEN", "").strip()
        self.session.headers.update({
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "RepoProof-student-project",
        })
        if self.token:
            self.session.headers["Authorization"] = "Bearer " + self.token

    def get(self, path, params=None):
        try:
            response = self.session.get(self.BASE_URL + path, params=params, timeout=12)
        except requests.RequestException as exc:
            raise GitHubError("GitHub could not be reached. Check your internet connection; cached reports may still be available.") from exc

        # An expired optional token must never block anonymous public access.
        if response.status_code == 401 and self.session.headers.get("Authorization"):
            self.session.headers.pop("Authorization", None)
            try:
                response = self.session.get(self.BASE_URL + path, params=params, timeout=12)
            except requests.RequestException as exc:
                raise GitHubError("GitHub could not be reached. Check your connection.") from exc

        if response.status_code == 404:
            raise GitHubError("That public GitHub user or repository was not found. Check the spelling and visibility.", 404)
        if response.status_code in (403, 429):
            remaining = response.headers.get("X-RateLimit-Remaining")
            reset = response.headers.get("X-RateLimit-Reset")
            if remaining == "0" or response.status_code == 429:
                import datetime
                wait_until = "later"
                if reset:
                    try:
                        wait_until = datetime.datetime.fromtimestamp(int(reset), datetime.timezone.utc).strftime("%H:%M UTC")
                    except (ValueError, OverflowError):
                        pass
                raise GitHubError(
                    f"GitHub's public API rate limit has been reached. Try again after {wait_until}. "
                    "RepoProof will use saved cache where possible; checks that cannot be fetched are marked Not checked.",
                    response.status_code, reset,
                )
            raise GitHubError("GitHub temporarily declined this request. Please wait and retry.", response.status_code)
        if response.status_code >= 500:
            raise GitHubError("GitHub is temporarily unavailable. Please try again shortly.", response.status_code)
        if not response.ok:
            raise GitHubError(f"GitHub returned an unexpected response ({response.status_code}).", response.status_code)
        try:
            return response.json()
        except ValueError as exc:
            raise GitHubError("GitHub returned an unreadable response.") from exc

    def profile(self, username):
        return self.get(f"/users/{username}")

    def repositories(self, username):
        # Ask for only the six most recently updated repositories.
        return self.get(f"/users/{username}/repos", {"sort": "updated", "direction": "desc", "per_page": 6, "type": "owner"})

    def repository(self, owner, repo):
        return self.get(f"/repos/{owner}/{repo}")

    def readme(self, owner, repo):
        try:
            result = self.get(f"/repos/{owner}/{repo}/readme")
            import base64
            return base64.b64decode(result.get("content", "")).decode("utf-8", errors="replace")
        except GitHubError as exc:
            if exc.status_code == 404:
                return ""
            raise

    def tree(self, owner, repo, branch):
        try:
            return self.get(f"/repos/{owner}/{repo}/git/trees/{branch}", {"recursive": "1"})
        except GitHubError as exc:
            if exc.status_code == 404:
                return {"tree": [], "truncated": False}
            raise

    def commits(self, owner, repo):
        return self.get(f"/repos/{owner}/{repo}/commits", {"per_page": 30})
