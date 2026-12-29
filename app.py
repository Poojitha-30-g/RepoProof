
"""Flask entry point for RepoProof."""

import json
import os
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from repoproof.analyzer import analyse_repository, commit_activity
from repoproof.cache import ReportCache
from repoproof.github_client import GitHubClient, GitHubError
from repoproof.repository import parse_repository_input


BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__)

cache = ReportCache(
    str(BASE_DIR / "data" / "reports.db"),
    float(os.getenv("CACHE_TTL_HOURS", "24"))
)

github = GitHubClient()


CACHE_TTLS = {
    "profile": 12 * 3600,
    "repos": 6 * 3600,
    "repo": 12 * 3600,
    "readme": 24 * 3600,
    "tree": 24 * 3600,
    "commits": 3 * 3600,
}


# ---------------------------------------------------------
# BUNDLED DATA
# ---------------------------------------------------------

def read_json(filename):
    path = BASE_DIR / "data" / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Required bundled data file is missing: {filename}"
        )

    return json.loads(path.read_text(encoding="utf-8"))


def demo_data():
    return read_json("demo_profile.json")


def poojitha_snapshot():
    return read_json("poojitha_profile_snapshot.json")


def snapshot_profile_payload():
    """
    Return Poojitha's bundled public GitHub profile.

    This function never contacts GitHub.
    """

    data = poojitha_snapshot()

    return {
        "profile": data["profile"],
        "repositories": data["repositories"][:6],
        "source": "snapshot",
        "snapshot_updated_at": data["snapshot_updated_at"],
        "cache_age": 0,
        "profile_partial": False,
        "repositories_shown": min(6, len(data["repositories"])),
        "repository_limit": 6,
        "snapshot_note": data.get("snapshot_note", ""),
    }


# ---------------------------------------------------------
# CACHE
# ---------------------------------------------------------

def fetch_cached(key, loader, ttl_seconds, allow_network=True):
    """
    Return:
        payload, source, cache_age

    Sources:
        live
        cache
        stale-cache
        unavailable
    """

    fresh = cache.get(key)

    if fresh:
        return (
            fresh["data"],
            "cache",
            fresh["age_seconds"]
        )

    if not allow_network:
        stale = cache.get(key, allow_expired=True)

        if stale:
            return (
                stale["data"],
                "stale-cache",
                stale["age_seconds"]
            )

        return None, "unavailable", 0

    try:
        payload = loader()

        cache.set(
            key,
            payload,
            ttl_seconds
        )

        return payload, "live", 0

    except GitHubError:
        stale = cache.get(key, allow_expired=True)

        if stale:
            return (
                stale["data"],
                "stale-cache",
                stale["age_seconds"]
            )

        raise


# ---------------------------------------------------------
# REPOSITORY SUMMARY
# ---------------------------------------------------------

def repo_summary(repo):
    fields = [
        "id",
        "name",
        "full_name",
        "description",
        "language",
        "stargazers_count",
        "forks_count",
        "topics",
        "updated_at",
        "html_url",
        "homepage",
        "default_branch",
    ]

    return {
        field: repo.get(field)
        for field in fields
    }


# ---------------------------------------------------------
# PROFILE LOADING
# ---------------------------------------------------------

def get_profile(username, refresh=False):
    """
    Load Poojitha's profile from the bundled snapshot by default.

    Explicit refresh bypasses SQLite cache and attempts GitHub.
    If refresh fails, return the bundled snapshot.
    """

    is_owner = username.lower() == "poojitha-30-g"

    # Normal requests always use the bundled snapshot.
    if is_owner and not refresh:
        return snapshot_profile_payload()

    try:
        if is_owner and refresh:
            # Explicit refresh bypasses existing SQLite cache.
            profile = github.profile(username)
            repositories = github.repositories(username)

            # Save successful live responses.
            cache.set(
                "profile:" + username.lower(),
                profile,
                CACHE_TTLS["profile"]
            )

            cache.set(
                "repos:" + username.lower(),
                repositories,
                CACHE_TTLS["repos"]
            )

            profile_source = "live"
            repos_source = "live"
            profile_age = 0
            repos_age = 0

        else:
            profile, profile_source, profile_age = fetch_cached(
                "profile:" + username.lower(),
                lambda: github.profile(username),
                CACHE_TTLS["profile"]
            )

            repositories, repos_source, repos_age = fetch_cached(
                "repos:" + username.lower(),
                lambda: github.repositories(username),
                CACHE_TTLS["repos"],
                allow_network=profile_source != "stale-cache"
            )

        repositories = [
            repo
            for repo in (repositories or [])
            if not repo.get("fork")
        ][:6]

        sources = {profile_source, repos_source}

        if "stale-cache" in sources:
            source = "stale-cache"
        elif sources == {"cache"}:
            source = "cache"
        else:
            source = "live"

        return {
            "profile": profile,
            "repositories": [
                repo_summary(repo)
                for repo in repositories
            ],
            "source": source,
            "cache_age": max(profile_age, repos_age),
            "profile_partial": repos_source == "unavailable",
            "repositories_shown": len(repositories),
            "repository_limit": 6,
        }

    except GitHubError:
        if is_owner:
            fallback = snapshot_profile_payload()
            fallback["refresh_unavailable"] = True
            return fallback

        raise

    except Exception:
        if is_owner:
            fallback = snapshot_profile_payload()
            fallback["refresh_unavailable"] = True
            return fallback

        raise


# ---------------------------------------------------------
# DETAIL ENDPOINT CACHE
# ---------------------------------------------------------

def _endpoint(
    key,
    loader,
    ttl,
    fallback,
    allow_network=True
):
    fresh = cache.get(key)

    if fresh:
        return (
            fresh["data"],
            True,
            "cache",
            fresh["age_seconds"],
            False
        )

    if allow_network:
        try:
            payload = loader()

            cache.set(key, payload, ttl)

            return (
                payload,
                True,
                "live",
                0,
                False
            )

        except GitHubError as exc:

            if exc.status_code == 404:
                raise

            stale = cache.get(
                key,
                allow_expired=True
            )

            if stale:
                return (
                    stale["data"],
                    True,
                    "stale-cache",
                    stale["age_seconds"],
                    True
                )

            return (
                fallback,
                False,
                "unavailable",
                0,
                True
            )

    stale = cache.get(
        key,
        allow_expired=True
    )

    if stale:
        return (
            stale["data"],
            True,
            "stale-cache",
            stale["age_seconds"],
            False
        )

    return (
        fallback,
        False,
        "unavailable",
        0,
        False
    )


# ---------------------------------------------------------
# DETAILED REPOSITORY ANALYSIS
# ---------------------------------------------------------

def detailed_report(owner, name):

    full_name = f"{owner}/{name}"

    repo_key = f"repo:{full_name.lower()}"

    repo, repo_ok, repo_source, repo_age, rate_limited = _endpoint(
        repo_key,
        lambda: github.repository(owner, name),
        CACHE_TTLS["repo"],
        {}
    )

    branch = (
        repo.get("default_branch") or "main"
    ) if repo_ok else "main"

    readme, readme_ok, readme_source, readme_age, hit_limit = _endpoint(
        f"readme:{full_name.lower()}",
        lambda: github.readme(owner, name),
        CACHE_TTLS["readme"],
        None,
        allow_network=not rate_limited
    )

    rate_limited = rate_limited or hit_limit

    tree_data, tree_ok, tree_source, tree_age, hit_limit = _endpoint(
        f"tree:{full_name.lower()}:{branch}",
        lambda: github.tree(owner, name, branch),
        CACHE_TTLS["tree"],
        None,
        allow_network=not rate_limited
    )

    rate_limited = rate_limited or hit_limit

    commits, commits_ok, commits_source, commits_age, hit_limit = _endpoint(
        f"commits:{full_name.lower()}",
        lambda: github.commits(owner, name),
        CACHE_TTLS["commits"],
        None,
        allow_network=not rate_limited
    )

    tree_items = (
        tree_data.get("tree", [])
        if isinstance(tree_data, dict)
        else []
    )

    report = analyse_repository(
        repo,
        readme,
        tree_items,
        commits,
        repo_available=repo_ok,
        readme_available=readme_ok,
        tree_available=tree_ok,
        commits_available=commits_ok,
    )

    sources = [
        repo_source,
        readme_source,
        tree_source,
        commits_source
    ]

    if "stale-cache" in sources:
        source = "stale-cache"
    elif all(item == "cache" for item in sources):
        source = "cache"
    elif "unavailable" in sources:
        source = "partial"
    else:
        source = "live"

    age = max(
        repo_age,
        readme_age,
        tree_age,
        commits_age
    )

    commit_list = (
        commits
        if isinstance(commits, list)
        else []
    )

    return {
        "repository": (
            repo_summary(repo)
            if repo
            else {
                "name": name,
                "full_name": full_name,
                "html_url": f"https://github.com/{full_name}",
            }
        ),

        "report": report,

        "activity": commit_activity(commit_list),

        "commits": [
            {
                "message": item.get(
                    "commit", {}
                ).get(
                    "message", "Commit"
                ).splitlines()[0],

                "date": item.get(
                    "commit", {}
                ).get(
                    "author", {}
                ).get("date"),

                "url": item.get("html_url"),
            }

            for item in commit_list[:8]
        ],

        "source": source,
        "cache_age": age,

        "api_status": {
            "repository": repo_source,
            "readme": readme_source,
            "tree": tree_source,
            "commits": commits_source,
        },
    }


# ---------------------------------------------------------
# OFFLINE DEMO REPORT
# ---------------------------------------------------------

def demo_report(repo):

    demo = repo.get("demo", {})

    tree_items = [
        {"path": path}
        for path in demo.get("files", [])
    ]

    report = analyse_repository(
        repo,
        demo.get("readme", ""),
        tree_items,
        demo.get("commits", [])
    )

    return {
        "repository": repo_summary(repo),
        "report": report,
        "activity": commit_activity(
            demo.get("commits", [])
        ),
        "commits": [],
        "source": "demo",
        "cache_age": 0,
    }


# ---------------------------------------------------------
# WEB ROUTES
# ---------------------------------------------------------

@app.get("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------
# HEALTH CHECK
# ---------------------------------------------------------

@app.get("/api/health")
def health():

    snapshot_exists = (
        BASE_DIR / "data" / "poojitha_profile_snapshot.json"
    ).exists()

    demo_exists = (
        BASE_DIR / "data" / "demo_profile.json"
    ).exists()

    return jsonify({
        "status": "ok",
        "token_configured": bool(github.token),
        "token_required": False,
        "default_repository_limit": 6,
        "bundled_demo_available": demo_exists,
        "bundled_profile_snapshot_available": snapshot_exists,
    })


# ---------------------------------------------------------
# DEMO
# ---------------------------------------------------------

@app.get("/api/demo")
def demo():

    # This route uses local JSON only.
    # It never contacts GitHub.

    data = demo_data()

    reports = {
        repo["full_name"]: demo_report(repo)
        for repo in data["repositories"]
    }

    return jsonify({
        **data,
        "reports": reports,
        "source": "demo",
    })


# ---------------------------------------------------------
# PROFILE API
# ---------------------------------------------------------

@app.post("/api/profile")
def profile():

    payload = request.get_json(silent=True) or {}

    try:
        owner, repo = parse_repository_input(
            payload.get("query")
        )

        data = get_profile(
            owner,
            refresh=bool(payload.get("refresh"))
        )

        if repo:
            data["selected_repository"] = (
                owner + "/" + repo
            )

        return jsonify(data)

    except ValueError as exc:

        return jsonify({
            "error": str(exc)
        }), 400

    except GitHubError as exc:

        status = (
            404
            if exc.status_code == 404
            else 503
        )

        return jsonify({
            "error": str(exc),
            "status": exc.status_code
        }), status


# ---------------------------------------------------------
# REPOSITORY API
# ---------------------------------------------------------

@app.post("/api/repository")
def repository():

    payload = request.get_json(silent=True) or {}

    try:
        owner, repo = parse_repository_input(
            payload.get("repository", "")
        )

        if not repo:
            return jsonify({
                "error": "Enter a repository URL or owner/repository pair."
            }), 400

        return jsonify(
            detailed_report(owner, repo)
        )

    except ValueError as exc:

        return jsonify({
            "error": str(exc)
        }), 400

    except GitHubError as exc:

        status = (
            404
            if exc.status_code == 404
            else 503
        )

        return jsonify({
            "error": str(exc),
            "status": exc.status_code
        }), status


# ---------------------------------------------------------
# COMPARISON API
# ---------------------------------------------------------

@app.post("/api/compare")
def compare():

    payload = request.get_json(silent=True) or {}

    names = payload.get("repositories", [])

    if len(names) != 2:
        return jsonify({
            "error": "Choose exactly two repositories to compare."
        }), 400

    try:

        results = []

        demo_repositories = {
            item["full_name"].lower(): item
            for item in demo_data()["repositories"]
        }

        for name in names:

            owner, repo = parse_repository_input(name)

            if not repo:
                return jsonify({
                    "error": (
                        "Each comparison item must be a "
                        "repository URL or owner/repository pair."
                    )
                }), 400

            full_name = f"{owner}/{repo}"

            sample = demo_repositories.get(
                full_name.lower()
            )

            if sample:
                results.append(
                    demo_report(sample)
                )
            else:
                results.append(
                    detailed_report(owner, repo)
                )

        return jsonify({
            "repositories": results
        })

    except ValueError as exc:

        return jsonify({
            "error": str(exc)
        }), 400

    except GitHubError as exc:

        status = (
            404
            if exc.status_code == 404
            else 503
        )

        return jsonify({
            "error": str(exc),
            "status": exc.status_code
        }), status


# ---------------------------------------------------------
# START APPLICATION
# ---------------------------------------------------------

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000)),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true"
    )
