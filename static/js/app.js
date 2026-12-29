/* ============================================================
   RepoProof — Dashboard interactions
   Handles demo mode, GitHub profile searches, repository
   analysis, comparison, notifications and dashboard rendering.
   ============================================================ */

const state = {
    profile: null,
    reports: {},
    selected: null,
    chart: null,
    sortRecent: true,
    comparison: null,
    requestVersion: 0,
    controllers: new Set()
};

const $ = (id) => document.getElementById(id);

/* -------------------- Notifications -------------------- */

function clearToast() {
    const box = $("toast");

    if (!box) return;

    clearTimeout(showToast.timer);
    box.classList.remove("show");
    box.textContent = "";
}

function showToast(message) {
    const box = $("toast");

    if (!box) return;

    clearTimeout(showToast.timer);

    box.textContent = message;
    box.classList.add("show");

    showToast.timer = setTimeout(() => {
        box.classList.remove("show");
    }, 4200);
}

/* -------------------- Request management -------------------- */

// Cancel older requests whenever the user switches dashboard views.
// This prevents an old GitHub error from overwriting the demo screen.

function startNewView() {
    state.requestVersion += 1;

    for (const controller of state.controllers) {
        controller.abort();
    }

    state.controllers.clear();
    clearToast();

    return state.requestVersion;
}

async function postJSON(url, payload, version) {
    const controller = new AbortController();

    state.controllers.add(controller);

    try {
        const response = await fetch(url, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload),
            signal: controller.signal
        });

        const data = await response.json();

        if (version !== state.requestVersion) {
            return null;
        }

        if (!response.ok) {
            throw new Error(
                data.error || "The request could not be completed."
            );
        }

        return data;

    } finally {
        state.controllers.delete(controller);
    }
}

/* -------------------- Formatting helpers -------------------- */

function safeDate(value) {
    if (!value) return "Date unavailable";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "Date unavailable";
    }

    return date.toLocaleDateString(undefined, {
        day: "numeric",
        month: "short",
        year: "numeric"
    });
}

function ageLabel(seconds) {
    if (!Number.isFinite(seconds) || seconds < 60) {
        return "Just now";
    }

    if (seconds < 3600) {
        return `${Math.round(seconds / 60)}m ago`;
    }

    if (seconds < 86400) {
        return `${Math.round(seconds / 3600)}h ago`;
    }

    return `${Math.round(seconds / 86400)}d ago`;
}

function repoEmoji(repo) {
    const language = (repo.language || "").toLowerCase();

    if (language === "python") return "🐍";
    if (language === "javascript") return "🌱";
    if (language === "typescript") return "⚡";

    return "📁";
}

function reportFor(name) {
    return state.reports[name]?.report;
}

function repoScore(name) {
    const report = reportFor(name);

    return report && report.score !== null
        ? `${report.score}`
        : "—";
}

/* -------------------- Repository sidebar -------------------- */

function renderRepoList() {
    const list = $("repoList");

    list.innerHTML = "";

    let repositories = [
        ...(state.profile?.repositories || [])
    ];

    if (state.sortRecent) {
        repositories.sort((a, b) =>
            new Date(b.updated_at || 0) -
            new Date(a.updated_at || 0)
        );
    } else {
        repositories.sort((a, b) =>
            a.name.localeCompare(b.name)
        );
    }

    repositories.forEach((repo) => {
        const report = reportFor(repo.full_name);
        const score = repoScore(repo.full_name);

        const item = document.createElement("button");

        item.className = "repo-item";
        item.type = "button";

        if (state.selected === repo.full_name) {
            item.classList.add("selected");
        }

        item.innerHTML = `
            <div class="repo-item-head">
                <span class="repo-icon">${repoEmoji(repo)}</span>
                <h4></h4>
                <span class="repo-score">
                    ${score}<small>/100</small>
                </span>
            </div>

            <p></p>

            <div class="repo-details">
                <span></span>
                <span class="status-tag"></span>
            </div>
        `;

        item.querySelector("h4").textContent = repo.name;

        item.querySelector("p").textContent =
            repo.description || "No repository description added.";

        const updatedAt = new Date(repo.updated_at || "");

        const age = Number.isNaN(updatedAt.getTime())
            ? "Date unavailable"
            : ageLabel(
                Math.max(
                    0,
                    (Date.now() - updatedAt.getTime()) / 1000
                )
            );

        item.querySelector(
            ".repo-details span:first-child"
        ).textContent =
            `☆ ${repo.stargazers_count || 0} · Updated ${age}`;

        const tag = item.querySelector(".status-tag");

        if (!report) {
            tag.textContent = "Open to analyse";
        } else if (report.partial) {
            tag.textContent = "Partial report";
        } else if (report.score === null) {
            tag.textContent = "Not enough data";
        } else if (report.score >= 80) {
            tag.textContent = "Strong";
        } else if (report.score >= 60) {
            tag.textContent = "Good";
        } else {
            tag.textContent = "Needs work";
        }

        tag.classList.toggle(
            "good",
            !!report &&
            !report.partial &&
            report.score !== null &&
            report.score >= 60
        );

        tag.classList.toggle(
            "weak",
            !!report &&
            !report.partial &&
            report.score !== null &&
            report.score < 60
        );

        item.addEventListener("click", () => {
            selectRepository(repo.full_name);
        });

        list.appendChild(item);
    });

    $("repoCount").textContent = repositories.length;
    $("repoBadge").textContent = repositories.length;
}

/* -------------------- Repository report -------------------- */

function renderOverview(data) {
    const repo = data.repository;
    const report = data.report;
    const score = report.score;

    $("projectName").textContent = repo.name;

    $("projectDescription").textContent =
        repo.description || "No description added yet.";

    $("projectIcon").textContent = repoEmoji(repo);

    $("projectMeta").innerHTML = "";

    const metadata = [
        repo.language || "Not specified",
        `☆ ${repo.stargazers_count || 0}`,
        `⑂ ${repo.forks_count || 0}`,
        repo.default_branch || "main",
        ...(repo.topics || []).slice(0, 2)
    ];

    metadata.forEach((value) => {
        const tag = document.createElement("span");

        tag.textContent = value;

        $("projectMeta").appendChild(tag);
    });

    $("githubLink").href =
        repo.html_url ||
        `https://github.com/${repo.full_name}`;

    // A missing score means there was not enough evidence.
    // Never display it as zero.

    $("scoreValue").textContent =
        score === null ? "—" : score;

    $("scoreGauge").style.background =
        score === null
            ? "#e5edf1"
            : `conic-gradient(
                var(--teal) 0 ${score}%,
                #e5edf1 ${score}% 100%
            )`;

    if (score === null) {
        $("scoreStatus").textContent =
            "Not enough verified data";
    } else if (report.partial) {
        $("scoreStatus").textContent =
            "Partial report — provisional score";
    } else if (score >= 80) {
        $("scoreStatus").textContent =
            "✓ Strong readiness";
    } else if (score >= 65) {
        $("scoreStatus").textContent =
            "Good — improvements available";
    } else if (score >= 45) {
        $("scoreStatus").textContent =
            "In progress";
    } else {
        $("scoreStatus").textContent =
            "Needs work";
    }

    $("partialBanner").textContent =
        report.partial
            ? `⚠ ${report.unavailable_count} checks not checked · ${report.coverage_percent}% evidence coverage`
            : "";

    $("scoreNote").textContent = report.score_note;

    $("checksPassed").textContent = report.passed_count;
    $("checksAttention").textContent = report.needs_attention;

    // Identify whether the current profile came from the bundled snapshot.
    const isSnapshot =
        state.profile?.source === "snapshot" ||
        data.source === "snapshot";

    const snapshotDate =
        state.profile?.snapshot_updated_at ||
        data.snapshot_updated_at;

    $("updatedAt").textContent =
        isSnapshot
            ? `Cached report · ${safeDate(snapshotDate)}`
            : `Updated ${safeDate(repo.updated_at)}`;

    $("checkCount").textContent =
        `${report.checks.length} checks`;

    $("lastAnalysed").textContent =
        isSnapshot
            ? `Cached · ${safeDate(snapshotDate)}`
            : ageLabel(data.cache_age || 0);

    const scoredReports = Object.values(state.reports)
        .map((item) => item.report)
        .filter((item) =>
            item && item.score !== null
        );

    $("averageScore").textContent =
        scoredReports.length
            ? Math.round(
                scoredReports.reduce(
                    (sum, item) => sum + item.score,
                    0
                ) / scoredReports.length
            )
            : "—";

    /* Score breakdown */

    const groups = [
        [
            "README",
            report.checks.filter(
                (check) =>
                    check.key === "readme" ||
                    check.key.startsWith("readme_")
            )
        ],
        [
            "Live Demo",
            report.checks.filter(
                (check) => check.key === "homepage"
            )
        ],
        [
            "Deployment",
            report.checks.filter(
                (check) => check.key === "deployment"
            )
        ],
        [
            "Tests & CI",
            report.checks.filter(
                (check) =>
                    ["tests", "ci"].includes(check.key)
            )
        ],
        [
            "Repository hygiene",
            report.checks.filter(
                (check) =>
                    ["license", "gitignore", "env_example"]
                        .includes(check.key)
            )
        ],
        [
            "Recent Activity",
            report.checks.filter(
                (check) => check.key === "activity"
            )
        ]
    ];

    $("scoreBreakdown").innerHTML = "";

    groups.forEach(([label, checks]) => {
        if (!checks.length) return;

        const earned = checks.reduce(
            (total, check) => total + check.points,
            0
        );

        const available = checks
            .filter(
                (check) => check.status !== "unavailable"
            )
            .reduce(
                (total, check) => total + check.max_points,
                0
            );

        const percent = available
            ? Math.round((earned / available) * 100)
            : null;

        const row = document.createElement("div");

        row.className = "break-row";

        row.innerHTML = `
            <span></span>

            <div class="break-track">
                <div class="break-fill"></div>
            </div>

            <span class="break-value"></span>
        `;

        row.children[0].textContent = label;

        const fill = row.querySelector(".break-fill");

        fill.style.width = `${percent ?? 0}%`;

        fill.classList.toggle(
            "low",
            percent !== null && percent < 60
        );

        row.querySelector(".break-value").textContent =
            percent === null
                ? "Not checked"
                : `${percent}/100`;

        $("scoreBreakdown").appendChild(row);
    });

    /* Verification checklist */

    $("checklist").innerHTML = "";

    report.checks.forEach((check) => {
        const unavailable =
            check.status === "unavailable";

        const row = document.createElement("div");

        row.className = "check-row";

        row.innerHTML = `
            <span class="check-symbol"></span>
            <span></span>
            <span class="check-points"></span>
        `;

        const symbol = row.querySelector(".check-symbol");

        symbol.textContent =
            check.status === "passed"
                ? "✓"
                : unavailable
                    ? "–"
                    : "!";

        symbol.classList.add(
            check.status === "passed"
                ? "pass"
                : unavailable
                    ? "unavailable"
                    : "fail"
        );

        row.children[1].textContent =
            check.label +
            (
                unavailable
                    ? ` · ${check.detail || "Not checked"}`
                    : ""
            );

        row.querySelector(".check-points").textContent =
            check.status === "passed"
                ? `+${check.points}`
                : unavailable
                    ? "Not checked"
                    : "Missing";

        $("checklist").appendChild(row);
    });

    /* Improvement suggestions */

    const fixes = report.checks.filter(
        (check) => check.status === "missing"
    );

    $("fixList").innerHTML = "";

    fixes.slice(0, 3).forEach((fix, index) => {
        const row = document.createElement("div");

        row.className = "fix-item";

        row.innerHTML = `
            <div class="fix-top">
                <input
                    type="checkbox"
                    aria-label="Mark recommendation complete"
                >
                <span></span>
                <span class="impact-tag">
                    ${index === 0 ? "High impact" : "Quick win"}
                </span>
            </div>

            <p></p>
        `;

        row.querySelector(".fix-top span").textContent =
            fix.label;

        row.querySelector("p").textContent = fix.fix;

        $("fixList").appendChild(row);
    });

    if (!fixes.length) {
        $("fixList").innerHTML =
            report.unavailable_count
                ? '<p class="muted">No confirmed missing items. Some checks could not be verified yet.</p>'
                : '<p class="muted">All available checks passed. Keep the project maintained.</p>';
    }

    /* Commit activity */

    const commits = data.commits || [];

    $("commitTotal").textContent =
        report.unavailable_count && commits.length === 0
            ? "Commit history not checked"
            : `${commits.length} recent commits shown`;

    $("lastCommit").textContent =
        commits[0]?.date
            ? `Last commit ${safeDate(commits[0].date)}`
            : "No commit details available";

    renderChart(
        data.activity || {
            labels: [],
            values: []
        }
    );

    renderCompare();
}

/* -------------------- Commit activity chart -------------------- */

function renderChart(activity) {
    const canvas = $("activityChart");

    if (!canvas || typeof Chart === "undefined") {
        return;
    }

    if (state.chart) {
        state.chart.destroy();
    }

    state.chart = new Chart(canvas, {
        type: "bar",

        data: {
            labels: activity.labels || [],

            datasets: [{
                data: activity.values || [],
                backgroundColor: "#159f98",
                borderRadius: 3,
                maxBarThickness: 22
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: false
                }
            },

            scales: {
                x: {
                    grid: {
                        display: false
                    }
                },

                y: {
                    beginAtZero: true,

                    ticks: {
                        precision: 0
                    }
                }
            }
        }
    });
}

/* -------------------- Repository comparison -------------------- */

function renderCompare() {
    const grid = $("compareGrid");

    grid.innerHTML = "";

    if (!state.comparison) return;

    const [first, second] = state.comparison;

    const table = document.createElement("div");

    table.className = "comparison-result";

    table.innerHTML =
        "<h4>Side-by-side comparison</h4>";

    const rows = [
        [
            "Readiness score",
            scoreText(first.report),
            scoreText(second.report)
        ],
        [
            "Evidence coverage",
            `${first.report.coverage_percent}%`,
            `${second.report.coverage_percent}%`
        ],
        [
            "Checks passed",
            first.report.passed_count,
            second.report.passed_count
        ],
        [
            "Missing checks",
            first.report.needs_attention,
            second.report.needs_attention
        ],
        [
            "Not checked",
            first.report.unavailable_count,
            second.report.unavailable_count
        ],
        [
            "Stars",
            first.repository.stargazers_count || 0,
            second.repository.stargazers_count || 0
        ],
        [
            "Forks",
            first.repository.forks_count || 0,
            second.repository.forks_count || 0
        ]
    ];

    const header = document.createElement("div");

    header.className =
        "comparison-row comparison-head";

    [
        "Metric",
        first.repository.full_name,
        second.repository.full_name
    ].forEach((value) => {
        const cell = document.createElement("b");

        cell.textContent = value;

        header.appendChild(cell);
    });

    table.appendChild(header);

    rows.forEach((values) => {
        const line = document.createElement("div");

        line.className = "comparison-row";

        values.forEach((value) => {
            const cell = document.createElement("span");

            cell.textContent = value;

            line.appendChild(cell);
        });

        table.appendChild(line);
    });

    grid.appendChild(table);
}

function scoreText(report) {
    if (report.score === null) {
        return "Not enough data";
    }

    return `${report.score}/100${
        report.partial ? " (partial)" : ""
    }`;
}

/* -------------------- Detailed repository analysis -------------------- */

async function selectRepository(fullName) {
    const version = startNewView();

    state.selected = fullName;

    renderRepoList();

    $("projectName").textContent =
        "Loading repository checks…";

    try {
        const data = await postJSON(
            "/api/repository",
            {
                repository: fullName
            },
            version
        );

        if (!data || version !== state.requestVersion) {
            return;
        }

        state.reports[fullName] = data;

        renderOverview(data);
        renderRepoList();

        if (data.report.partial) {
            showToast(
                "Partial report: unavailable checks are not counted as zero."
            );
        }

    } catch (error) {
        if (
            error.name !== "AbortError" &&
            version === state.requestVersion
        ) {
            showToast(error.message);
        }
    }
}

/* -------------------- Offline demo profile -------------------- */

async function loadDemo() {
    const version = startNewView();

    try {
        // Demo data comes from the Flask server's bundled JSON.
        // It does not need a GitHub API request.

        const response = await fetch("/api/demo", {
            cache: "no-store"
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.error || "Demo data could not be loaded."
            );
        }

        if (version !== state.requestVersion) {
            return;
        }

        state.profile = data;
        state.reports = data.reports || {};
        state.comparison = null;

        state.selected =
            data.repositories[0]?.full_name || null;

        $("profileInput").value = "";

        $("userName").textContent =
            data.profile.login;

        $("userAvatar").textContent =
            (data.profile.login || "P")
                .slice(0, 1)
                .toUpperCase();

        renderRepoList();

        if (state.selected) {
            renderOverview(
                state.reports[state.selected]
            );
        }

        // Remove previous GitHub warnings before showing
        // the confirmation for the independent demo.

        clearToast();

        showToast(
            "Demo profile loaded. No GitHub API calls were used."
        );

    } catch (error) {
        if (
            error.name !== "AbortError" &&
            version === state.requestVersion
        ) {
            showToast(
                "Could not load demo data. Please refresh the page."
            );
        }
    }
}

/* -------------------- Live GitHub profile search -------------------- */

async function analyseProfile() {
    const query = $("profileInput").value.trim();

    if (!query) {
        showToast(
            "Enter a GitHub username or repository URL."
        );

        return;
    }

    const version = startNewView();

    const button = $("analyseProfile");

    button.disabled = true;
    button.textContent = "Loading profile…";

    try {
        const data = await postJSON(
            "/api/profile",
            {
                query
            },
            version
        );

        if (!data || version !== state.requestVersion) {
            return;
        }

        state.profile = data;
        state.reports = {};
        state.comparison = null;
        state.selected = null;

        $("userName").textContent =
            data.profile.name || data.profile.login;

        $("userAvatar").textContent =
            (data.profile.login || "P")
                .slice(0, 1)
                .toUpperCase();

        renderRepoList();

        $("projectName").textContent =
            "Choose a repository";

        $("projectDescription").textContent =
            `Showing ${data.repositories.length} most recently updated public repositories. ` +
            "Detailed checks run only when you open one.";

        $("scoreValue").textContent = "—";

        $("scoreStatus").textContent =
            "Select a repository";

        $("partialBanner").textContent = "";

        $("scoreNote").textContent =
            "Repository list loaded; detailed checks have not run yet.";

        $("scoreBreakdown").innerHTML =
            '<p class="muted">Open a repository to run its detailed checks.</p>';

        $("checklist").innerHTML =
            '<p class="muted">Detailed checks load when a repository is selected.</p>';

        $("fixList").innerHTML =
            '<p class="muted">Recommendations will appear after analysis.</p>';

        renderCompare();

        if (data.source === "snapshot") {
            $("updatedAt").textContent =
                `Cached report · ${safeDate(data.snapshot_updated_at)}`;

            $("lastAnalysed").textContent =
                `Cached · ${safeDate(data.snapshot_updated_at)}`;

            showToast(
                `Showing cached Poojitha-30-g profile · updated ${safeDate(data.snapshot_updated_at)}.`
            );
        } else if (data.profile_partial) {
            showToast(
                "Profile loaded, but some repository data could not be checked."
            );
        } else if (data.source === "stale-cache") {
            showToast(
                "Showing saved profile data while GitHub is unavailable."
            );
        } else {
            showToast(
                "Profile loaded. Open a recent repository to analyse it."
            );
        }

    } catch (error) {
        if (
            error.name !== "AbortError" &&
            version === state.requestVersion
        ) {
            showToast(error.message);
        }

    } finally {
        if (version === state.requestVersion) {
            button.disabled = false;

            button.innerHTML =
                'Analyse Profile <span>→</span>';
        }
    }
}

/* -------------------- Compare two repositories -------------------- */

async function compareSelected() {
    const first =
        $("compareRepoOne").value.trim();

    const second =
        $("compareRepoTwo").value.trim();

    if (!first || !second) {
        showToast(
            "Enter two public GitHub repository URLs or owner/repository names."
        );

        return;
    }

    if (first.toLowerCase() === second.toLowerCase()) {
        showToast(
            "Enter two different repositories to compare."
        );

        return;
    }

    const version = startNewView();

    const button = $("compareButton");

    button.disabled = true;
    button.textContent = "Comparing…";

    try {
        const data = await postJSON(
            "/api/compare",
            {
                repositories: [first, second]
            },
            version
        );

        if (!data || version !== state.requestVersion) {
            return;
        }

        state.comparison = data.repositories;

        data.repositories.forEach((item) => {
            state.reports[item.repository.full_name] = item;
        });

        renderCompare();

        showToast(
            "Comparison ready. Partial reports show their evidence coverage."
        );

    } catch (error) {
        if (
            error.name !== "AbortError" &&
            version === state.requestVersion
        ) {
            showToast(error.message);
        }

    } finally {
        if (version === state.requestVersion) {
            button.disabled = false;

            button.textContent =
                "Compare repositories →";
        }
    }
}

/* -------------------- Dashboard event listeners -------------------- */

$("analyseProfile").addEventListener(
    "click",
    analyseProfile
);

$("tryDemo").addEventListener(
    "click",
    loadDemo
);

$("profileInput").addEventListener(
    "keydown",
    (event) => {
        if (event.key === "Enter") {
            analyseProfile();
        }
    }
);

$("clearSearch").addEventListener(
    "click",
    () => {
        $("profileInput").value = "";
    }
);

$("sortRepos").addEventListener(
    "click",
    () => {
        state.sortRecent = !state.sortRecent;

        $("sortRepos").textContent =
            state.sortRecent
                ? "Sort: Recent ›"
                : "Sort: A–Z ›";

        renderRepoList();
    }
);

$("compareButton").addEventListener(
    "click",
    compareSelected
);

$("viewDetails").addEventListener(
    "click",
    () => {
        $("checklist").scrollIntoView({
            behavior: "smooth",
            block: "center"
        });
    }
);

$("allFixes").addEventListener(
    "click",
    () => {
        $("checklist").scrollIntoView({
            behavior: "smooth",
            block: "center"
        });
    }
);

$("shareReport").addEventListener(
    "click",
    async () => {
        const url =
            `${location.href.split("#")[0]}#report`;

        try {
            await navigator.clipboard.writeText(url);

            showToast("Dashboard link copied.");

        } catch (error) {
            showToast(url);
        }
    }
);

$("themeToggle").addEventListener(
    "click",
    () => {
        document.body.classList.toggle("dark");
    }
);

/* -------------------- Initial dashboard load -------------------- */

// Start with local demo data.
// The search field stays empty until someone enters a profile.

$("profileInput").value = "";

$("profileInput").setAttribute(
    "autocomplete",
    "off"
);

loadDemo();
