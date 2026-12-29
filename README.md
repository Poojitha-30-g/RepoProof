# RepoProof

### GitHub Project Verification & Recruiter Readiness Analyzer

**Live Demo:** https://repoproof.onrender.com
**Source Code:** https://github.com/Poojitha-30-g/RepoProof
**Developer:** [Poojitha](https://github.com/Poojitha-30-g)

RepoProof helps students review public GitHub projects before sharing them with recruiters. It checks for useful project evidence such as README sections, setup instructions, deployment configuration, tests, CI, licence information and recent activity.

> RepoProof is an evidence-based checklist. It does not execute repository code or guarantee recruiter selection.

## Try the live application

Open **https://repoproof.onrender.com**. The bundled offline demo loads without a GitHub account or token. Select **Try Demo Profile** to reload it, or enter a public GitHub username/repository URL and analyse a real project.

## Features

- Offline demo that does not call GitHub.
- Public GitHub profile search and up to six recent repositories.
- On-demand repository analysis with cached fallback.
- Transparent passed / missing / unavailable check states.
- Weighted readiness score and evidence coverage.
- Side-by-side repository comparison.
- Expandable score explanations and full recommendations.
- Responsive desktop and mobile dashboard.
- Optional server-side GitHub token; no token is compulsory.

## Scoring

The checklist totals 100 weighted points.

| Check | Points |
|---|---:|
| Repository metadata | 5 |
| README present | 10 |
| README sections: overview, features, screenshots, setup, tech stack, live demo | 30 |
| Live demo URL | 10 |
| Deployment configuration | 10 |
| Automated tests | 10 |
| GitHub Actions CI | 5 |
| Licence | 5 |
| `.gitignore` | 5 |
| `.env.example` / `.env.sample` | 5 |
| Recent maintenance | 5 |
| **Total** | **100** |

The score is `earned points / available points × 100`. Evidence coverage is `available points / 100 × 100`. Unavailable evidence is excluded, not treated as a failed check.

## How it works

1. Load the offline sample or search a public GitHub profile.
2. Choose a repository; detailed checks run only when opened.
3. RepoProof retrieves repository metadata, README, file tree and recent commits.
4. The analyzer evaluates evidence and explains missing items.
5. SQLite caches API responses. A refresh request can bypass fresh cache entries; if GitHub is unavailable, saved cache is used where possible.

## Technology

Python, Flask, HTML, CSS, JavaScript, GitHub REST API, SQLite, Chart.js, Requests and Gunicorn. Hosted on Render.

## Run locally

```bash
git clone https://github.com/Poojitha-30-g/RepoProof.git
cd RepoProof
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000.

Run tests:

```bash
python -m unittest discover -s tests -v
```

## Render deployment

The repository includes `render.yaml`. Render uses:

- Build: `pip install -r requirements.txt`
- Start: `gunicorn app:app`
- Health check: `/api/health`

`GITHUB_TOKEN` is optional. If configured, add it only in Render's Environment settings. Never commit a real token or expose it in frontend code.

## Reliability notes

- The offline demo uses fixed bundled sample data. Opening a sample repository keeps its score, stars and forks consistent with the demo comparison.
- Analysing a real profile clears demo-only report, chart and comparison state.
- Poojitha's bundled profile snapshot contains the six confirmed repository names and is used as a fallback if live profile refresh is unavailable. Unknown metadata is left blank rather than fabricated.
- A selected repository from the bundled owner snapshot requests a fresh GitHub analysis, bypassing still-valid report cache entries. If GitHub is rate-limited, cached evidence remains available.
- RepoProof checks for evidence; it does not run tests, prove that a live demo works, or replace manual code/security review.
- Very large Git trees may be truncated by GitHub. SQLite persistence depends on the hosting filesystem.

## Project structure

```text
RepoProof/
├── app.py
├── repoproof/
├── templates/
├── static/
├── data/
├── tests/
├── .env.example
├── render.yaml
├── requirements.txt
├── README.md
└── EXPLANATION.md
```

For design decisions, cache behavior, scoring details and limitations, see [EXPLANATION.md](EXPLANATION.md).
