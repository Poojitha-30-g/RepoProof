# RepoProof — GitHub Project Verification & Recruiter Readiness

**Live Demo:** https://repoproof.onrender.com  
**GitHub Repository:** https://github.com/Poojitha-30-g/RepoProof

RepoProof helps students evaluate whether their public GitHub repositories are ready to showcase to recruiters. It checks documentation, deployment evidence, tests, CI, repository hygiene and recent maintenance.

It is a transparent checklist, not an AI judgement of code quality or a guarantee of recruiter selection.

## Features

- **Demo-first dashboard:** A sample dashboard loads automatically when the application opens.
- **No compulsory GitHub token:** Public GitHub repositories can be analysed anonymously.
- **Profile search:** Search using a GitHub username, profile URL or repository URL.
- **Six recent repositories:** Profile loading is lightweight and does not analyse every repository.
- **Lazy detailed analysis:** README, file tree and commit checks run when a repository is opened.
- **Repository verification:** Checks README sections, live demo evidence, deployment files, tests, CI, licence, `.gitignore` and `.env.example`.
- **Transparent scoring:** Every check has a status, weight and actionable explanation.
- **Partial reports:** Unavailable evidence is not incorrectly treated as a failed check.
- **SQLite caching:** Individual GitHub responses are cached with separate expiry times.
- **Rate-limit handling:** Uses available cached data or the bundled profile snapshot when appropriate.
- **Repository comparison:** Compare two public repositories side by side.
- **Light and dark themes:** Switch the dashboard appearance.

## Try the application

1. Open the [RepoProof Live Demo](https://repoproof.onrender.com).
2. Explore the sample dashboard that loads automatically.
3. Select **Try Demo Profile** to reload the sample data.
4. Enter a GitHub username or repository URL to analyse public GitHub data.
5. Select a repository to open its detailed report.
6. Use the comparison feature to compare two repositories.

The demo profile is sample data. It is independent of the live GitHub API.

## Scoring model

RepoProof uses a 100-point weighted checklist.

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

### Check statuses

- **Passed:** Evidence was retrieved and the requirement was found.
- **Missing:** Evidence was retrieved, but the requirement was absent.
- **Unavailable:** Evidence could not be retrieved because of an API, network or access issue.

The score is calculated as:

`Earned points / Available points × 100`

Evidence coverage is:

`Available points / 100`

Unavailable checks are excluded from the score denominator. If no checks are available, the score is displayed as `—`, not `0/100`.

Always interpret a partial score together with its evidence coverage.

## GitHub API and caching

RepoProof uses the public GitHub REST API.

| Data | When fetched | Cache expiry |
|---|---|---:|
| Profile | Profile search | 12 hours |
| Repository list | Profile search | 6 hours |
| Repository metadata | Repository opened | 12 hours |
| README | Repository opened | 24 hours |
| Git tree | Repository opened | 24 hours |
| Recent commits | Repository opened | 3 hours |

The application limits initial profile results to six repositories. Detailed analysis is performed only when a repository is selected.

When GitHub is rate-limited or unavailable, RepoProof attempts to reuse cached information. It also includes a bundled profile snapshot for the configured owner account, so that profile can still be displayed when a live refresh fails.

The bundled sample demo and owner profile snapshot are separate data sources.

Anonymous GitHub API limits are shared by visitors using the same hosting IP. A token can increase the allowance, but is optional.

## Technology stack

- Python 3
- Flask
- HTML
- CSS
- JavaScript
- GitHub REST API
- SQLite
- Chart.js
- Requests
- Gunicorn
- Render

## Project structure

```text
RepoProof/
├── app.py
├── repoproof/
│   ├── analyzer.py
│   ├── cache.py
│   ├── github_client.py
│   └── repository.py
├── templates/
│   └── index.html
├── static/
│   ├── css/style.css
│   └── js/app.js
├── data/
│   ├── demo_profile.json
│   └── poojitha_profile_snapshot.json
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

## Run locally on Ubuntu

Clone the repository:

```bash
git clone https://github.com/Poojitha-30-g/RepoProof.git
cd RepoProof
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Start the application:

```bash
python app.py
```

Open:

http://127.0.0.1:5000

## Run automated tests

Activate the virtual environment and run:

```bash
python -m unittest discover -s tests -v
```

The test suite covers:

- GitHub username and repository URL parsing.
- Three-state scoring.
- Partial reports and evidence coverage.
- SQLite cache behaviour.
- Optional GitHub token behaviour.
- Rate-limit and network error handling.
- Offline demo functionality.
- Repository comparison.
- Lazy repository loading.
- Bundled owner profile snapshot and rate-limit fallback.

## Environment variables

See `.env.example`.

| Variable | Purpose |
|---|---|
| `GITHUB_TOKEN` | Optional server-side GitHub token |
| `CACHE_TTL_HOURS` | Default cache expiry fallback |
| `PORT` | Application port; supplied by Render |
| `FLASK_DEBUG` | Enable local development debugging |

Never put a real GitHub token in frontend JavaScript or commit it to GitHub.

## Deploy on Render

1. Push the project to GitHub.
2. Open the [Render Dashboard](https://dashboard.render.com).
3. Create a new Web Service.
4. Connect the RepoProof GitHub repository.
5. Select the Python runtime.
6. Set the build command:

   `pip install -r requirements.txt`

7. Set the start command:

   `gunicorn app:app`

8. Deploy the application.
9. Open the generated URL and test the demo before testing live GitHub searches.

No GitHub token is compulsory.

**Deployment note:** Render's free filesystem may be ephemeral. SQLite cache entries may disappear after a restart or redeploy. The bundled JSON files remain part of the deployed application.

## Limitations

- Anonymous GitHub API limits are shared by visitors using the same deployment IP.
- A partial score must be interpreted with its evidence coverage.
- Large Git trees may be truncated by GitHub.
- Presence checks do not execute tests or validate actual deployment health.
- Repository checks do not replace manual code review.
- Recent activity is based on the latest commit data returned by GitHub.
- SQLite cache persistence depends on the hosting filesystem.

## Future improvements

- Better detection of truncated Git trees.
- Conditional GitHub requests using ETags.
- Exportable PDF reports.
- More robust README link and screenshot validation.
- Additional repository verification checks.

## License

MIT. See the repository's licence file for the applicable terms.

## Author

**Poojitha**

- GitHub: https://github.com/Poojitha-30-g
- Project: https://github.com/Poojitha-30-g/RepoProof
- Live Demo: https://repoproof.onrender.com
```

### 2. Save and verify

Save the file using **Ctrl + S**.

Then run:

```bash
git diff --check
```

Send me the output. Next I'll give you the complete updated `EXPLANATION.md`, then we'll do the final local and live-demo checks before pushing.
