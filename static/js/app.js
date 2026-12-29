const $ = (id) => document.getElementById(id);

let currentRepositories = [];
let selectedReport = null;
let activityChart = null;


// ==========================================
// API REQUESTS
// ==========================================

async function postJSON(url, data = {}) {
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(data)
    });

    const result = await response.json();

    if (!response.ok) {
        throw new Error(result.error || "Something went wrong.");
    }

    return result;
}


// ==========================================
// MESSAGE HANDLING
// ==========================================

function showMessage(message) {
    $("message").textContent = message;
    $("message").classList.remove("hidden");
}

function clearMessage() {
    $("message").classList.add("hidden");
}


// ==========================================
// PROFILE ANALYSIS
// ==========================================

async function analyseInput(forceRefresh = false) {

    const target = $("targetInput").value.trim();

    if (!target) {
        return showMessage(
            "Enter a GitHub username or repository URL first."
        );
    }

    await runAnalysis(() =>
        postJSON("/api/analyse", {
            target: target,
            force_refresh: forceRefresh
        })
    );
}


// ==========================================
// DEMO PROFILE
// ==========================================

async function loadDemo() {

    await runAnalysis(() =>
        postJSON("/api/demo")
    );

}


// ==========================================
// ANALYSIS EXECUTION
// ==========================================

async function runAnalysis(requestFn) {

    clearMessage();

    const analyseButton = $("analyseButton");
    const refreshButton = $("refreshButton");
    const demoButton = $("demoButton");

    // Disable buttons while the request is running.

    analyseButton.disabled = true;
    refreshButton.disabled = true;
    demoButton.disabled = true;

    analyseButton.innerHTML = "Analysing…";
    refreshButton.innerHTML = "Refreshing…";

    try {

        const result = await requestFn();


        // --------------------------------------
        // PROFILE RESULT
        // --------------------------------------

        if (result.type === "profile") {

            currentRepositories = result.repositories;

            $("targetInput").value = result.profile.login;

            $("repoCount").textContent =
                result.repositories.length;

            $("averageScore").textContent =
                result.average_score;

            $("lastAnalysed").textContent = "Just now";

            $("cacheStatus").textContent = result.cached
                ? "Some results loaded from cache"
                : "Fresh GitHub data";


            renderRepositoryList(result.repositories);


            if (result.repositories.length) {

                selectRepository(result.repositories[0]);

            } else {

                showMessage(
                    "This profile has no public repositories to analyse."
                );

            }

        }


        // --------------------------------------
        // SINGLE REPOSITORY RESULT
        // --------------------------------------

        else {

            currentRepositories = [result.report];

            $("repoCount").textContent = "1";

            $("averageScore").textContent =
                result.report.score;

            $("lastAnalysed").textContent = "Just now";

            $("cacheStatus").textContent =
                result.report.cached
                    ? "Loaded from cache"
                    : "Fresh GitHub data";


            renderRepositoryList(currentRepositories);

            selectRepository(result.report);

        }

    }

    catch (error) {

        showMessage(error.message);

    }

    finally {

        // Restore buttons after the request finishes.

        analyseButton.disabled = false;
        refreshButton.disabled = false;
        demoButton.disabled = false;

        analyseButton.innerHTML =
            'Analyse Profile <span>→</span>';

        refreshButton.innerHTML =
            '↻ Refresh Analysis';

        demoButton.innerHTML =
            '✨ Try Demo Profile';

    }

}


// ==========================================
// REPOSITORY LIST
// ==========================================

function renderRepositoryList(repositories) {

    $("repoBadge").textContent = repositories.length;

    $("repoList").innerHTML = "";


    repositories.forEach((repo, index) => {

        const card = document.createElement("button");

        card.className =
            "repo-item" + (index === 0 ? " selected" : "");

        card.type = "button";


        card.innerHTML = `
            <h4>${escapeHTML(repo.name)}</h4>

            <p>${escapeHTML(repo.description)}</p>

            <div class="repo-meta">

                <span>
                    ${escapeHTML(repo.language)}
                    · ★ ${repo.stars}
                    · ⑂ ${repo.forks}
                </span>

                <strong class="repo-score">
                    ${repo.score}/100
                </strong>

            </div>
        `;


        card.addEventListener("click", () => {

            document
                .querySelectorAll(".repo-item")
                .forEach(item => item.classList.remove("selected"));

            card.classList.add("selected");

            selectRepository(repo);

        });


        $("repoList").appendChild(card);

    });

}


// ==========================================
// SELECT REPOSITORY
// ==========================================

function selectRepository(repo) {

    selectedReport = repo;

    $("welcome").classList.add("hidden");

    $("reportArea").classList.remove("hidden");


    // Project information

    $("projectName").textContent =
        repo.full_name || repo.name;

    $("projectDescription").textContent =
        repo.description || "No repository description available.";

    $("githubLink").href = repo.html_url;


    // Project tags

    $("projectTags").innerHTML = "";

    [
        repo.language,
        ...(repo.topics || []).slice(0, 4)
    ]
        .filter(Boolean)
        .forEach(tag => {

            const span = document.createElement("span");

            span.className = "tag";

            span.textContent = tag;

            $("projectTags").appendChild(span);

        });


    // Score

    $("scoreValue").textContent = repo.score;

    $("scoreRing").style.setProperty(
        "--score",
        `${repo.score * 3.6}deg`
    );


    $("scoreLabel").textContent =
        repo.score >= 80
            ? "✓ Strong project signals"
            : repo.score >= 55
                ? "↗ Good foundation"
                : "⚑ More details would help";


    // Passed and attention checks

    $("passedCount").textContent =
        repo.checks_passed;

    $("attentionCount").textContent =
        repo.checks_total - repo.checks_passed;


    $("checkCount").textContent =
        `${repo.checks_total} checks`;

    $("fixCount").textContent =
        `${repo.fixes.length} actions`;


    // Readiness checklist

    $("checklistItems").innerHTML =
        repo.checks.map(check => `

            <div class="check-row">

                <span class="status ${check.passed ? "ok" : "no"}">

                    ${check.passed ? "●" : "▲"}

                </span>

                <div>

                    <b>${escapeHTML(check.label)}</b>

                    <small>
                        ${escapeHTML(check.reason)}
                    </small>

                </div>

            </div>

        `).join("");


    // Fix checklist

    $("fixItems").innerHTML = repo.fixes.length

        ? repo.fixes.map(fix => `

            <div class="fix-row">

                <span class="fix-bullet">□</span>

                <span>${escapeHTML(fix)}</span>

            </div>

        `).join("")

        : `

            <div class="empty-card">

                All listed checks passed.
                Keep the repository maintained and review
                the README as the project grows.

            </div>

        `;


    // Score breakdown

    $("breakdown").innerHTML =
        makeBreakdown(repo.checks);


    // Commit activity

    $("commitCount").textContent =
        repo.commit_count;


    renderActivity(repo.activity || []);


    // Recent commits

    const commits = repo.commits || [];


    $("recentCommits").innerHTML =

        commits.slice(0, 5).map(commit => {

            const message =
                commit.commit?.message?.split("\n")[0] || "Commit";

            const author =
                commit.commit?.author?.name || "Contributor";

            const date =
                (commit.commit?.author?.date || "").slice(0, 10);


            return `

                <div class="commit-item">

                    <span>↳</span>

                    <div>

                        <b>${escapeHTML(message)}</b>

                        <small>
                            ${escapeHTML(author)}
                            · ${escapeHTML(date)}
                        </small>

                    </div>

                </div>

            `;

        }).join("")

        || `

            <p class="muted">

                No recent commits were returned for this repository.

            </p>

        `;

}


// ==========================================
// SCORE BREAKDOWN
// ==========================================

function makeBreakdown(checks) {

    const groups = [

        ["README", ["readme", "readme_sections"]],

        ["Live Demo", ["live_demo"]],

        ["Deployment", ["deployment"]],

        ["Tests & CI", ["tests", "ci"]],

        ["Project hygiene", [
            "license",
            "gitignore",
            "env_example"
        ]],

        ["Recent Activity", ["activity"]]

    ];


    return groups.map(([label, keys]) => {

        const selected = checks.filter(
            item => keys.includes(item.key)
        );


        const score = selected.reduce(
            (sum, item) => sum + item.points,
            0
        );


        const max = selected.reduce(
            (sum, item) => sum + item.maximum,
            0
        );


        const percent = max
            ? Math.round(score / max * 100)
            : 0;


        return `

            <div class="breakdown-row">

                <span>${label}</span>

                <div class="bar">

                    <span style="width:${percent}%"></span>

                </div>

                <b>${score}/${max}</b>

            </div>

        `;

    }).join("");

}


// ==========================================
// COMMIT ACTIVITY CHART
// ==========================================

function renderActivity(activity) {

    const labels = activity.map(
        item => item.month
    );

    const values = activity.map(
        item => item.count
    );

    const canvas = $("activityChart");


    if (activityChart) {
        activityChart.destroy();
    }


    activityChart = new Chart(canvas, {

        type: "bar",

        data: {

            labels: labels,

            datasets: [{

                data: values,

                backgroundColor: "#159f99",

                borderRadius: 4,

                maxBarThickness: 28

            }]

        },


        options: {

            plugins: {

                legend: {
                    display: false
                }

            },


            scales: {

                x: {

                    grid: {
                        display: false
                    },

                    ticks: {
                        color: "#8290a3"
                    }

                },


                y: {

                    beginAtZero: true,

                    grid: {
                        color: "rgba(130,144,163,.16)"
                    },

                    ticks: {
                        precision: 0,
                        color: "#8290a3"
                    }

                }

            }

        }

    });

}


// ==========================================
// REPOSITORY COMPARISON
// ==========================================

async function compareRepositories() {

    clearMessage();

    try {

        const result = await postJSON("/api/compare", {

            first: $("compareFirst").value.trim(),

            second: $("compareSecond").value.trim()

        });


        $("compareResults").innerHTML = `

            <div class="compare-grid">

                ${result.repositories.map(repo => `

                    <div class="compare-result">

                        <b>${escapeHTML(repo.full_name)}</b>

                        <strong>${repo.score}/100</strong>

                        <p class="muted">

                            ${repo.checks_passed}
                            of ${repo.checks_total}
                            checks passed

                        </p>

                        <div class="bar">

                            <span style="width:${repo.score}%"></span>

                        </div>

                    </div>

                `).join("")}

            </div>

        `;

    }

    catch (error) {

        showMessage(error.message);

    }

}


// ==========================================
// HTML ESCAPING
// ==========================================

function escapeHTML(value) {

    return String(value ?? "").replace(/[&<>"']/g, char => ({

        "&": "&amp;",

        "<": "&lt;",

        ">": "&gt;",

        '"': "&quot;",

        "'": "&#39;"

    }[char]));

}


// ==========================================
// EVENT LISTENERS
// ==========================================


// Normal analysis: uses cache when available.

$("analyseButton").addEventListener("click", () => {

    analyseInput(false);

});


// Force refresh: bypasses cached repository reports.

$("refreshButton").addEventListener("click", () => {

    analyseInput(true);

});


// Demo profile

$("demoButton").addEventListener("click", loadDemo);

$("welcomeDemo").addEventListener("click", loadDemo);


// Repository comparison

$("compareButton").addEventListener(
    "click",
    compareRepositories
);


// Enter key triggers normal analysis.

$("targetInput").addEventListener("keydown", event => {

    if (event.key === "Enter") {
        analyseInput(false);
    }

});


// Dark mode

$("themeToggle").addEventListener("click", () => {

    document.body.classList.toggle("dark");

});
