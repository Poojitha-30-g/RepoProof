import os

from flask import Flask, jsonify, render_template, request

from repoproof.github_client import GitHubClient, GitHubAPIError
from repoproof.repository import parse_repository_input
from repoproof.analyzer import analyse_repository
from repoproof.cache import ReportCache


app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

cache = ReportCache(os.getenv("REPOPROOF_DB", "data/reports.db"))
github = GitHubClient(token=os.getenv("GITHUB_TOKEN"))


@app.route("/")
def dashboard():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "RepoProof"
    })


@app.post("/api/analyse")
def analyse():
    payload = request.get_json(silent=True) or {}

    raw_input = (payload.get("target") or "").strip()
    force_refresh = bool(payload.get("force_refresh", False))

    if not raw_input:
        return jsonify({
            "error": "Enter a GitHub username or public repository URL."
        }), 400

    try:
        owner, repo_name = parse_repository_input(raw_input)

        # Analyse one repository.
        if repo_name:
            report = build_repo_report(
                owner,
                repo_name,
                force_refresh=force_refresh
            )

            return jsonify({
                "type": "repository",
                "report": report
            })

        # Analyse a user's public repositories.
        profile = github.get_user(owner)
        repositories = github.get_user_repositories(owner)

        summaries = []

        for repo in repositories[:8]:
            summaries.append(
                build_repo_report(
                    owner,
                    repo["name"],
                    repo_data=repo,
                    force_refresh=force_refresh
                )
            )

        average = (
            round(
                sum(item["score"] for item in summaries)
                / len(summaries)
            )
            if summaries else 0
        )

        return jsonify({
            "type": "profile",
            "profile": {
                "login": profile.get("login", owner),
                "name": profile.get("name"),
                "avatar_url": profile.get("avatar_url"),
                "html_url": profile.get("html_url"),
                "public_repos": profile.get(
                    "public_repos",
                    len(repositories)
                )
            },
            "repositories": summaries,
            "average_score": average,
            "cached": any(
                item.get("cached") for item in summaries
            )
        })

    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    except GitHubAPIError as exc:
        return jsonify({"error": str(exc)}), exc.status_code


@app.post("/api/demo")
def demo():
    owner = "octocat"

    try:
        profile = github.get_user(owner)
        repositories = github.get_user_repositories(owner)

        summaries = []

        for repo in repositories[:8]:
            summaries.append(
                build_repo_report(
                    owner,
                    repo["name"],
                    repo_data=repo
                )
            )

        average = (
            round(
                sum(item["score"] for item in summaries)
                / len(summaries)
            )
            if summaries else 0
        )

        return jsonify({
            "type": "profile",
            "profile": {
                "login": profile.get("login", owner),
                "name": profile.get("name"),
                "avatar_url": profile.get("avatar_url"),
                "html_url": profile.get("html_url"),
                "public_repos": profile.get(
                    "public_repos",
                    len(repositories)
                )
            },
            "repositories": summaries,
            "average_score": average,
            "cached": any(
                item.get("cached") for item in summaries
            ),
            "demo": True
        })

    except GitHubAPIError as exc:
        return jsonify({"error": str(exc)}), exc.status_code


@app.post("/api/compare")
def compare():
    payload = request.get_json(silent=True) or {}

    first = (payload.get("first") or "").strip()
    second = (payload.get("second") or "").strip()

    if not first or not second:
        return jsonify({
            "error": "Enter two repository URLs or owner/repository values."
        }), 400

    try:
        owner_a, repo_a = parse_repository_input(first)
        owner_b, repo_b = parse_repository_input(second)

        if not repo_a or not repo_b:
            raise ValueError(
                "Comparison needs two repositories, for example owner/project."
            )

        first_report = build_repo_report(owner_a, repo_a)
        second_report = build_repo_report(owner_b, repo_b)

        return jsonify({
            "repositories": [
                first_report,
                second_report
            ]
        })

    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    except GitHubAPIError as exc:
        return jsonify({"error": str(exc)}), exc.status_code


def build_repo_report(
    owner,
    name,
    repo_data=None,
    force_refresh=False
):
    """
    Build a repository readiness report.

    Normal analysis uses a valid cached report.
    Forced analysis fetches fresh GitHub information.
    """

    key = f"{owner.lower()}/{name.lower()}"

    # Check SQLite cache unless fresh analysis was requested.
    if not force_refresh:
        cached_report = cache.get(key)

        if cached_report:
            cached_report["cached"] = True
            return cached_report

    # Fetch the latest repository information.
    repo = repo_data or github.get_repository(owner, name)

    readme = github.get_readme(owner, name)

    commits = github.get_recent_commits(
        owner,
        name,
        limit=30
    )

    contents = github.get_root_contents(owner, name)

    workflows = github.get_workflows(owner, name)

    # Calculate the readiness score.
    report = analyse_repository(
        repo,
        readme,
        contents,
        workflows,
        commits
    )

    # Add repository information to the report.
    report["cached"] = False
    report["owner"] = owner
    report["name"] = name

    report["full_name"] = repo.get(
        "full_name",
        key
    )

    report["html_url"] = repo.get(
        "html_url",
        f"https://github.com/{key}"
    )

    report["description"] = (
        repo.get("description")
        or "No repository description added yet."
    )

    report["language"] = (
        repo.get("language")
        or "Not specified"
    )

    report["stars"] = repo.get(
        "stargazers_count",
        0
    )

    report["forks"] = repo.get(
        "forks_count",
        0
    )

    report["topics"] = repo.get(
        "topics",
        []
    )

    report["updated_at"] = repo.get(
        "updated_at"
    )

    report["default_branch"] = repo.get(
        "default_branch",
        "main"
    )

    report["commits"] = commits

    report["activity"] = make_activity(
        commits
    )

    report["license"] = (
        repo.get("license") or {}
    ).get(
        "spdx_id",
        "Not detected"
    )

    # Save the new report, replacing any older cached version.
    cache.set(key, report)

    return report


def make_activity(commits):
    from collections import Counter

    counts = Counter()

    for item in commits:
        date = (
            item.get("commit", {})
            .get("author", {})
            .get("date", "")
        )[:10]

        if date:
            counts[date[:7]] += 1

    return [
        {
            "month": month,
            "count": count
        }
        for month, count in sorted(counts.items())
    ]


@app.errorhandler(404)
def not_found(_error):
    if request.path.startswith("/api/"):
        return jsonify({
            "error": "That API route was not found."
        }), 404

    return render_template("index.html"), 404


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000)),
        debug=os.getenv("FLASK_DEBUG") == "1"
    )
