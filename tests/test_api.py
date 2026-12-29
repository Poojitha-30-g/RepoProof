import unittest
from unittest.mock import patch

from app import app, detailed_report
from repoproof.github_client import GitHubError


class ApiTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_health_does_not_require_token(self):
        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json["token_required"])
        self.assertEqual(response.json["default_repository_limit"], 6)
        self.assertTrue(response.json["bundled_demo_available"])
        self.assertTrue(
            response.json["bundled_profile_snapshot_available"]
        )

    def test_demo_profile_is_available_without_github(self):
        with patch("app.github") as github_mock:
            response = self.client.get("/api/demo")

            self.assertEqual(response.status_code, 200)
            self.assertGreaterEqual(
                len(response.json["repositories"]), 1
            )
            self.assertIn("reports", response.json)

            github_mock.profile.assert_not_called()
            github_mock.repositories.assert_not_called()

    def test_demo_profile_is_independent_of_developer_profile(self):
        response = self.client.get("/api/demo")

        names = {
            repo["full_name"]
            for repo in response.json["repositories"]
        }

        self.assertIn("octocat/Hello-World", names)
        self.assertIn("octocat/Spoon-Knife", names)
        self.assertNotIn("Poojitha-30-g/NoticeMitra", names)

    @patch("app.github")
    def test_poojitha_profile_loads_from_bundled_snapshot(
        self, github_mock
    ):
        response = self.client.post(
            "/api/profile",
            json={"query": "Poojitha-30-g"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["source"], "snapshot")
        self.assertEqual(
            response.json["profile"]["login"], "Poojitha-30-g"
        )
        self.assertEqual(response.json["repositories_shown"], 6)
        self.assertTrue(response.json["snapshot_updated_at"])

        github_mock.profile.assert_not_called()
        github_mock.repositories.assert_not_called()

    @patch("app.github")
    def test_poojitha_snapshot_is_used_when_refresh_hits_rate_limit(
        self, github_mock
    ):
        github_mock.profile.side_effect = GitHubError(
            "GitHub public API rate limit reached", 403
        )

        response = self.client.post(
            "/api/profile",
            json={
                "query": "Poojitha-30-g",
                "refresh": True
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["source"], "snapshot")
        self.assertEqual(
            response.json["profile"]["login"], "Poojitha-30-g"
        )
        self.assertEqual(response.json["repositories_shown"], 6)

    @patch("app.github")
    def test_profile_loads_only_six_repositories_and_does_not_analyse_them(
        self, github_mock
    ):
        github_mock.profile.return_value = {
            "login": "student",
            "name": "Student"
        }

        github_mock.repositories.return_value = [
            {
                "name": f"project-{index}",
                "full_name": f"student/project-{index}",
                "updated_at": "2026-12-28T00:00:00Z"
            }
            for index in range(12)
        ]

        response = self.client.post(
            "/api/profile",
            json={"query": "student"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json["repositories"]), 6)

        github_mock.repository.assert_not_called()
        github_mock.readme.assert_not_called()
        github_mock.tree.assert_not_called()
        github_mock.commits.assert_not_called()

    def test_demo_comparison_does_not_call_github(self):
        with patch("app.github") as github_mock:
            response = self.client.post(
                "/api/compare",
                json={
                    "repositories": [
                        "octocat/Hello-World",
                        "octocat/Spoon-Knife"
                    ]
                }
            )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(len(response.json["repositories"]), 2)

            github_mock.repository.assert_not_called()

    @patch("app.github")
    def test_detail_stops_uncached_calls_after_rate_limit(
        self, github_mock
    ):
        github_mock.repository.return_value = {
            "name": "rate-limit-case",
            "full_name": "test-owner/rate-limit-case",
            "default_branch": "main",
            "homepage": "",
            "html_url": (
                "https://github.com/test-owner/rate-limit-case"
            )
        }

        github_mock.readme.side_effect = GitHubError(
            "GitHub public API rate limit reached", 403
        )

        result = detailed_report(
            "test-owner",
            "rate-limit-case"
        )

        github_mock.tree.assert_not_called()
        github_mock.commits.assert_not_called()

        self.assertTrue(result["report"]["partial"])
        self.assertGreater(
            result["report"]["unavailable_count"], 0
        )

        self.assertTrue(
            all(
                check["status"] == "unavailable"
                for check in result["report"]["checks"]
                if check["key"].startswith("readme")
            )
        )

    def test_invalid_profile_input_is_clear(self):
        response = self.client.post(
            "/api/profile",
            json={"query": "https://gitlab.com/user"}
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json)

    def test_compare_requires_two_repositories(self):
        response = self.client.post(
            "/api/compare",
            json={"repositories": ["octocat/hello"]}
        )

        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
