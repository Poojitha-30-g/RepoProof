"""
RepoProof repository analysis engine.

This module evaluates visible GitHub project-readiness signals.
It uses transparent, rule-based checks and does not judge actual
source-code quality or execute repository code.
"""

import re
import textwrap
from datetime import datetime, timezone


# ---------------------------------------------------------
# README SECTION DETECTION
# ---------------------------------------------------------

README_SECTIONS = {
    "overview": [
        "overview",
        "about",
        "introduction",
        "project overview",
        "project",
        "what is this project"
    ],
    "features": [
        "features",
        "key features",
        "main features",
        "functionality"
    ],
    "screenshots": [
        "screenshot",
        "screenshots",
        "demo",
        "gallery",
        "preview"
    ],
    "setup": [
        "installation",
        "setup",
        "getting started",
        "run locally",
        "local development",
        "how to run"
    ],
    "tech_stack": [
        "tech stack",
        "technologies",
        "technology stack",
        "built with",
        "tools and technologies"
    ],
    "live_demo": [
        "live demo",
        "live site",
        "deployment",
        "demo link",
        "deployed application"
    ]
}


def extract_markdown_headings(readme):
    """
    Extract actual Markdown headings.

    Examples:
        # Overview
        ## Features
        ### Installation

    Ordinary sentences containing words such as 'features'
    are not treated as headings.
    """

    headings = []

    for line in textwrap.dedent(readme or "").splitlines():

        match = re.match(
            r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$",
            line
        )

        if match:

            heading = match.group(1).strip().lower()

            heading = re.sub(
                r"\[([^\]]+)\]\([^)]+\)",
                r"\1",
                heading
            )

            heading = re.sub(r"[`*_~]", "", heading)

            headings.append(heading.strip())

    return headings


def detect_readme_sections(readme):
    """
    Match extracted headings against the six expected categories.
    """

    headings = extract_markdown_headings(readme)

    found = []

    for section, aliases in README_SECTIONS.items():

        matched = any(
            heading == alias
            or heading.startswith(alias + " ")
            or heading.startswith(alias + ":")
            for heading in headings
            for alias in aliases
        )

        if matched:
            found.append(section)

    return found


# ---------------------------------------------------------
# ROOT FILE HELPERS
# ---------------------------------------------------------

def get_root_names(root_contents):
    """
    Return normalised names of files and directories in the
    repository root.
    """

    names = set()

    for item in root_contents or []:

        name = item.get("name", "")

        if isinstance(name, str) and name:
            names.add(name.casefold())

    return names


def has_test_files(root_contents):
    """
    Detect common test files or a tests/test directory.

    GitHub root-content data does not include the contents of
    nested directories, so a tests directory is treated as
    evidence that a test structure exists, not proof that
    the tests are comprehensive or passing.
    """

    for item in root_contents or []:

        name = item.get("name", "").casefold()
        item_type = item.get("type", "")

        if name in {"tests", "test"}:
            return True

        if item_type == "file":

            if (
                name.startswith("test_")
                or name.endswith("_test.py")
                or name.endswith(".test.js")
                or name.endswith(".test.jsx")
                or name.endswith(".test.ts")
                or name.endswith(".test.tsx")
                or name.endswith(".spec.js")
                or name.endswith(".spec.ts")
            ):
                return True

    return False


def has_deployment_configuration(names):
    """
    Recognise common deployment configuration files.
    """

    deployment_files = {
        "dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        "render.yaml",
        "vercel.json",
        "netlify.toml",
        "fly.toml",
        "railway.json",
        "railway.toml",
        " Procfile".strip(),
        "wrangler.toml",
        "amplify.yml",
        "app.yaml"
    }

    if names & deployment_files:
        return True

    if any(name.startswith(".streamlit") for name in names):
        return True

    return False


def has_licence(repo, names):
    """
    Check GitHub licence metadata and common licence filenames.
    """

    if repo.get("license"):
        return True

    licence_names = {
        "license",
        "license.md",
        "license.txt",
        "licence",
        "licence.md",
        "licence.txt",
        "copying",
        "copying.md"
    }

    return bool(names & licence_names)


# ---------------------------------------------------------
# ACTIVITY DETECTION
# ---------------------------------------------------------

def has_recent_activity(repo):
    """
    Determine whether the repository was updated within 90 days.

    A small seven-day allowance handles minor clock differences.
    """

    updated = (
        repo.get("pushed_at")
        or repo.get("updated_at")
    )

    if not updated:
        return False

    try:

        date = datetime.fromisoformat(
            updated.replace("Z", "+00:00")
        )

        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)

        age_days = (
            datetime.now(timezone.utc) - date
        ).total_seconds() / 86400

        return age_days <= 90

    except (ValueError, TypeError, AttributeError):
        return False


# ---------------------------------------------------------
# MAIN ANALYSIS ENGINE
# ---------------------------------------------------------

def analyse_repository(repo, readme, root_contents, workflows, commits):
    """
    Score visible project-readiness signals.

    Maximum score: 100

    Categories:
        README:              40
        Live demo:           10
        Deployment:          10
        Tests:               10
        CI:                  10
        Licence:               5
        Gitignore:             5
        Environment example:   5
        Recent activity:       5

    The function returns the same data structure expected by app.py.
    """

    repo = repo or {}
    readme = readme or ""
    root_contents = root_contents or []
    commits = commits or []

    names = get_root_names(root_contents)

    checks = []


    # -----------------------------------------------------
    # COMMON CHECK CREATOR
    # -----------------------------------------------------

    def add(
        key,
        label,
        points,
        maximum,
        passed,
        success,
        advice,
        earned_points=None
    ):

        actual_points = (
            points if passed else 0
        )

        # Allows genuine partial credit for README sections.
        if earned_points is not None:
            actual_points = earned_points

        checks.append({

            "key": key,

            "label": label,

            "points": actual_points,

            "maximum": maximum,

            "passed": bool(passed),

            "reason": success if passed else advice,

            "advice": "" if passed else advice

        })


    # -----------------------------------------------------
    # 1. README EXISTS — 20 POINTS
    # -----------------------------------------------------

    has_readme = bool(readme.strip())

    add(
        "readme",
        "README",
        20,
        20,
        has_readme,
        "A README file is available.",
        "Add a README.md that explains what the project does."
    )


    # -----------------------------------------------------
    # 2. README SECTIONS — 20 POINTS
    # -----------------------------------------------------

    section_hits = detect_readme_sections(readme)

    total_sections = len(README_SECTIONS)

    section_points = round(
        20 * len(section_hits) / total_sections
    )

    missing_sections = [

        section.replace("_", " ")

        for section in README_SECTIONS

        if section not in section_hits

    ]

    sections_passed = len(section_hits) >= 5

    section_success = (
        f"README contains {len(section_hits)} "
        f"of {total_sections} useful Markdown sections."
    )

    section_advice = (
        "Improve the README by adding these Markdown sections: "
        + ", ".join(missing_sections)
        + "."
    )

    add(
        "readme_sections",
        "README sections",
        section_points,
        20,
        sections_passed,
        section_success,
        section_advice,
        earned_points=section_points
    )


    # -----------------------------------------------------
    # 3. LIVE DEMO — 10 POINTS
    # -----------------------------------------------------

    homepage = (
        repo.get("homepage") or ""
    ).strip()

    valid_homepage = homepage.startswith(
        ("https://", "http://")
    )

    add(
        "live_demo",
        "Live demo URL",
        10,
        10,
        valid_homepage,
        f"Repository homepage is configured: {homepage}",
        "Add a deployed URL for your application to the GitHub repository About section."
    )


    # -----------------------------------------------------
    # 4. DEPLOYMENT CONFIGURATION — 10 POINTS
    # -----------------------------------------------------

    deployment_found = has_deployment_configuration(names)

    add(
        "deployment",
        "Deployment configuration",
        10,
        10,
        deployment_found,
        "A recognised deployment configuration file is present.",
        "Add a deployment configuration such as Dockerfile, render.yaml, vercel.json or netlify.toml."
    )


    # -----------------------------------------------------
    # 5. AUTOMATED TESTS — 10 POINTS
    # -----------------------------------------------------

    tests_found = has_test_files(root_contents)

    add(
        "tests",
        "Automated tests",
        10,
        10,
        tests_found,
        "A test directory or recognisable test file is present.",
        "Add automated tests for important project behaviour. A test folder alone does not prove that tests pass."
    )


    # -----------------------------------------------------
    # 6. CONTINUOUS INTEGRATION — 10 POINTS
    # -----------------------------------------------------

    ci_found = bool(workflows)

    add(
        "ci",
        "CI workflow",
        10,
        10,
        ci_found,
        "GitHub Actions workflow configuration was returned by GitHub.",
        "Add a GitHub Actions workflow to run automated checks when code is pushed."
    )


    # -----------------------------------------------------
    # 7. LICENCE — 5 POINTS
    # -----------------------------------------------------

    licence_found = has_licence(repo, names)

    add(
        "license",
        "Licence",
        5,
        5,
        licence_found,
        "A repository licence is detected.",
        "Add a licence file so others know how your code may be used."
    )


    # -----------------------------------------------------
    # 8. GITIGNORE — 5 POINTS
    # -----------------------------------------------------

    gitignore_found = ".gitignore" in names

    add(
        "gitignore",
        ".gitignore",
        5,
        5,
        gitignore_found,
        ".gitignore is present.",
        "Add a .gitignore file for virtual environments, secrets and generated files."
    )


    # -----------------------------------------------------
    # 9. ENVIRONMENT EXAMPLE — 5 POINTS
    # -----------------------------------------------------

    env_example_found = ".env.example" in names

    add(
        "env_example",
        ".env.example",
        5,
        5,
        env_example_found,
        "An example environment file is present.",
        "Add .env.example with placeholder variable names. Never include real secrets."
    )


    # -----------------------------------------------------
    # 10. RECENT MAINTENANCE — 5 POINTS
    # -----------------------------------------------------

    recent = has_recent_activity(repo)

    add(
        "activity",
        "Recent maintenance",
        5,
        5,
        recent,
        "Repository has activity within the last 90 days.",
        "Review the project and make a meaningful maintenance commit if it is still active."
    )


    # -----------------------------------------------------
    # FINAL SCORE
    # -----------------------------------------------------

    score = sum(
        item["points"] for item in checks
    )

    passed = sum(
        1 for item in checks if item["passed"]
    )

    maximum_score = sum(
        item["maximum"] for item in checks
    )

    return {

        "score": score,

        "checks_passed": passed,

        "checks_total": len(checks),

        "checks": checks,

        "fixes": [
            item["advice"]
            for item in checks
            if not item["passed"]
        ],

        "commit_count": len(commits),

    }
