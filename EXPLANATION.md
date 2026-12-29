# RepoProof — Technical Explanation

## Purpose

RepoProof is a Flask web application that checks public GitHub repositories for recruiter-facing project evidence. It is designed as a practical checklist, not an automated code-quality judge. It does not execute the repository's tests or guarantee that a project will be selected by a recruiter.

## Application flow

1. The browser loads `/api/demo` and receives bundled sample profile and repository data.
2. A user can submit a GitHub username or repository URL to `/api/profile`.
3. The profile response contains up to six public repositories. Detailed analysis is intentionally deferred until a repository is selected.
4. `/api/repository` retrieves repository metadata, README content, recursive file tree and recent commits.
5. `repoproof/analyzer.py` evaluates evidence and returns checks, weighted points, score and evidence coverage.
6. `/api/compare` compares two repositories. Bundled sample repositories are evaluated from the same sample records as the demo dashboard.

## Demo isolation

The offline demo is independent of the developer's GitHub account and API availability. Its profile, repository metadata and detailed reports come from `data/demo_profile.json`. When a demo repository is opened, the frontend renders the already-bundled report instead of calling the live repository endpoint. Comparison uses the same `demo_report` function and sample records. This keeps demo score, stars and forks stable across the dashboard and comparison view.

When a real or cached profile is analysed, the frontend replaces the profile and report state, clears prior demo comparison data, and resets the score, checklist, recommendations, activity chart and timestamps before a repository is selected. This prevents sample statistics from appearing alongside a real profile.

## Developer profile snapshot

`data/poojitha_profile_snapshot.json` is a fallback for the account `Poojitha-30-g`. It lists the six repository names confirmed for this project:

- RepoProof
- NoticeMitra
- PlantDesk-Steel-Plant-Management
- DSA-CPP
- research-paper-semantic-search
- DSA-Algorithm-Analyzer

The obsolete names `PlantDesk-AI-Plant-Care-Assistant` and `research-paper-credibility-analyser` are not included. The RepoProof entry contains its published description and live demo homepage. Other unknown metadata is intentionally left `null`; the snapshot does not invent descriptions, dates, languages or engagement counts.

A normal profile request can use this bundled snapshot immediately. Opening a repository from this snapshot asks the backend for a fresh detail report, bypassing fresh cache entries. If GitHub is rate-limited or unreachable, the backend falls back to saved cache and marks unavailable evidence appropriately.

## Cache behavior and refresh

`repoproof/cache.py` stores individual API responses in SQLite with per-endpoint TTLs. Profile, repository list, repository metadata, README, tree and commit history have separate expiry periods.

The repository endpoint accepts `{"repository":"owner/name","refresh":true}`. When refresh is true, `_endpoint` skips a still-fresh cache entry and attempts the GitHub request. A successful response replaces the cached value. If the request fails, an expired cached response is used where available; otherwise the corresponding evidence is marked unavailable. This supports explicit refresh without requiring a Render redeploy or compulsory GitHub token.

A configured `GITHUB_TOKEN` can raise the public API allowance, but anonymous public API access remains supported. An invalid optional token is removed and the client retries anonymously.

## Scoring model

The analyzer uses a 100-point checklist:

| Evidence | Weight |
|---|---:|
| Repository metadata | 5 |
| README present | 10 |
| Six README sections | 30 |
| Live demo URL | 10 |
| Deployment configuration | 10 |
| Automated tests | 10 |
| Continuous integration | 5 |
| Licence | 5 |
| Git ignore rules | 5 |
| Environment example | 5 |
| Recent maintenance | 5 |

Each check has one of three states:

- **Passed:** evidence was retrieved and the requirement was found.
- **Missing:** evidence was retrieved but the requirement was not found.
- **Unavailable:** evidence could not be retrieved. It is excluded from the score.

`score = earned_points / available_points × 100`
`coverage = available_points / total_points × 100`

A complete report means the full checklist was available to inspect; it does not mean all checks passed.

## User interface behavior

- **View details** expands an explanation of the scoring and evidence states.
- **View all recommendations** expands the recommendation list beyond the first three items and can be collapsed again.
- The How It Works section is available from the top navigation.
- Responsive rules collapse the dashboard into a single-column mobile layout, allow long repository names and descriptions to wrap, and prevent comparison tables and search controls from forcing page-wide horizontal overflow.

## API endpoints

- `GET /` — dashboard.
- `GET /api/health` — service and bundled-data health; reports that a token is not required.
- `GET /api/demo` — offline demo data and reports.
- `POST /api/profile` — public profile lookup; optional `refresh` flag for the bundled owner profile.
- `POST /api/repository` — detailed repository report; optional `refresh: true` bypasses fresh cache entries.
- `POST /api/compare` — comparison of exactly two public repositories.

## Limitations

RepoProof checks for repository evidence only. It does not execute source code or tests, validate the security of a project, or prove that a linked deployment is operational. GitHub API rate limits, network failures and very large repository trees can limit available evidence. SQLite persistence on hosted platforms depends on the service filesystem configuration.
