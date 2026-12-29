# RepoProof — Code walkthrough for learning and interviews

## 1. What the project does

RepoProof reads information that GitHub makes public about repositories. It checks whether a project has useful presentation and maintenance signals, then shows a score and specific improvements.

It does **not** decide whether a person is a good developer. It does not run downloaded code, inspect private repositories or prove that a live deployment works.

## 2. Request flow

When someone types `octocat/Hello-World`:

1. `templates/index.html` displays the input and dashboard.
2. `static/js/app.js` sends the value to Flask at `/api/analyse`.
3. `app.py` calls `parse_repository_input()` to split the owner and repository name.
4. `ReportCache.get()` checks whether a fresh report is already stored.
5. If there is no fresh report, `GitHubClient` requests repository metadata, README, root files, workflows and recent commits.
6. `analyse_repository()` checks the data against the scoring rules.
7. `ReportCache.set()` stores the report in SQLite.
8. Flask returns JSON. JavaScript renders the score, checklist and chart.

## 3. Important files

### `app.py`
This is the Flask application and the place where HTTP routes live.

- `/` serves the dashboard page.
- `/api/analyse` accepts a username or repository input.
- `/api/demo` loads a sample public GitHub account.
- `/api/compare` analyses two repositories.
- `/api/health` is a small endpoint Render can use to check that the service is responding.
- `build_repo_report()` coordinates the cache, GitHub client and analyzer.
- `make_activity()` groups the recent commit dates by month for the chart.

### `repoproof/github_client.py`
`GitHubClient` keeps GitHub API requests in one place.

- `_get()` adds the expected API headers, sends the request and converts common failures into readable messages.
- `get_user()` fetches public profile details.
- `get_user_repositories()` gets public repositories and skips forks.
- `get_repository()` fetches one repository.
- `get_readme()` downloads and decodes GitHub's Base64 README response.
- `get_root_contents()` lists files at the repository root.
- `get_workflows()` checks GitHub Actions workflow metadata.
- `get_recent_commits()` gets a small recent sample.

A token is optional. The program reads it from the `GITHUB_TOKEN` environment variable; no secret is stored in the source code.

### `repoproof/repository.py`
`parse_repository_input()` accepts a username, `owner/repository`, or GitHub URL. It rejects other website hosts and malformed values before making API calls.

### `repoproof/analyzer.py`
`analyse_repository()` contains the scoring rules. Each check has:
- a key used by the frontend,
- a human-readable label,
- points earned and maximum points,
- a pass/fail result,
- a reason or an improvement suggestion.

The maximum possible score is 100. The score is a simple sum, so it is easy to inspect and explain.

### `repoproof/cache.py`
`ReportCache` stores reports in SQLite.

- `get()` returns a report only if it is younger than the configured expiry.
- `set()` inserts or updates the report.
- The default cache lifetime is six hours.

This avoids repeatedly asking GitHub for the same repository data during that period.

### `templates/index.html`
Contains the dashboard structure: search bar, repository list, score card, score breakdown, checklist, fix list, activity chart and comparison form.

### `static/css/style.css`
Contains the layout, colours, cards, responsive mobile rules and dark theme. The `dark` class on the body switches the theme variables.

### `static/js/app.js`
Handles browser interactions:
- sends API requests with `fetch()`,
- displays errors,
- renders repository cards,
- fills the readiness score and checklist,
- draws the commit chart with Chart.js,
- requests and displays repository comparisons,
- escapes text before inserting GitHub-supplied strings into HTML.

### `tests/test_core.py`
Contains automated tests for URL parsing and scoring behaviour. It uses Python's built-in `unittest`, so no separate test framework is required.

## 4. Scoring logic in simple words

The analyzer checks ten visible signals. README existence is worth 20 points, README section coverage is worth 20, and the remaining deployment, tests, CI, licence, hygiene and activity checks add up to 60 points.

For each check, the analyzer asks a yes/no question based on public metadata. If the condition passes, it awards the listed points. Otherwise, it adds an explanation to the fix checklist.

A score is therefore a measure of visible project readiness signals, not code quality.

## 5. Interview questions and sample answers

**Q1. Why did you build RepoProof?**  
Students often put project links on resumes, but a reviewer may not immediately find the setup steps, screenshots, tests or demo. I built RepoProof to check those visible signals and suggest improvements.

**Q2. How does the application communicate with GitHub?**  
The Flask backend makes HTTP requests to GitHub's REST API. It requests only public profile and repository information. An optional token can be supplied through an environment variable to increase the API rate limit.

**Q3. How is the score calculated?**  
It is a weighted checklist with ten checks that add up to 100. Each check has a clear condition, maximum points and a reason. There is no hidden AI model.

**Q4. Why did you use SQLite caching?**  
GitHub API requests are limited. Caching a report for six hours reduces repeated requests and makes repeated views faster. The cache can be cleared or rebuilt if the report expires.

**Q5. What would you improve next?**  
I would add safer live-demo verification, pagination for commit history, persistent storage on hosting and a downloadable report. I would also improve README heading detection so it recognises more Markdown styles.

## 6. A two-minute project explanation

"RepoProof is a GitHub project readiness analyzer that I built using Python, Flask, JavaScript and SQLite.

The problem I wanted to address is that students often share GitHub repositories on their resumes, but it can take time for someone reviewing the project to find the README, setup instructions, screenshots, deployment link and tests.

A user can enter a public GitHub username or a repository URL. The Flask backend validates the input and uses GitHub's REST API to fetch repository metadata, README content, root-level files, workflow information and recent commits.

I then created a rule-based scoring module. It checks ten signals, such as README quality, live demo URL, deployment configuration, tests, CI workflow, licence, `.gitignore`, environment example and recent activity. Each check has a fixed point value and an explanation. This makes the score transparent rather than using a mysterious AI-generated rating.

I used SQLite to cache reports for six hours, which helps reduce repeated GitHub API calls. On the frontend, JavaScript renders the repository list, score breakdown, improvement checklist, commit activity chart and side-by-side comparison.

One limitation is that the tool checks for visible signals, not the actual quality of the code. For example, finding a tests folder does not prove that the tests pass. I would like to add deployment verification and persistent hosted storage as future improvements.

Building this project helped me practise REST API integration, Flask routes, caching, error handling, automated testing and connecting a frontend to a backend."
