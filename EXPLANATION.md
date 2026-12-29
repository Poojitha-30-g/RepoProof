# RepoProof — How I Built It and How It Works

## 1. Why I built RepoProof

When students build projects, uploading the code to GitHub is only one part of the work. A recruiter or another developer should also be able to understand what the project does, how to run it, where to find the live demo and whether it has been tested.

I built RepoProof to make that process easier.

It analyses public GitHub repositories and gives a structured report showing what is already present, what is missing and what could be improved before showcasing a project.

It is not an AI code reviewer. It checks visible repository evidence using a transparent checklist.

## 2. What happens when someone opens the website?

I wanted the application to be useful even when GitHub's API is unavailable.

So, when someone opens RepoProof:

1. The frontend sends a request to `/api/demo`.
2. Flask reads the bundled `data/demo_profile.json` file.
3. The application displays a sample dashboard.
4. No GitHub API request is needed for this initial demo.

Visitors can explore the dashboard, score breakdown, checklist and comparison feature without entering a GitHub username.

The **Try Demo Profile** button loads the same sample data again.

The demo is separate from my actual GitHub profile.

## 3. What happens when someone searches for a GitHub profile?

When a visitor enters a GitHub username or profile URL:

1. The frontend sends the input to `POST /api/profile`.
2. Flask validates the input.
3. The application checks its SQLite cache.
4. If fresh cached data is available, it reuses that data.
5. Otherwise, it requests the profile and public repository list from GitHub.
6. It returns up to six recently updated repositories.

At this stage, RepoProof does not download README files, repository trees or commits for every repository.

I kept profile loading lightweight to reduce unnecessary API requests.

### What if GitHub is rate-limited?

GitHub limits the number of requests that can be made, especially when using its API without authentication.

RepoProof handles this by trying cached information when possible.

I also added a bundled snapshot of my GitHub profile in:

`data/poojitha_profile_snapshot.json`

This snapshot can be used when a live refresh of the configured owner profile fails because of a rate limit or another request error.

The snapshot is a fallback, not a replacement for live GitHub data. Its information may become outdated, so it should not be treated as a real-time profile.

The sample demo and owner profile snapshot serve different purposes.

## 4. What happens when a repository is opened?

Detailed analysis starts only after a visitor selects a repository.

Flask retrieves the following evidence:

- **Repository metadata:** Description, homepage, default branch and other available details.
- **README:** Checks whether the README exists and contains useful sections.
- **Git tree:** Checks for files and folders such as tests, deployment configuration and GitHub Actions workflows.
- **Recent commits:** Retrieves recent activity for the repository.

Each type of response has its own SQLite cache entry.

This means the README cache can still be useful even if the commit cache has expired.

If GitHub returns a rate-limit or network error, RepoProof avoids repeatedly making unnecessary requests. It tries older cached information where available.

If evidence cannot be retrieved, the corresponding check is marked unavailable.

## 5. How does the scoring system work?

One important part of this project was making the score understandable.

I did not want the application to give a low score simply because GitHub failed to respond.

So, I implemented three check statuses in `repoproof/analyzer.py`.

### Passed

The evidence was successfully retrieved and the requirement was found.

The check earns its allocated points.

### Missing

The evidence was successfully retrieved, but the requirement was not found.

The check earns zero points, and the application suggests what can be improved.

### Unavailable

The application could not retrieve the evidence.

This check is excluded from the score denominator instead of being treated as a failure.

### How is the final score calculated?

`Score = Earned points / Available points × 100`

RepoProof also displays evidence coverage:

`Coverage = Available points / 100`

For example, suppose 70 weighted points could be checked and 49 points were earned.

The score becomes:

`49 / 70 × 100 = 70/100`

The evidence coverage is 70%.

This tells the visitor that the score is based on only part of the checklist.

If no checks can be completed, the application displays `—` instead of incorrectly showing zero.

## 6. What does RepoProof check?

The scoring system contains 100 weighted points.

| Repository check | Points |
|---|---:|
| Repository metadata | 5 |
| README present | 10 |
| README sections | 30 |
| Public live demo URL | 10 |
| Deployment configuration | 10 |
| Automated tests | 10 |
| Continuous integration | 5 |
| Licence | 5 |
| `.gitignore` | 5 |
| `.env.example` | 5 |
| Recent maintenance | 5 |
| **Total** | **100** |

The README checks look for an overview, features, screenshots, setup instructions, technology stack and live demo information.

These checks verify repository evidence. They do not execute the project's tests or prove that a deployment is functioning.

## 7. How I organised the project

I separated the application into smaller files so that each part has a clear responsibility.

### `app.py`

This is the main Flask application.

It connects the frontend to the backend and defines the main routes:

- `/` — Opens the dashboard.
- `/api/health` — Reports application health.
- `/api/demo` — Loads the bundled sample dashboard.
- `/api/profile` — Searches a GitHub profile.
- `/api/repository` — Generates a detailed repository report.
- `/api/compare` — Compares two repositories.

It also handles profile loading, caching and fallback behaviour.

### `repoproof/github_client.py`

This file communicates with GitHub's public REST API.

It handles API responses and converts errors such as rate limits, missing repositories and network failures into readable application errors.

A GitHub token can optionally be supplied through a server-side environment variable.

### `repoproof/cache.py`

This file manages the SQLite cache.

It stores API responses as JSON and gives individual entries their own expiry times.

This helps avoid repeating requests when previously retrieved information is still usable.

### `repoproof/analyzer.py`

This file contains the scoring rules.

It receives repository evidence and decides whether each check passed, is missing or is unavailable.

Keeping the scoring logic separate makes it easier to test.

### `repoproof/repository.py`

This file validates user input and extracts repository owners and names from GitHub usernames, repository names and URLs.

### `templates/index.html`

Contains the dashboard structure, including the search area, repository cards, score display, checklist, activity chart and comparison panel.

### `static/css/style.css`

Contains the visual design, responsive layout and light and dark themes.

### `static/js/app.js`

Connects the dashboard to the Flask API.

It handles search actions, repository selection, report rendering, charts and comparisons. It also loads the offline demo when the page opens.

### `data/`

Contains two separate JSON files:

- `demo_profile.json` — Bundled sample profile used by the offline demo.
- `poojitha_profile_snapshot.json` — A fallback snapshot of the configured owner's GitHub profile.

### `tests/`

Contains automated tests for API routes, scoring, repository parsing, caching and GitHub client behaviour.

## 8. Why I used SQLite caching

Every GitHub API request consumes part of the available request allowance.

Without caching, repeatedly opening the same profile or repository could generate unnecessary requests.

I used SQLite because it is lightweight and works well for this project.

I also gave different types of information different cache expiry times because profile information, README content and recent commits do not necessarily need to be refreshed at the same frequency.

This combination of caching, lazy loading and offline demo support makes RepoProof less dependent on continuous GitHub API access.

## 9. How I tested the application

I added automated tests to check important application behaviour without depending on live GitHub requests.

The tests cover:

- Username and repository URL validation.
- Score calculation.
- Missing and unavailable evidence.
- Partial report calculations.
- SQLite cache storage and expiry.
- GitHub API rate-limit handling.
- Optional token behaviour.
- Offline demo loading.
- Repository comparison.
- Lazy loading of repository details.
- Owner profile snapshot fallback.

To run the tests locally:

```bash
source .venv/bin/activate
python -m unittest discover -s tests -v
```

The current local test suite contains 30 tests.

## 10. Two-minute project explanation for interviews

"RepoProof is a GitHub Project Verification and Recruiter Readiness Analyzer that I developed to help students check whether their GitHub projects are ready to showcase to recruiters.

It analyses public repositories and checks important things such as README documentation, live demo links, deployment configuration, automated tests, CI workflows, licences and recent maintenance.

I built the backend using Python and Flask, with JavaScript for the frontend and SQLite for caching.

One challenge was handling GitHub API rate limits. I addressed this using separate cache entries, lazy loading and fallback data. I also made sure that unavailable evidence is not treated as a failed check, so the scoring remains transparent.

Another feature is the offline demo, which allows visitors to explore the application without making GitHub API requests.

Through this project, I gained practical experience with REST APIs, Flask, SQLite, frontend-backend integration, error handling and automated testing."

## 11. Current limitations

There are a few things RepoProof does not attempt to do:

- It does not execute repository tests.
- It does not determine whether source code is correct or secure.
- It does not guarantee that a live demo is functioning simply because a URL exists.
- GitHub's anonymous API limits can temporarily affect live searches.
- Very large Git trees may be truncated by GitHub.
- The owner profile snapshot can become outdated.
- SQLite cache persistence depends on the hosting filesystem.

These limitations are important because the score represents visible repository evidence, not the overall quality of a software project.

## 12. What I would improve next

Some improvements I would like to explore include:

- Better handling of truncated Git trees.
- Conditional GitHub API requests using ETags.
- PDF report export.
- More detailed README link and screenshot validation.
- Additional repository verification checks.

## 13. Project links

- GitHub Repository: https://github.com/Poojitha-30-g/RepoProof
- Live Demo: https://repoproof.onrender.com
- Developer GitHub Profile: https://github.com/Poojitha-30-g
