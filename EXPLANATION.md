# RepoProof — Code and Interview Explanation

This document explains the project in beginner-friendly language.

## 1. What a recruiter sees when the page opens

The browser automatically calls `/api/demo`. Flask reads `data/demo_profile.json` from the deployed application and builds reports from that bundled sample data. This route makes no GitHub API requests. The search field stays empty, and the page is immediately useful even if GitHub is rate-limited or unreachable. The demo profile is clearly sample data, not a real user account.

## 2. What happens when someone searches for a profile?

1. The browser sends the entered GitHub username to `POST /api/profile`.
2. Flask checks SQLite for the profile and repository-list responses.
3. If a fresh cache entry exists, RepoProof reuses it. Otherwise, it calls GitHub's public REST API.
4. GitHub returns the profile and repositories sorted by recently updated.
5. RepoProof keeps only six repositories and returns their summary cards.
6. It does **not** download README files, trees or commits for all six repositories yet.

This first step is deliberately light. It avoids spending several API requests on repositories the visitor may never open.

## 3. What happens when a repository is opened?

The browser sends the selected `owner/repository` to `POST /api/repository`. Flask retrieves four separate kinds of evidence:

- Repository metadata (description, homepage, default branch and similar fields).
- README text.
- Git tree (file and folder paths, including `.github/workflows`).
- Recent commits.

Each response has its own SQLite cache key. For example, a README response is stored under a key similar to `readme:owner/repository`, while the tree is stored under `tree:owner/repository:branch`. That lets RepoProof reuse the README even if the commit cache has expired.

If GitHub returns a rate-limit or network error, RepoProof stops making further uncached detail requests during that report. It tries stale cached data for the remaining endpoints. If no saved response exists, the affected check becomes unavailable.

## 4. How the score avoids false zeros

`repoproof/analyzer.py` uses three statuses:

- `passed`: the data was available and the requirement was found.
- `missing`: the data was available but the requirement was not found.
- `unavailable`: the data could not be fetched.

Only passed and missing checks contribute to the denominator. Unavailable checks are not counted as zero. The response includes:

- `score`: earned points divided by available points, or `None` if nothing could be checked.
- `coverage_percent`: how much of the total weighted checklist was available.
- `partial`: whether any check was unavailable.
- `unavailable_count`: how many checks could not be verified.

A missing README is a genuine missing item if GitHub successfully answered that the README endpoint has no README. A README that could not be downloaded because of a rate limit is unavailable instead.

## 5. File-by-file guide

### `app.py`

This is the Flask application entry point. It defines the browser routes and JSON API routes:

- `/` displays the dashboard.
- `/api/health` reports app status and confirms that a token is not required.
- `/api/demo` loads local sample data without contacting GitHub.
- `/api/profile` loads a profile and up to six recent repository summaries.
- `/api/repository` lazily loads detailed checks for one repository.
- `/api/compare` creates two reports and returns a side-by-side comparison.

`fetch_cached()` handles normal fresh-cache reads, GitHub requests and stale-cache fallback. `_endpoint()` does this for each individual detailed API response. `get_profile()` deliberately fetches only profile and repository-list data. `detailed_report()` runs only after a repository is opened.

### `repoproof/github_client.py`

Contains the small wrapper around GitHub's public REST API. The optional token is read from `GITHUB_TOKEN` on the server. If a configured token has expired and GitHub responds with 401, the client removes that Authorization header and retries anonymously. Rate limits, missing repositories and network failures become readable `GitHubError` messages.

### `repoproof/cache.py`

Stores JSON responses in SQLite. Each cache entry has a key, JSON payload, save time and its own expiry. `get()` can return fresh data or stale data when the caller explicitly allows it. `set()` saves or replaces a response.

### `repoproof/analyzer.py`

Contains the scoring rules. It does not call GitHub. It receives evidence from Flask and turns that evidence into passed, missing or unavailable checks. This separation makes the score easy to test without an internet connection.

### `repoproof/repository.py`

Validates user input and extracts a GitHub owner and optional repository name from usernames, `owner/repo` values and GitHub URLs.

### `templates/index.html`

Defines the dashboard layout: search bar, repository list, score gauge, score breakdown, checklist, fix suggestions, commit chart and comparison panel.

### `static/css/style.css`

Contains the dashboard styling, responsive layout and theme styles.

### `static/js/app.js`

Connects the buttons and dashboard to Flask API routes. It renders repository cards, updates the report, draws the chart and displays comparison results. On every fresh page visit it clears the search field and automatically loads the bundled demo profile. The Try Demo Profile button reloads that same local sample data. Live profile analysis happens only after a visitor enters a username or repository URL and clicks Analyse Profile.

### `data/demo_profile.json`

Bundled public sample data. The demo does not call GitHub, so it still works when the API limit is exhausted or the network is offline.

### `tests/`

Automated tests check input parsing, score calculation, unavailable evidence, partial coverage, cache behaviour, optional token fallback, rate-limit messages and API routes.

## 6. How the score works

There are 100 weighted points in total. For every check:

- If the evidence is present, the check passes and earns its points.
- If the evidence is fetched and absent, the check is missing and earns zero.
- If the evidence could not be fetched, the check is unavailable and its points are removed from the denominator for this partial report.

For example, suppose 70 weighted points were available and 49 were earned. The visible score is `49 / 70 × 100 = 70/100`, with `70%` evidence coverage. It is not presented as a complete 70-point report.

NoticeMitra sanity-check fixture: the public repository evidence checked on 29 December 2026 supports all weighted checks. The README introduction and its `About the Project` heading satisfy the overview check, and the README live-demo URL is accepted as demo evidence. Therefore 100/100 is justified for that checked snapshot. The automated test then removes `.env.example` and verifies the score falls to 95/100, proving the score is not hard-coded or automatically set to 100.

## 7. Why no compulsory GitHub token?

Public repositories can be read through GitHub's unauthenticated REST API. Anonymous access has a smaller request allowance, so RepoProof uses a six-repository limit, lazy detail loading and SQLite caching. A token can be added to the server environment to increase the allowance, but the project does not depend on one and never stores a token in frontend code.

## 8. Interview explanation (about two minutes)

"RepoProof is a GitHub Project Verification and Recruiter Readiness Analyzer. I built it to help students check whether their public repositories are documented, deployed, tested and maintained before adding them to a resume.

The application is built with Python, Flask, JavaScript and SQLite. When a user enters a GitHub username, it loads the profile and the six most recently updated public repositories. Detailed checks are lazy-loaded only when a repository is opened, which reduces unnecessary GitHub API calls.

It checks README sections, live demo links, deployment files, tests, CI workflows, licence, Git ignore rules, environment examples and recent commits. The score is transparent: each check has a fixed weight and a reason. If GitHub rate-limits a request, RepoProof marks that check as not checked instead of treating it as a failure. It also uses SQLite caching and bundled demo data so the application remains useful when live API access is limited.

I learned how to integrate a REST API, design a cache, handle rate limits, separate analysis logic from API code, and test the scoring rules." 

## 8. Interview questions

**Why did you limit the profile to six repositories?**  
To keep the initial profile request lightweight. Detailed API calls are made only for repositories the user opens.

**Why cache each endpoint separately?**  
The README, tree and commits can have different expiry times. Separate keys let one cached response remain useful even if another has expired.

**What is a partial score?**  
A score calculated only from checks that RepoProof could verify. The UI also shows evidence coverage so the reader knows it is incomplete.

**Does a missing check mean GitHub rate-limited the app?**  
No. Missing means the data was fetched and the item was absent. Unavailable means the data could not be fetched.

**Why not require a GitHub token?**  
Public repositories are readable anonymously. A token is optional for a higher request allowance, but caching and lazy loading reduce the need for it.


## Why the dashboard opens in demo mode

The frontend calls the local `/api/demo` endpoint as soon as the page loads. This endpoint reads `data/demo_profile.json` from the deployed application and does not call GitHub. It gives visitors a complete sample dashboard to explore even when the shared anonymous GitHub API allowance is exhausted. The username search field is cleared on startup and live analysis happens only after the visitor submits a username or repository URL. Demo data is labelled as sample data and must not be presented as a real user's repository results.
