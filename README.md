# RepoProof

### GitHub Project Verification & Recruiter Readiness Analyzer

**Live Demo:** https://repoproof.onrender.com\
**Source Code:** https://github.com/Poojitha-30-g/RepoProof\
**Developer:** [Poojitha](https://github.com/Poojitha-30-g)

RepoProof helps students review the public GitHub projects they plan to
showcase to recruiters. Enter a GitHub username or repository link to
check whether a project has clear documentation, setup instructions, a
demo link, deployment files, tests and other useful project evidence.

The idea is simple: make it easier to see what is already in place and
what could be improved before sharing a project.

> RepoProof is an evidence-based checklist. It does not run or judge
> source code, and its score is not a guarantee of recruiter selection.

------------------------------------------------------------------------

## Try the live application

**[Open RepoProof](https://repoproof.onrender.com)**

You can explore the dashboard without signing in.

1.  Open the live demo. A sample dashboard loads automatically.
2.  Select **Try Demo Profile** to reload the sample data.
3.  Enter a public GitHub username, profile URL or repository URL.
4.  Select a repository to view its detailed report.
5.  Use the comparison section to compare two public repositories.

The offline demo uses bundled sample data, so it does not depend on
GitHub's API. Live repository analysis uses GitHub's public REST API.

## Features

-   **Demo-first dashboard:** Explore a sample report without signing
    in.
-   **GitHub profile search:** Search using a username, profile URL or
    repository URL.
-   **Recent repositories:** View up to six recently updated public
    repositories.
-   **On-demand analysis:** Detailed checks run only when a repository
    is opened.
-   **README checks:** Review project overview, features, screenshots,
    setup, technology stack and demo information.
-   **Repository checks:** Look for deployment configuration, tests, CI
    workflows, licence, `.gitignore` and `.env.example`.
-   **Transparent scoring:** Each check is marked as passed, missing or
    unavailable, with an explanation.
-   **Evidence coverage:** See how much of the checklist RepoProof could
    verify.
-   **Repository comparison:** Compare two public repositories side by
    side.
-   **Light and dark themes:** Choose the dashboard appearance.

## What RepoProof checks

The checklist has 100 weighted points.

  ------------------------------------------------------------------------
  Check                 What it looks for                           Points
  --------------------- --------------------- ----------------------------
  Repository metadata   Whether repository                               5
                        details can be        
                        retrieved             

  README                Whether a README is                             10
                        present               

  README sections       Overview, features,                             30
                        screenshots, setup,   
                        technology stack and  
                        live demo information 

  Live demo URL         A public demo link in                           10
                        repository metadata   
                        or the README         

  Deployment            Recognised deployment                           10
                        configuration files   

  Automated tests       A tests folder or                               10
                        recognisable test     
                        file                  

  Continuous            A GitHub Actions                                 5
  integration           workflow              

  Licence               A licence file                                   5

  Git ignore rules      A `.gitignore` file                              5

  Environment example   An `.env.example` or                             5
                        `.env.sample` file    

  Recent maintenance    Recent commit                                    5
                        activity              

  **Total**                                                        **100**
  ------------------------------------------------------------------------

### Understanding the report

-   **Passed:** Evidence was retrieved and the requirement was found.
-   **Missing:** Evidence was retrieved, but the requirement was not
    found. RepoProof suggests what could be improved.
-   **Unavailable:** RepoProof could not retrieve the evidence. This is
    not treated as a failure.

The score uses only checks that were available:

`Score = Earned points / Available points × 100`

Evidence coverage shows how much of the full checklist could be checked:

`Coverage = Available points / 100 × 100`

Always read the score together with its evidence coverage. A complete
report means all checks were available; it does not mean every check
passed.

## Technology stack

-   **Backend:** Python, Flask
-   **Frontend:** HTML, CSS, JavaScript
-   **GitHub integration:** GitHub REST API
-   **Caching:** SQLite
-   **Charts:** Chart.js
-   **HTTP requests:** Requests
-   **Production server:** Gunicorn
-   **Hosting:** Render

## How it works

1.  When the website opens, the frontend requests `/api/demo`. Flask
    loads bundled sample data, so visitors can explore the dashboard
    without making a GitHub API request.
2.  When someone searches for a profile, Flask validates the input and
    retrieves the public profile and up to six repositories.
3.  Detailed analysis starts when a repository is selected. RepoProof
    requests its metadata, README, file tree and recent commits.
4.  The analyzer applies the weighted checklist and returns the score,
    evidence coverage and explanations.
5.  SQLite caches individual GitHub responses to reduce repeat requests.

GitHub API limits can affect live searches. RepoProof uses cached
information where available and includes a bundled owner-profile
snapshot as a fallback. A server-side `GITHUB_TOKEN` can be configured
to increase the API request allowance; it is optional. Never put a real
token in frontend code or commit it to the repository.

## Run locally

### 1. Clone the repository

``` bash
git clone https://github.com/Poojitha-30-g/RepoProof.git
cd RepoProof
```

### 2. Create and activate a virtual environment

``` bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

``` bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Start the application

``` bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

## Run automated tests

With the virtual environment activated:

``` bash
python -m unittest discover -s tests -v
```

The test suite covers input validation, scoring, unavailable evidence,
caching, GitHub client behaviour, rate-limit handling, the offline demo,
repository comparison and lazy loading.

## Deploy on Render

This repository includes a `render.yaml` configuration.

1.  Push the repository to GitHub.
2.  In Render, create a **Web Service** and connect this repository.
3.  Select the Python runtime.
4.  Set the build command to `pip install -r requirements.txt`.
5.  Set the start command to `gunicorn app:app`.
6.  Deploy and open the generated service URL.
7.  Check `/api/health` and try the offline demo before testing live
    GitHub searches.

The app can use an optional `GITHUB_TOKEN` environment variable. Add it
through Render's Environment settings. Do not add the token to GitHub.

## Project structure

``` text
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
├── .env.example
├── .gitignore
├── Procfile
├── render.yaml
├── requirements.txt
├── README.md
└── EXPLANATION.md
```

For a deeper walkthrough of the design, API flow, caching, scoring logic
and limitations, see **[EXPLANATION.md](EXPLANATION.md)**.

## Current limitations

-   RepoProof checks for evidence; it does not execute a repository's
    tests.
-   Finding a demo URL does not prove that the demo itself is working.
-   It does not replace a manual code review or security review.
-   GitHub API rate limits and network availability can affect live
    analysis.
-   Very large Git trees may be truncated by GitHub.
-   The bundled owner-profile snapshot can become outdated.
-   SQLite cache persistence depends on the hosting filesystem.

## Project links

-   **Live application:** https://repoproof.onrender.com
-   **GitHub repository:** https://github.com/Poojitha-30-g/RepoProof
-   **Developer profile:** https://github.com/Poojitha-30-g
-   **Technical explanation:**
    https://github.com/Poojitha-30-g/RepoProof/blob/main/EXPLANATION.md
