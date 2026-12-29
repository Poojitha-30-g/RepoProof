# RepoProof — GitHub Project Readiness Analyzer

RepoProof helps students review how clearly their public GitHub projects are presented. It checks repository details, README content, deployment signals, tests, project hygiene and recent activity, then gives a transparent score with reasons and next steps.

> RepoProof is a portfolio review aid, not a hiring decision or a measure of a developer's ability.

## Live demo

Add your Render URL here after deployment: `https://your-repoproof-service.onrender.com`

## Screenshots

Add screenshots of the dashboard, repository analysis, checklist and comparison here after running the app.

```text
screenshots/
  dashboard.png
  repository-analysis.png
  fix-checklist.png
  comparison.png
```

## Features

- Search a public GitHub username, `owner/repository`, or repository URL.
- Demo profile using the public `octocat` account.
- Repository cards with language, stars, forks, topics and update date.
- Readiness checks for README presence and useful sections, homepage URL, deployment files, tests, CI, licence, `.gitignore`, `.env.example` and recent maintenance.
- A 0–100 score with a reason attached to every check.
- A practical fix checklist based on failed checks.
- Recent commit list count and monthly activity chart.
- Side-by-side repository comparison.
- SQLite report cache with a six-hour expiry.
- Clear messages for invalid input, missing public repositories, rate limits and network errors.
- Responsive dashboard and a simple light/dark toggle.

## Tech stack

- Python 3.11+
- Flask
- GitHub REST API
- SQLite
- HTML, CSS and JavaScript
- Chart.js

## How the score works

The score is a fixed checklist, not a machine-learning prediction. The checks add up to 100 points:

| Check | Points |
|---|---:|
| README file exists | 20 |
| README has useful sections | 20 |
| Homepage/live demo URL | 10 |
| Deployment configuration | 10 |
| Tests folder or test file | 10 |
| GitHub Actions workflow signal | 10 |
| Licence | 5 |
| `.gitignore` | 5 |
| `.env.example` | 5 |
| Recent activity within 90 days | 5 |
| **Total** | **100** |

The result explains which checks passed and what can be improved. A file's presence does not prove that the code is correct or that a deployed website is working. RepoProof does not execute repository code or verify a live deployment.

## Architecture

1. The browser sends a username or repository address to Flask.
2. `repository.py` validates and parses the input.
3. `github_client.py` reads public repository data from GitHub's REST API.
4. `analyzer.py` applies the visible checklist and produces the score and advice.
5. `cache.py` stores the report in SQLite for six hours.
6. Flask returns JSON and the JavaScript dashboard renders the results and chart.

## Run locally

```bash
git clone https://github.com/YOUR_USERNAME/RepoProof.git
cd RepoProof
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

Open `http://127.0.0.1:5000`.

The app works without a token. GitHub applies a lower unauthenticated API rate limit, so you may optionally create a fine-grained token with public read-only access and set it as `GITHUB_TOKEN` in your shell or hosting environment. Never commit a real token.

Example for the current terminal session:

```bash
export GITHUB_TOKEN="your_token_here"
python app.py
```

## Run tests

```bash
python -m unittest discover -s tests -v
```

The test suite checks username/repository parsing, invalid URLs, scoring boundaries and actionable error advice.

## Deploy on Render

1. Push this project to a public GitHub repository.
2. Sign in to Render and choose **New → Blueprint**.
3. Connect the repository containing `render.yaml`.
4. Review the service settings and create the web service.
5. Optionally add `GITHUB_TOKEN` under the service's Environment settings.
6. Wait for the deploy to finish, then open the `onrender.com` URL.
7. Add the final URL to this README and the GitHub repository's About section.

The service uses `gunicorn app:app` and exposes `/api/health` as its health check.

## Limitations

- Only public GitHub data is requested. Private repositories are not supported.
- GitHub API rate limits still apply; an optional token raises the available limit.
- The cache is local SQLite. On free hosting, the filesystem may be ephemeral, so cached reports can disappear after a restart or redeploy.
- A six-hour cache can mean a report is not fully up to date until it expires.
- Presence checks cannot confirm that tests pass, that a deployment works, or that a project is secure.
- Commit activity uses the recent commits returned by GitHub, not a complete lifetime contribution history.
- The README section detector uses simple keyword matching and may miss differently worded headings.

## Future improvements

- Verify demo URLs with a safe HTTP check.
- Add pagination and date-range filters for commit activity.
- Let users export a shareable PDF report.
- Add more robust Markdown heading parsing.
- Add persistent managed storage for hosted deployments.
- Add optional repository-level test workflow status checks.

## Project structure

```text
RepoProof/
├── app.py
├── repoproof/
│   ├── __init__.py
│   ├── analyzer.py
│   ├── cache.py
│   ├── github_client.py
│   └── repository.py
├── static/
│   ├── css/style.css
│   └── js/app.js
├── templates/index.html
├── tests/
│   └── test_core.py
├── data/
├── .env.example
├── .gitignore
├── Procfile
├── render.yaml
├── requirements.txt
├── runtime.txt
└── EXPLANATION.md
```

## Author

Built as a student portfolio project to practise Flask, REST APIs, Python testing, SQLite caching and frontend integration.
