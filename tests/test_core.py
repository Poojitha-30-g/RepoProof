import tempfile
import unittest
from pathlib import Path
from repoproof.repository import parse_repository_input
from repoproof.analyzer import analyse_repository
from repoproof.cache import ReportCache


class RepositoryParsingTests(unittest.TestCase):
    def test_username(self):
        self.assertEqual(parse_repository_input("octocat"), ("octocat", None))

    def test_profile_url(self):
        self.assertEqual(parse_repository_input("https://github.com/octocat"), ("octocat", None))

    def test_repository_url_with_git_suffix(self):
        self.assertEqual(parse_repository_input("https://github.com/octocat/Hello-World.git"), ("octocat", "Hello-World"))

    def test_owner_repo_pair(self):
        self.assertEqual(parse_repository_input("octocat/Hello-World"), ("octocat", "Hello-World"))

    def test_rejects_other_host(self):
        with self.assertRaises(ValueError):
            parse_repository_input("https://gitlab.com/octocat/project")

    def test_rejects_empty(self):
        with self.assertRaises(ValueError):
            parse_repository_input(" ")


class AnalyzerTests(unittest.TestCase):
    def complete_evidence(self):
        repo = {"homepage": "https://example.com"}
        readme = "# Project\n## Overview\n## Features\n## Screenshots\n## Setup\n## Tech Stack\n## Live Demo"
        tree = [{"path": path} for path in ["README.md", "Dockerfile", "tests/test_app.py",
                ".github/workflows/tests.yml", ".gitignore", ".env.example", "LICENSE"]]
        commits = [{"commit": {"author": {"date": "2026-12-28T12:00:00Z"}}}]
        return repo, readme, tree, commits

    def test_complete_evidence_can_reach_100(self):
        result = analyse_repository(*self.complete_evidence())
        self.assertEqual(result["score"], 100)
        self.assertEqual(result["coverage_percent"], 100)
        self.assertFalse(result["partial"])

    def test_unavailable_checks_are_not_scored_as_zero(self):
        result = analyse_repository({}, None, None, None,
                                    repo_available=False, readme_available=False,
                                    tree_available=False, commits_available=False)
        self.assertIsNone(result["score"])
        self.assertEqual(result["available_points"], 0)
        self.assertEqual(result["unavailable_count"], len(result["checks"]))
        self.assertTrue(all(item["status"] == "unavailable" for item in result["checks"]))

    def test_partial_report_uses_only_available_evidence(self):
        result = analyse_repository({}, "# Project\n## Features", None, None,
                                    repo_available=True, readme_available=True,
                                    tree_available=False, commits_available=False)
        self.assertTrue(result["partial"])
        self.assertLess(result["coverage_percent"], 100)
        self.assertGreater(result["score"], 0)
        self.assertTrue(any(item["status"] == "unavailable" for item in result["checks"]))
        self.assertIn("Partial report", result["score_note"])

    def test_missing_evidence_is_a_real_zero_not_unavailable(self):
        result = analyse_repository({}, "", [], [], True, True, True, True)
        readme = next(item for item in result["checks"] if item["key"] == "readme")
        self.assertEqual(readme["status"], "missing")
        self.assertEqual(readme["points"], 0)

    def test_noticemitra_public_evidence_is_scored_only_when_checks_pass(self):
        # Evidence checked against the public NoticeMitra repository on 29 Dec 2026:
        # README and its About the Project overview, live demo, screenshots,
        # Render config, test files, CI, LICENSE, .gitignore, .env.example and
        # recent commits were present. This snapshot legitimately passes all checks.
        repo = {"homepage": "https://noticemitra.onrender.com"}
        readme = "# NoticeMitra — Campus Notice Intelligence\n\nIntro text.\n## Live Demo\nhttps://noticemitra.onrender.com\n## Screenshots\n## Features\n## Technology Stack\n## Setup\n## About the Project"
        tree = [{"path": path} for path in ["README.md", "render.yaml", "tests/test_analyzer.py",
                ".github/workflows/tests.yml", "LICENSE", ".gitignore", ".env.example",
                "screenshots/dashboard.png", "screenshots/analysis-result.png"]]
        commits = [{"commit": {"author": {"date": "2026-12-29T08:14:07Z"}}}]
        result = analyse_repository(repo, readme, tree, commits)
        self.assertEqual(result["score"], 100)
        self.assertEqual(result["needs_attention"], 0)
        self.assertEqual(result["unavailable_count"], 0)

        # Removing a real requirement drops the score; it is not hard-coded.
        tree = [item for item in tree if item["path"] != ".env.example"]
        incomplete = analyse_repository(repo, readme, tree, commits)
        self.assertEqual(incomplete["score"], 95)
        self.assertEqual(incomplete["needs_attention"], 1)

    def test_missing_items_include_actionable_fixes(self):
        result = analyse_repository({}, "", [], [])
        missing = [item for item in result["checks"] if item["status"] == "missing"]
        self.assertTrue(missing)
        self.assertTrue(all(item["fix"] for item in missing))


class CacheTests(unittest.TestCase):
    def test_stores_and_reads_json(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = ReportCache(str(Path(folder) / "cache.db"), ttl_hours=1)
            cache.set("profile:test", {"login": "test"})
            self.assertEqual(cache.get("profile:test")["data"]["login"], "test")

    def test_cache_can_store_different_expiry_times(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = ReportCache(str(Path(folder) / "cache.db"))
            cache.set("readme:test", {"text": "readme"}, ttl_seconds=86400)
            self.assertEqual(cache.get("readme:test")["data"]["text"], "readme")

    def test_unknown_key_returns_none(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = ReportCache(str(Path(folder) / "cache.db"))
            self.assertIsNone(cache.get("missing"))


if __name__ == "__main__":
    unittest.main()
