# RepoProof — GitHub Project Verification & Recruiter Readiness

RepoProof checks public GitHub repositories for evidence that makes a student project easier to understand and evaluate: documentation, a live demo, deployment configuration, tests, CI, repository hygiene and recent maintenance.

It is a transparent checklist, not an AI judgement of code quality and not a guarantee of recruiter selection.

## What's improved in this version

- **Demo-first landing page:** every fresh visit automatically loads the bundled sample dashboard. The search field starts empty. Recruiters can explore the app without waiting for GitHub or spending API requests.

- **No compulsory token:** public GitHub REST API works without a token. `GITHUB_TOKEN` is optional and read only from the server environment.
- **Fewer API calls:** loading a profile fetches profile information and only the six most recently updated public repositories. It does not analyse every repository.
- **Lazy detailed analysis:** README, repository tree and commit checks are fetched only after a repository is opened.
- **Per-endpoint SQLite cache:** profile, repository list, repository metadata, README, tree and commits have separate cache keys and expiry times.
- **Stale-cache fallback:** when GitHub is unavailable or rate-limited, saved data is reused when possible.
- **Honest partial scores:** a check that cannot be fetched is shown as **Not checked / rate limited**. It is excluded from the score denominator rather than counted as zero.
- **Demo mode:** bundled sample data loads automatically on page open without any GitHub API request; the Try Demo Profile button reloads it at any time.
- **Repository comparison:** compare any two public `owner/repository` names or GitHub URLs. Demo repositories can be compared offline.

## Features

1. Search by GitHub username, profile URL or repository URL.
2. Show up to six recently updated public repositories.
3. Open a repository to run detailed checks.
4. Check README presence and headings for overview, features, screenshots, setup, technology stack and live demo.
5. Check a live demo URL in repository metadata or the README.
6. Check deployment files, tests, GitHub Actions, licence, `.gitignore` and `.env.example`.
7. Review recent commits and a commit activity chart.
8. See a score breakdown and clear next steps for missing items.
9. Compare two repositories side by side.
10. Switch between light and dark themes.

## Scoring model

The checklist has 100 weighted points:

| Check | Points |
|---|---:|
| Repository metadata available | 5 |
| README present | 10 |
| Six README sections (5 points each) | 30 |
| Public live demo URL | 10 |
| Deployment configuration | 10 |
| Automated tests | 10 |
| Continuous integration | 5 |
| Licence | 5 |
| `.gitignore` | 5 |
| `.env.example` | 5 |
| Recent maintenance | 5 |
| **Total** | **100** |

A check can have one of three states:

- **Passed:** evidence was fetched and the check is present; its points are earned.
- **Missing:** evidence was fetched and the check is absent; its points are not earned and a fix is suggested.
- **Unavailable:** GitHub data could not be fetched; the check is excluded from both earned and available points.

The score is `earned points / available points × 100`. The UI also shows evidence coverage, which is `available points / 100`. If no checks are available, the score is displayed as `—`, not `0/100`. A partial score must always be read together with its coverage percentage.

A score of 100 is possible only when every weighted check is available and passes. The analyzer does not award points simply because a request failed.

### NoticeMitra scoring sanity check

I checked the public `Poojitha-30-g/NoticeMitra` repository on 29 December 2026. The README contains the project introduction (`About the Project`), features, screenshots, setup, technology stack and live-demo sections; the README links to the deployed demo; the repository includes Render configuration, automated test files, a GitHub Actions workflow, an MIT licence, `.gitignore` and `.env.example`; and recent commits were present. Under these checks, **100/100 is currently justified because all weighted checks pass**. It is not a preset score: the test suite removes `.env.example` from the same fixture and confirms that the score falls to 95/100. If any future live request cannot fetch evidence, that check becomes unavailable and the report is marked partial rather than awarding or subtracting points.

## API request strategy and cache expiry

| Data | When fetched | SQLite cache expiry |
|---|---|---:|
| Profile | When a username is searched | 12 hours |
| Recent repository list | When a username is searched; maximum 6 returned | 6 hours |
| Repository metadata | When a repository is opened | 12 hours |
| README content | When a repository is opened | 24 hours |
| Git tree | When a repository is opened | 24 hours |
| Recent commits | When a repository is opened | 3 hours |

A fresh cache entry avoids a GitHub request. If a request fails, RepoProof tries the stale entry. Once an endpoint signals a rate limit or network failure, RepoProof does not keep making further uncached detail requests in that same report; it checks whether older cached responses are available instead.

The anonymous GitHub API has a limited request allowance. This design reduces usage, but cannot guarantee uninterrupted live access if many visitors share the same server IP. The landing page and bundled demo remain available independently of GitHub API availability. A token can increase the allowance, but is optional. Do not commit a token to GitHub.

## Tech stack

- Python 3
- Flask
- HTML, CSS and JavaScript
- GitHub REST API (public endpoints)
- SQLite
- Chart.js
- `requests`
- Render + Gunicorn

## Project structure

```text
RepoProof/
├── app.py
├── repoproof/
│   ├── analyzer.py       # Three-state checks and weighted score
│   ├── cache.py          # SQLite endpoint cache with per-item expiry
│   ├── github_client.py  # Public GitHub REST API and error handling
│   └── repository.py     # Username and repository input parsing
├── templates/index.html
├── static/
│   ├── css/style.css
│   └── js/app.js
├── data/demo_profile.json
├── tests/
│   ├── test_api.py
│   ├── test_core.py
│   └── test_github_client.py
├── .env.example
├── .gitignore
├── Procfile
├── render.yaml
├── requirements.txt
├── README.md
└── EXPLANATION.md
```

## Run locally (Ubuntu)

```bash
cd RepoProof
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

### Run tests

```bash
python -m unittest discover -s tests -v
```

The suite covers URL parsing, three-state scoring, partial reports, cache storage, optional-token behaviour, rate-limit messages, demo mode, repository comparison and lazy profile loading.

## Environment variables

Copy `.env.example` only if you want to use environment variables locally. No token is required.

- `GITHUB_TOKEN` — optional server-side token for a higher GitHub API allowance.
- `CACHE_TTL_HOURS` — default cache expiry fallback (default: `6`).
- `PORT` — web server port (Render supplies this automatically).
- `FLASK_DEBUG` — set to `true` only for local development.

Never place a real token in frontend JavaScript or commit it to the repository.

## Deploy on Render

1. Push the project to a GitHub repository.
2. In Render, create a **New Web Service** and connect that repository.
3. Select the Python runtime.
4. Build command: `pip install -r requirements.txt`
5. Start command: `gunicorn app:app`
6. Deploy. No `GITHUB_TOKEN` variable is required.
7. Open the generated Render URL and test **Try Demo Profile** first.

Render's free filesystem may be ephemeral. SQLite cache entries can disappear after a restart or redeploy. This affects cache persistence, not the bundled demo data or the app's ability to make public API requests.

### Live demo reliability

The homepage loads the bundled sample profile from the local application package before any live GitHub search is requested. This means the dashboard, score breakdown, checklist, activity chart and demo comparison can be explored while GitHub is rate-limited or offline. The profile search box remains blank and does not silently submit the site owner's username. Live GitHub analysis is an optional user-initiated action; because anonymous API limits are shared by the hosting IP, live lookups can still be temporarily unavailable.

## Limitations

- GitHub anonymous API limits are shared by visitors to the same deployment IP.
- A partial report may have a score based on only some checks; always inspect evidence coverage.
- GitHub tree APIs can return truncated results for very large repositories; a missing path in an incomplete tree should ideally be marked unavailable rather than missing (see future work).
- Presence checks do not execute tests, validate deployment health, or review source-code correctness.
- Recent activity uses the latest commit list returned by GitHub; it is not a complete historical analytics service.
- Render's free filesystem may not retain SQLite cache after restarts.

## Future improvements

- Detect truncated Git trees and mark affected checks as unavailable.
- Add conditional requests with ETags where supported.
- Add exportable PDF reports.
- Add a repository-owner opt-in refresh control.
- Add more robust README link and screenshot validation.

## License

MIT. See `LICENSE` if you add one to your own copy.
