import unittest
from repoproof.repository import parse_repository_input
from repoproof.analyzer import analyse_repository


class RepositoryInputTests(unittest.TestCase):
    def test_username(self):
        self.assertEqual(parse_repository_input("octocat"), ("octocat", None))

    def test_owner_repo(self):
        self.assertEqual(parse_repository_input("octocat/Hello-World"), ("octocat", "Hello-World"))

    def test_github_url(self):
        self.assertEqual(
            parse_repository_input("https://github.com/octocat/Hello-World.git"),
            ("octocat", "Hello-World")
        )

    def test_rejects_other_hosts(self):
        with self.assertRaises(ValueError):
            parse_repository_input("https://example.com/a/b")

    def test_rejects_empty(self):
        with self.assertRaises(ValueError):
            parse_repository_input("")


class ScoringTests(unittest.TestCase):
    def test_empty_repository_gets_zero(self):
        report = analyse_repository({}, "", [], [], [])
        self.assertEqual(report["score"], 0)
        self.assertEqual(report["checks_passed"], 0)
        self.assertEqual(len(report["fixes"]), 10)

    def test_complete_repository_gets_full_score(self):
        repo = {
            "homepage": "https://example.com",
            "license": {"spdx_id": "MIT"},
            "pushed_at": "2099-01-01T00:00:00Z"
        }
        readme = """
        # Project
        ## Overview
        ## Features
        ## Screenshots
        ## Setup
        ## Tech Stack
        ## Live Demo
        """
        root = [
            {"name": "Dockerfile"}, {"name": "tests"}, {"name": ".github"},
            {"name": ".gitignore"}, {"name": ".env.example"}
        ]
        workflows = [{"name": "Tests"}]
        report = analyse_repository(repo, readme, root, workflows, [{"sha": "abc"}])
        self.assertEqual(report["score"], 100)
        self.assertEqual(report["checks_passed"], 10)
        self.assertEqual(report["fixes"], [])

    def test_missing_demo_is_explained(self):
        report = analyse_repository({}, "# Sample\n## Overview", [], [], [])
        demo_check = next(item for item in report["checks"] if item["key"] == "live_demo")
        self.assertFalse(demo_check["passed"])
        self.assertIn("deployed URL", demo_check["advice"])


if __name__ == "__main__":
    unittest.main()
