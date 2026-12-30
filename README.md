# RepoProof

### GitHub Project Verification & Recruiter Readiness Analyzer

**Live Demo:** https://repoproof.onrender.com  
**GitHub Repository:** https://github.com/Poojitha-30-g/RepoProof  
**Developer:** [Poojitha](https://github.com/Poojitha-30-g)

RepoProof is a web application built to help students evaluate their GitHub projects before showcasing them to recruiters.

A project may have working code, but is its README clear? Are the setup instructions available? Does it have a live demo, deployment configuration and tests?

RepoProof checks for these important pieces of project evidence and presents the results in one dashboard. It also suggests practical improvements so developers can make their repositories easier to understand and review.

> RepoProof is an evidence-based checklist, not an automated code-quality or security evaluator. Its score does not guarantee recruiter selection.

---

## Live Application

**[Open RepoProof](https://repoproof.onrender.com)**

You can explore the application using its offline demo without signing in or connecting a GitHub account.

To analyse a real project, enter a public GitHub username, profile URL or repository URL and select **Analyse Profile**.

---

## Application Screenshots

Here is a look at the application and its main features.

### 1. Dashboard

The dashboard brings repository information, readiness scores, score breakdowns and improvement suggestions together.

![RepoProof Dashboard](screenshots/dashboard.png)

### 2. Repository Analysis

The detailed analysis shows the readiness score, individual checklist results and recommendations for improving a repository.

![Repository Analysis Result](screenshots/analysis-result.png)

### 3. Repository Comparison

Compare two public repositories side by side to understand their documentation, project evidence and readiness differences.

![Repository Comparison](screenshots/compare-repositories.png)

### 4. Dark Mode

The application also supports a dark theme for a different viewing experience.

![RepoProof Dark Mode](screenshots/dark-mode.png)

---

## Features

- **Offline demo:** Explore a sample dashboard without making GitHub API requests.
- **GitHub profile search:** Search using a public username, profile URL or repository URL.
- **Repository overview:** View up to six recently updated public repositories.
- **On-demand analysis:** Detailed checks run when a repository is selected.
- **README evaluation:** Check for an overview, features, screenshots, setup instructions, technology stack and live demo information.
- **Repository checks:** Look for deployment files, automated tests, CI workflows, licence information and repository hygiene files.
- **Transparent scoring:** Understand which requirements passed, are missing or could not be verified.
- **Evidence coverage:** See how much of the checklist was available for evaluation.
- **Fix Checklist:** Get practical suggestions for improving missing project evidence.
- **Repository comparison:** Compare two public repositories.
- **Light and dark themes:** Switch between dashboard appearances.
- **Caching:** SQLite caching helps reduce repeated GitHub API requests.

---

## How the Scoring Works

RepoProof uses a weighted checklist with a maximum of 100 points.

| Check | What it evaluates | Points |
|---|---|---:|
| Repository metadata | Whether repository details can be retrieved | 5 |
| README | Whether a README is present | 10 |
| README sections | Overview, features, screenshots, setup, tech stack and live demo | 30 |
| Live demo URL | Whether a public demo link is available | 10 |
| Deployment | Recognised deployment configuration | 10 |
| Automated tests | A tests folder or recognisable test file | 10 |
| Continuous integration | A GitHub Actions workflow | 5 |
| Licence | A licence file | 5 |
| Git ignore rules | A `.gitignore` file | 5 |
| Environment example | An `.env.example` or `.env.sample` file | 5 |
| Recent maintenance | Recent commit activity | 5 |
| **Total** | | **100** |

### Understanding the Results

Each check has one of three states:

- **Passed:** RepoProof retrieved the evidence and found the requirement.
- **Missing:** RepoProof checked the relevant information but did not find the requirement.
- **Unavailable:** RepoProof could not retrieve the required evidence.

Unavailable checks are not automatically treated as failures.

**Readiness Score:**

`Earned points / Available points × 100`

**Evidence Coverage:**

`Available points / 100 × 100`

A complete report means all checklist evidence was available. It does not mean every requirement passed.

---

## Technology Stack

| Component | Technologies |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| GitHub integration | GitHub REST API |
| Database and caching | SQLite |
| Charts | Chart.js |
| HTTP requests | Requests |
| Production server | Gunicorn |
| Deployment | Render |

---

## How the Application Works

1. **Dashboard loading:** The frontend requests bundled demo data from Flask, allowing visitors to explore the application without using the GitHub API.
2. **Profile search:** When a user enters a GitHub username or repository URL, the backend validates the input and retrieves public repository information.
3. **Repository selection:** Detailed analysis begins when the user opens a repository.
4. **Evidence collection:** RepoProof retrieves repository metadata, README content, file structure and recent commits.
5. **Scoring:** The analyzer evaluates the collected evidence using the weighted checklist.
6. **Recommendations:** The dashboard displays the results and suggests improvements.
7. **Caching:** SQLite stores individual API responses to reduce repeated requests.

GitHub API rate limits and network availability can affect live analysis. An optional server-side `GITHUB_TOKEN` can increase the available API request allowance.

A real GitHub token should only be stored in the hosting environment. Never expose it in frontend code or commit it to GitHub.

---

## Run the Project Locally

### Prerequisites

- Python 3.10 or later
- Git
- Internet connection for live GitHub analysis

### 1. Clone the repository

```bash
git clone https://github.com/Poojitha-30-g/RepoProof.git
cd RepoProof
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Start the application

```bash
python app.py
```

Open the application in your browser:

`http://127.0.0.1:5000`

### Run automated tests

With the virtual environment activated:

```bash
python -m unittest discover -s tests -v
```

---

## Deployment on Render

RepoProof includes a `render.yaml` configuration for deployment.

The deployment uses:

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `gunicorn app:app`
- **Health check:** `/api/health`

To deploy your own instance:

1. Push the repository to GitHub.
2. Create a Web Service on Render.
3. Connect the GitHub repository.
4. Configure the Python runtime and deployment commands.
5. Deploy the application.
6. Check the health endpoint and test the offline demo.

The `GITHUB_TOKEN` environment variable is optional. If used, configure it through Render's Environment settings.

---

## Project Structure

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
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
├── data/
│   ├── demo_profile.json
│   └── poojitha_profile_snapshot.json
├── screenshots/
│   ├── dashboard.png
│   ├── analysis-result.png
│   ├── compare-repositories.png
│   └── dark-mode.png
├── tests/
├── .env.example
├── .gitignore
├── Procfile
├── render.yaml
├── requirements.txt
├── README.md
└── EXPLANATION.md
```

For a more detailed explanation of the architecture, implementation decisions, caching, scoring logic and project limitations, see [EXPLANATION.md](EXPLANATION.md).

---

## Current Limitations

- RepoProof checks for project evidence; it does not execute repository tests.
- Finding a live demo URL does not guarantee that the demo is working.
- The readiness score does not replace manual code review or security review.
- GitHub API rate limits and network availability can affect live analysis.
- Very large Git trees may be truncated by GitHub.
- The bundled owner-profile snapshot can become outdated.
- SQLite cache persistence depends on the hosting filesystem.

---

## Project Links

- **Live Application:** https://repoproof.onrender.com
- **Source Code:** https://github.com/Poojitha-30-g/RepoProof
- **Developer Profile:** https://github.com/Poojitha-30-g
- **Technical Explanation:** [EXPLANATION.md](EXPLANATION.md)

---

*Built as a learning project to explore Flask development, GitHub API integration, repository analysis, caching and deployment.*
