import json
import unittest
from pathlib import Path
from unittest.mock import patch

from app import app, cache, detailed_report, demo_report, demo_data, get_profile
from repoproof.github_client import GitHubError


class LiveDemoRegressionTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_snapshot_contains_exact_six_current_repositories(self):
        path = Path(__file__).resolve().parents[1] / "data" / "poojitha_profile_snapshot.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        names = [repo["name"] for repo in data["repositories"]]
        self.assertEqual(names, [
            "RepoProof", "NoticeMitra", "PlantDesk-Steel-Plant-Management",
            "DSA-CPP", "research-paper-semantic-search", "DSA-Algorithm-Analyzer"
        ])
        serialized = json.dumps(data)
        self.assertNotIn("PlantDesk-AI-Plant-Care-Assistant", serialized)
        self.assertNotIn("research-paper-credibility-analyser", serialized)
        repo = data["repositories"][0]
        self.assertEqual(repo["homepage"], "https://repoproof.onrender.com")
        self.assertTrue(repo["description"])

    def test_snapshot_profile_has_no_required_token(self):
        with patch("app.github") as client:
            result = get_profile("Poojitha-30-g")
        self.assertEqual(result["source"], "snapshot")
        self.assertEqual(len(result["repositories"]), 6)
        self.assertFalse(client.profile.called)

    def test_demo_detail_and_compare_use_identical_sample_values(self):
        samples = {item["full_name"]: item for item in demo_data()["repositories"]}
        for full_name, sample in samples.items():
            opened = demo_report(sample)
            self.assertEqual(opened["repository"]["stargazers_count"], sample["stargazers_count"])
            self.assertEqual(opened["repository"]["forks_count"], sample["forks_count"])
        response = self.client.post("/api/compare", json={
            "repositories": list(samples.keys())[:2]
        })
        self.assertEqual(response.status_code, 200)
        for item in response.json["repositories"]:
            sample = samples[item["repository"]["full_name"]]
            self.assertEqual(item["repository"]["stargazers_count"], sample["stargazers_count"])
            self.assertEqual(item["repository"]["forks_count"], sample["forks_count"])

    def test_repository_refresh_bypasses_fresh_cache(self):
        cached_repo = {"name":"RepoProof","full_name":"Poojitha-30-g/RepoProof",
                       "description":"OLD","homepage":"","default_branch":"main"}
        live_repo = {"name":"RepoProof","full_name":"Poojitha-30-g/RepoProof",
                     "description":"NEW","homepage":"https://repoproof.onrender.com",
                     "default_branch":"main","stargazers_count":0,"forks_count":0}
        with patch("app.cache.get", return_value={"data":cached_repo,"age_seconds":10}), \
             patch("app.cache.set"), \
             patch("app.github.repository", return_value=live_repo) as repo_call, \
             patch("app.github.readme", return_value="# RepoProof\n\n## Live Demo\nhttps://repoproof.onrender.com"), \
             patch("app.github.tree", return_value={"tree":[{"path":"README.md"},{"path":"render.yaml"}]}), \
             patch("app.github.commits", return_value=[]):
            result = detailed_report("Poojitha-30-g", "RepoProof", force_refresh=True)
        repo_call.assert_called_once()
        self.assertEqual(result["repository"]["description"], "NEW")
        self.assertEqual(result["repository"]["homepage"], "https://repoproof.onrender.com")

    def test_health_reports_optional_token_and_offline_assets(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json["token_required"])
        self.assertTrue(response.json["bundled_demo_available"])
        self.assertTrue(response.json["bundled_profile_snapshot_available"])

    def test_demo_route_does_not_require_github(self):
        with patch("app.github") as client:
            response = self.client.get("/api/demo")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["source"], "demo")
        client.profile.assert_not_called()
        client.repositories.assert_not_called()


if __name__ == "__main__":
    unittest.main()
