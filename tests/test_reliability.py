import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import Mock, patch

import requests

from repoproof.github_client import GitHubClient, GitHubAPIError
from repoproof.cache import ReportCache


class GitHubClientTests(unittest.TestCase):

    @patch("repoproof.github_client.requests.get")
    def test_successful_request(self, mock_get):

        response = Mock()
        response.status_code = 200
        response.ok = True
        response.json.return_value = {"login": "octocat"}

        mock_get.return_value = response

        client = GitHubClient(retries=0)

        result = client.get_user("octocat")

        self.assertEqual(result["login"], "octocat")

    @patch("repoproof.github_client.requests.get")
    def test_not_found_error(self, mock_get):

        response = Mock()
        response.status_code = 404
        response.ok = False
        response.headers = {}

        mock_get.return_value = response

        client = GitHubClient(retries=0)

        with self.assertRaises(GitHubAPIError) as error:
            client.get_user("missing-user")

        self.assertEqual(error.exception.status_code, 404)

    @patch("repoproof.github_client.requests.get")
    def test_rate_limit_error(self, mock_get):

        response = Mock()
        response.status_code = 403
        response.ok = False
        response.headers = {
            "X-RateLimit-Remaining": "0"
        }

        mock_get.return_value = response

        client = GitHubClient(retries=0)

        with self.assertRaises(GitHubAPIError) as error:
            client.get_user("octocat")

        self.assertEqual(error.exception.status_code, 429)

    @patch("repoproof.github_client.requests.get")
    def test_timeout_error(self, mock_get):

        mock_get.side_effect = requests.Timeout()

        client = GitHubClient(retries=0)

        with self.assertRaises(GitHubAPIError) as error:
            client.get_user("octocat")

        self.assertEqual(error.exception.status_code, 504)

    @patch("repoproof.github_client.requests.get")
    def test_optional_missing_readme(self, mock_get):

        response = Mock()
        response.status_code = 404
        response.ok = False
        response.headers = {}

        mock_get.return_value = response

        client = GitHubClient(retries=0)

        result = client.get_readme("octocat", "missing")

        self.assertEqual(result, "")


class ReportCacheTests(unittest.TestCase):

    def setUp(self):

        self.temp_directory = tempfile.TemporaryDirectory()

        self.database = str(
            Path(self.temp_directory.name) / "reports.db"
        )

        self.cache = ReportCache(
            self.database,
            ttl_hours=6
        )

    def tearDown(self):

        self.temp_directory.cleanup()

    def test_save_and_retrieve_report(self):

        report = {
            "score": 85,
            "name": "Sample"
        }

        self.cache.set("octocat/sample", report)

        result = self.cache.get("octocat/sample")

        self.assertEqual(result, report)

    def test_missing_report_returns_none(self):

        self.assertIsNone(
            self.cache.get("missing/repository")
        )

    def test_delete_report(self):

        self.cache.set("octocat/sample", {"score": 90})

        self.cache.delete("octocat/sample")

        self.assertIsNone(
            self.cache.get("octocat/sample")
        )

    def test_corrupted_json_returns_none(self):

        import sqlite3

        connection = sqlite3.connect(self.database)

        try:
            connection.execute(
                """
                INSERT OR REPLACE INTO reports
                (repo_key, report_json, saved_at)
                VALUES (?, ?, ?)
                """,
                (
                    "broken/repository",
                    "{invalid-json",
                    "2026-12-29T00:00:00+00:00"
                )
            )
            connection.commit()
        finally:
            connection.close()

        self.assertIsNone(
            self.cache.get("broken/repository")
        )

    def test_clear_expired_returns_count(self):

        self.cache.set("octocat/sample", {"score": 90})

        # The current report is not expired.
        self.assertEqual(
            self.cache.clear_expired(),
            0
        )


if __name__ == "__main__":
    unittest.main()
