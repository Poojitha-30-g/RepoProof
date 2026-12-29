import unittest
from unittest.mock import Mock
from requests import RequestException
from repoproof.github_client import GitHubClient, GitHubError

class GitHubClientTests(unittest.TestCase):
    def test_public_requests_work_without_a_token(self):
        session = Mock()
        session.headers = {}
        response = Mock(status_code=200, ok=True)
        response.json.return_value = {"login": "octocat"}
        session.get.return_value = response
        client = GitHubClient(token="", session=session)
        self.assertEqual(client.profile("octocat")["login"], "octocat")
        self.assertNotIn("Authorization", session.headers)

    def test_expired_optional_token_falls_back_to_anonymous_access(self):
        session = Mock()
        session.headers = {"Authorization": "Bearer expired-token"}
        unauthorized = Mock(status_code=401, ok=False, headers={})
        success = Mock(status_code=200, ok=True)
        success.json.return_value = {"login": "octocat"}
        session.get.side_effect = [unauthorized, success]
        client = GitHubClient(token="expired-token", session=session)
        self.assertEqual(client.profile("octocat")["login"], "octocat")
        self.assertNotIn("Authorization", session.headers)
        self.assertEqual(session.get.call_count, 2)

    def test_rate_limit_has_a_clear_message(self):
        session = Mock()
        session.headers = {}
        response = Mock(status_code=403, ok=False)
        response.headers = {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "0"}
        session.get.return_value = response
        client = GitHubClient(token="", session=session)
        with self.assertRaises(GitHubError) as caught:
            client.profile("octocat")
        self.assertIn("rate limit", str(caught.exception).lower())

    def test_missing_repository_returns_not_found(self):
        session = Mock()
        session.headers = {}
        session.get.return_value = Mock(status_code=404, ok=False, headers={})
        client = GitHubClient(token="", session=session)
        with self.assertRaises(GitHubError) as caught:
            client.repository("octocat", "missing")
        self.assertEqual(caught.exception.status_code, 404)

    def test_network_failure_is_explained(self):
        session = Mock()
        session.headers = {}
        session.get.side_effect = RequestException("offline")
        client = GitHubClient(token="", session=session)
        with self.assertRaises(GitHubError) as caught:
            client.profile("octocat")
        self.assertIn("internet connection", str(caught.exception))

if __name__ == "__main__":
    unittest.main()
