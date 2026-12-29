"""Transparent scoring. Unavailable evidence is excluded, never treated as a failure."""
from datetime import datetime, timezone

README_SECTIONS = {
    "overview": ["overview", "about", "introduction"],
    "features": ["features"],
    "screenshots": ["screenshots", "demo screenshots", "preview"],
    "setup": ["installation", "setup", "getting started", "how to run"],
    "tech_stack": ["tech stack", "technologies", "built with", "technology stack"],
    "live_demo": ["live demo", "demo", "live link", "deployment"],
}
DEPLOY_FILES = {"dockerfile", "render.yaml", "vercel.json", "netlify.toml", "procfile", "fly.toml", "railway.json", "streamlit/config.toml"}


def _headings(text):
    return [line.lstrip("#").strip().lower() for line in (text or "").splitlines() if line.lstrip().startswith("#")]


def _check(key, label, points, status, detail, fix=""):
    return {"key": key, "label": label, "status": status,
            "passed": status == "passed", "points": points if status == "passed" else 0,
            "max_points": points, "detail": detail, "fix": fix if status == "missing" else ""}


def analyse_repository(repo=None, readme=None, tree=None, commits=None,
                       repo_available=True, readme_available=True,
                       tree_available=True, commits_available=True):
    """Score only checks for which GitHub supplied enough evidence."""
    repo = repo or {}
    tree = tree or []
    commits = commits or []
    paths = {str(item.get("path", item.get("name", ""))).lower() for item in tree}
    root_names = {path.split("/")[0] for path in paths}
    headings = _headings(readme or "")
    checks = []

    if not repo_available:
        checks.append(_check("repository", "Repository metadata", 5, "unavailable",
                             "Not checked: repository details could not be fetched."))
    else:
        checks.append(_check("repository", "Repository metadata", 5, "passed",
                             "Public repository metadata was fetched."))

    def evidence_check(key, label, points, available, passed, success, missing, fix):
        status = "unavailable" if not available else ("passed" if passed else "missing")
        detail = "Not checked / rate limited. This item does not reduce the score." if not available else (success if passed else missing)
        checks.append(_check(key, label, points, status, detail, fix))

    evidence_check("readme", "README is present", 10, readme_available,
                   bool((readme or "").strip()), "README content was fetched.", "README is missing or empty.",
                   "Add a README.md explaining the project and how to run it.")
    labels = {"overview": "Project overview", "features": "Features section", "screenshots": "Screenshots or preview",
              "setup": "Setup instructions", "tech_stack": "Technology stack", "live_demo": "Live demo section"}
    for key, aliases in README_SECTIONS.items():
        found = any(any(alias in heading for alias in aliases) for heading in headings)
        evidence_check("readme_" + key, labels[key], 5, readme_available, found,
                       "Section found in README headings.", "This section is not clearly present in README headings.",
                       f"Add a '{labels[key]}' section to README.md.")

    # A public demo link in the README is valid evidence too; it need not be
    # duplicated in GitHub's optional homepage field.
    live_demo_heading = next((index for index, heading in enumerate(headings)
                              if any(alias in heading for alias in README_SECTIONS["live_demo"])), None)
    readme_lines = (readme or "").splitlines()
    readme_demo_url = False
    if live_demo_heading is not None:
        heading_line = next((i for i, line in enumerate(readme_lines) if line.lstrip().startswith("#") and
                             readme_lines[i].lstrip("#").strip().lower() == headings[live_demo_heading]), None)
        if heading_line is not None:
            section_lines = []
            for line in readme_lines[heading_line + 1:]:
                if line.lstrip().startswith("#"):
                    break
                section_lines.append(line)
            readme_demo_url = any("http://" in line or "https://" in line for line in section_lines)
    homepage = bool(repo.get("homepage")) or readme_demo_url
    evidence_check("homepage", "Live demo URL", 10, repo_available or readme_available, homepage,
                   "A public demo URL was found in repository metadata or the README.", "No public demo URL was found.",
                   "Deploy the project and add its public URL to the README or GitHub homepage field.")

    deploy = any(path in DEPLOY_FILES or path.rsplit("/", 1)[-1] in DEPLOY_FILES for path in paths)
    evidence_check("deployment", "Deployment configuration", 10, tree_available, deploy,
                   "A recognised deployment configuration file was found.", "No recognised deployment file was found.",
                   "Add a deployment file such as render.yaml, Dockerfile or vercel.json.")
    tests = any(path == "tests" or path.startswith("tests/") or path == "test" or path.startswith("test/") or
                ("test" in path.rsplit("/", 1)[-1] and path.endswith((".py", ".js", ".ts"))) for path in paths)
    evidence_check("tests", "Automated tests", 10, tree_available, tests,
                   "A tests folder or test file was found.", "No tests folder or obvious test file was found.",
                   "Add a tests/ folder with automated tests for important logic.")
    ci = any(path.startswith(".github/workflows/") for path in paths)
    evidence_check("ci", "Continuous integration", 5, tree_available, ci,
                   "A GitHub Actions workflow was found.", "No GitHub Actions workflow was found.",
                   "Add a GitHub Actions workflow to run tests on each push.")
    licence = any(path.rsplit("/", 1)[-1].startswith(("license", "licence")) for path in paths)
    evidence_check("license", "Open-source licence", 5, tree_available, licence,
                   "A licence file was found.", "No licence file was found.",
                   "Add a LICENSE file and choose a suitable licence.")
    gitignore = any(path.rsplit("/", 1)[-1] == ".gitignore" for path in paths)
    evidence_check("gitignore", "Git ignore rules", 5, tree_available, gitignore,
                   "A .gitignore file was found.", "No .gitignore file was found.",
                   "Add a .gitignore for virtual environments, secrets and generated files.")
    env_example = any(path.rsplit("/", 1)[-1] in {".env.example", ".env.sample"} for path in paths)
    evidence_check("env_example", "Environment example", 5, tree_available, env_example,
                   "An environment-variable example was found.", "No .env.example file was found.",
                   "Add .env.example with variable names only; never include real secrets.")

    recent = 0
    for commit in commits:
        date = commit.get("commit", {}).get("author", {}).get("date") or commit.get("commit", {}).get("committer", {}).get("date")
        if date:
            try:
                parsed = datetime.fromisoformat(date.replace("Z", "+00:00"))
                if 0 <= (datetime.now(timezone.utc) - parsed).days <= 30:
                    recent += 1
            except (ValueError, TypeError):
                continue
    evidence_check("activity", "Recent maintenance", 5, commits_available, recent > 0,
                   f"{recent} commit(s) in the last 30 days.", "No commits were found in the last 30 days.",
                   "Make a meaningful improvement and commit it when the project needs one.")

    earned = sum(item["points"] for item in checks if item["status"] != "unavailable")
    available = sum(item["max_points"] for item in checks if item["status"] != "unavailable")
    total = sum(item["max_points"] for item in checks)
    unavailable = sum(item["status"] == "unavailable" for item in checks)
    passed = sum(item["status"] == "passed" for item in checks)
    missing = sum(item["status"] == "missing" for item in checks)
    score = round(earned / available * 100) if available else None
    coverage = round(available / total * 100) if total else 0
    grade = ("Strong" if score >= 80 else "Good" if score >= 65 else "In Progress" if score >= 45 else "Needs Work") if score is not None else "Not enough data"
    return {
        "score": score, "score_out_of": 100, "earned_points": earned,
        "available_points": available, "total_points": total,
        "coverage_percent": coverage, "partial": unavailable > 0,
        "checks": checks, "passed_count": passed, "needs_attention": missing,
        "unavailable_count": unavailable, "recent_commits": recent,
        "grade": grade,
        "score_note": (f"Partial report: {coverage}% of weighted checks could be verified. Unavailable checks are excluded, not scored as zero."
                       if unavailable else "Complete report: all weighted checks were available. This checklist is not a judgement of project quality."),
    }


def commit_activity(commits):
    counts = {}
    for commit in commits:
        date = commit.get("commit", {}).get("author", {}).get("date") or commit.get("commit", {}).get("committer", {}).get("date")
        if not date:
            continue
        try:
            month = datetime.fromisoformat(date.replace("Z", "+00:00")).strftime("%Y-%m")
        except ValueError:
            continue
        counts[month] = counts.get(month, 0) + 1
    pairs = sorted(counts.items())[-12:]
    return {"labels": [datetime.strptime(month, "%Y-%m").strftime("%b %y") for month, _ in pairs],
            "values": [count for _, count in pairs]}
