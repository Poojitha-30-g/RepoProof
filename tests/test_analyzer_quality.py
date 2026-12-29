import unittest

from repoproof.analyzer import analyse_repository


def get_check(report, key):
    return next(
        check for check in report["checks"]
        if check["key"] == key
    )


class AnalyzerQualityTests(unittest.TestCase):

    def test_readme_requires_markdown_headings(self):
        readme = """
        This project has many features.
        The installation process is simple.
        Screenshots are available online.
        """

        report = analyse_repository({}, readme, [], [], [])

        check = get_check(report, "readme_sections")

        self.assertEqual(check["points"], 0)
        self.assertFalse(check["passed"])

    def test_readme_awards_partial_points(self):
        readme = """
        # Overview
        ## Features
        ## Installation
        """

        report = analyse_repository({}, readme, [], [], [])

        check = get_check(report, "readme_sections")

        self.assertEqual(check["points"], 10)
        self.assertFalse(check["passed"])

    def test_case_insensitive_environment_file(self):
        root = [
            {"name": ".ENV.EXAMPLE"}
        ]

        report = analyse_repository({}, "", root, [], [])

        check = get_check(report, "env_example")

        self.assertTrue(check["passed"])
        self.assertEqual(check["points"], 5)

    def test_license_filename_detection(self):
        root = [
            {"name": "LICENSE.md"}
        ]

        report = analyse_repository({}, "", root, [], [])

        check = get_check(report, "license")

        self.assertTrue(check["passed"])

    def test_test_file_detection(self):
        root = [
            {"name": "test_app.py", "type": "file"}
        ]

        report = analyse_repository({}, "", root, [], [])

        check = get_check(report, "tests")

        self.assertTrue(check["passed"])

    def test_test_directory_detection(self):
        root = [
            {"name": "tests", "type": "dir"}
        ]

        report = analyse_repository({}, "", root, [], [])

        check = get_check(report, "tests")

        self.assertTrue(check["passed"])

    def test_invalid_activity_date_does_not_crash(self):
        repo = {
            "pushed_at": "not-a-valid-date"
        }

        report = analyse_repository(repo, "", [], [], [])

        check = get_check(report, "activity")

        self.assertFalse(check["passed"])

    def test_workflow_detection(self):
        workflows = [
            {"name": "Python Tests"}
        ]

        report = analyse_repository({}, "", [], workflows, [])

        check = get_check(report, "ci")

        self.assertTrue(check["passed"])


if __name__ == "__main__":
    unittest.main()
