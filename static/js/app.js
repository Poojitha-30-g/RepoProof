const state = { profile: null, reports: {}, selected: null, chart: null, comparison: null, showAllFixes: false };
const $ = (id) => document.getElementById(id);

function toast(message) {
  const box = $("toast");
  if (!box) return;
  box.textContent = message;
  box.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => box.classList.remove("show"), 4200);
}
function safeDate(value) {
  if (!value) return "Date unavailable";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Date unavailable" :
    date.toLocaleDateString(undefined, {day:"numeric", month:"short", year:"numeric"});
}
function repoEmoji(repo) {
  const language = (repo.language || "").toLowerCase();
  return language === "python" ? "🐍" : language === "javascript" ? "🌱" : "📁";
}
function reportFor(name) { return state.reports[name]?.report; }
function scoreText(report) {
  return report?.score === null ? "Not enough data" :
    `${report.score}/100${report.partial ? " (partial)" : ""}`;
}
function resetDashboardPanels(message) {
  $("projectName").textContent = "Choose a repository";
  $("projectDescription").textContent = message;
  $("projectMeta").replaceChildren();
  $("scoreValue").textContent = "—";
  $("scoreGauge").style.background = "";
  $("scoreStatus").textContent = "Select a repository";
  $("partialBanner").textContent = "";
  $("scoreNote").textContent = "Repository list loaded; detailed checks have not run yet.";
  $("averageScore").textContent = "—";
  $("checksPassed").textContent = "—";
  $("checksAttention").textContent = "—";
  $("updatedAt").textContent = "Not analysed";
  $("lastAnalysed").textContent = "—";
  $("scoreBreakdown").innerHTML = '<p class="muted">Open a repository to run its detailed checks.</p>';
  $("checklist").innerHTML = '<p class="muted">Detailed checks load when a repository is selected.</p>';
  $("fixList").innerHTML = '<p class="muted">Recommendations will appear after analysis.</p>';
  $("commitTotal").textContent = "No report loaded";
  $("lastCommit").textContent = "No commit details available";
  if (state.chart) { state.chart.destroy(); state.chart = null; }
  renderCompare();
}
function renderRepoList() {
  const list = $("repoList");
  list.replaceChildren();
  const repos = [...(state.profile?.repositories || [])];
  repos.forEach(repo => {
    const report = reportFor(repo.full_name);
    const item = document.createElement("button");
    item.type = "button";
    item.className = "repo-item" + (state.selected === repo.full_name ? " selected" : "");
    const head = document.createElement("div");
    head.className = "repo-item-head";
    const icon = document.createElement("span"); icon.className = "repo-icon"; icon.textContent = repoEmoji(repo);
    const title = document.createElement("h4"); title.textContent = repo.name;
    const score = document.createElement("span"); score.className = "repo-score";
    score.textContent = report?.score == null ? "—" : report.score;
    const small = document.createElement("small"); small.textContent = "/100"; score.append(small);
    head.append(icon, title, score);
    const desc = document.createElement("p"); desc.textContent = repo.description || "No repository description added.";
    const meta = document.createElement("div"); meta.className = "repo-details";
    const stars = document.createElement("span");
    stars.textContent = `☆ ${repo.stargazers_count ?? "—"} · Updated ${safeDate(repo.updated_at)}`;
    const tag = document.createElement("span"); tag.className = "status-tag";
    tag.textContent = !report ? "Open to analyse" : report.partial ? "Partial report" :
      report.score == null ? "Not enough data" : report.score >= 60 ? "Good" : "Needs work";
    meta.append(stars, tag);
    item.append(head, desc, meta);
    item.addEventListener("click", () => selectRepository(repo.full_name));
    list.append(item);
  });
  $("repoCount").textContent = repos.length;
  $("repoBadge").textContent = repos.length;
}
function renderChart(activity) {
  if (typeof Chart === "undefined") return;

  if (state.chart) {
    state.chart.destroy();
    state.chart = null;
  }

  const dark = document.body.classList.contains("dark");
  const textColor = dark ? "#c5d2e3" : "#526176";
  const gridColor = dark ? "#34465f" : "#e7edf3";

  state.chart = new Chart($("activityChart"), {
    type: "bar",
    data: {
      labels: activity.labels || [],
      datasets: [{
        label: "Commits",
        data: activity.values || [],
        backgroundColor: dark ? "#27b8aa" : "#159f98",
        borderRadius: 5,
        maxBarThickness: 24,
        categoryPercentage: 0.58,
        barPercentage: 0.65
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: dark ? "#263850" : "#14213d",
          titleColor: "#ffffff",
          bodyColor: "#ffffff",
          padding: 10,
          displayColors: false
        }
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: {
            color: textColor,
            maxRotation: 0,
            autoSkip: true
          },
          border: { display: false }
        },
        y: {
          beginAtZero: true,
          ticks: {
            precision: 0,
            color: textColor
          },
          grid: { color: gridColor },
          border: { display: false }
        }
      }
    }
  });
}
function renderOverview(data) {
  const repo = data.repository, report = data.report;
  $("projectName").textContent = repo.name || repo.full_name;
  $("projectDescription").textContent = repo.description || "No description added yet.";
  $("projectIcon").textContent = repoEmoji(repo);
  $("projectMeta").replaceChildren();
  [repo.language || "Not specified", `☆ ${repo.stargazers_count ?? "—"}`,
    `⑂ ${repo.forks_count ?? "—"}`, repo.default_branch || "main",
    ...(repo.topics || []).slice(0,2)].forEach(value => {
      const tag = document.createElement("span"); tag.textContent = value; $("projectMeta").append(tag);
    });
  $("githubLink").href = repo.html_url || `https://github.com/${repo.full_name}`;
  const score = report.score;
  $("scoreValue").textContent = score == null ? "—" : score;
  $("scoreGauge").style.background = score == null ? "" :
    `conic-gradient(var(--teal) 0 ${score}%, #e5edf1 ${score}% 100%)`;
  $("scoreStatus").textContent = score == null ? "Not enough verified data" :
    report.partial ? "Partial report — provisional score" :
    score >= 80 ? "Strong readiness" : score >= 65 ? "Good — improvements available" :
    score >= 45 ? "In progress" : "Needs work";
  $("partialBanner").textContent = report.partial ?
    `⚠ ${report.unavailable_count} checks not checked · ${report.coverage_percent}% evidence coverage` : "";
  $("scoreNote").textContent = report.score_note || "";
  $("checksPassed").textContent = report.passed_count;
  $("checksAttention").textContent = report.needs_attention;
  $("updatedAt").textContent = data.source === "snapshot" ?
    `Snapshot · ${safeDate(state.profile?.snapshot_updated_at)}` : `Updated ${safeDate(repo.updated_at)}`;
  $("lastAnalysed").textContent = data.source === "demo" ? "Offline demo" :
    data.source === "stale-cache" ? "Saved fallback" : data.source === "cache" ? "Cached data" : "Live data";
  $("checkCount").textContent = `${report.checks.length} checks`;
  const scored = Object.values(state.reports).map(x => x.report).filter(x => x && x.score != null);
  $("averageScore").textContent = scored.length ?
    Math.round(scored.reduce((sum, item) => sum + item.score, 0) / scored.length) : "—";
  const groups = [
    ["README", c => c.key === "readme" || c.key.startsWith("readme_")],
    ["Live Demo", c => c.key === "homepage"], ["Deployment", c => c.key === "deployment"],
    ["Tests & CI", c => ["tests","ci"].includes(c.key)],
    ["Repository hygiene", c => ["license","gitignore","env_example"].includes(c.key)],
    ["Recent Activity", c => c.key === "activity"]
  ];
  $("scoreBreakdown").replaceChildren();
  groups.forEach(([label, predicate]) => {
    const checks = report.checks.filter(predicate); if (!checks.length) return;
    const earned = checks.reduce((n,c) => n + c.points, 0);
    const available = checks.filter(c => c.status !== "unavailable").reduce((n,c) => n + c.max_points, 0);
    const pct = available ? Math.round(earned / available * 100) : null;
    const row = document.createElement("div"); row.className = "break-row";
    const name = document.createElement("span"); name.textContent = label;
    const track = document.createElement("div"); track.className = "break-track";
    const fill = document.createElement("div"); fill.className = "break-fill" + (pct != null && pct < 60 ? " low" : "");
    fill.style.width = `${pct ?? 0}%`; track.append(fill);
    const value = document.createElement("span"); value.className = "break-value"; value.textContent = pct == null ? "Not checked" : `${pct}/100`;
    row.append(name, track, value); $("scoreBreakdown").append(row);
  });
  $("checklist").replaceChildren();
  report.checks.forEach(check => {
    const row = document.createElement("div"); row.className = "check-row";
    const symbol = document.createElement("span"); symbol.className = "check-symbol " + check.status;
    symbol.textContent = check.status === "passed" ? "✓" : check.status === "unavailable" ? "–" : "!";
    const label = document.createElement("span"); label.textContent = check.label + (check.status === "unavailable" ? " · " + check.detail : "");
    const points = document.createElement("span"); points.className = "check-points";
    points.textContent = check.status === "passed" ? `+${check.points}` : check.status === "unavailable" ? "Not checked" : "Missing";
    row.append(symbol, label, points); $("checklist").append(row);
  });
  const fixes = report.checks.filter(c => c.status === "missing");
  const visibleFixes = state.showAllFixes ? fixes : fixes.slice(0,3);
  $("fixList").replaceChildren();
  visibleFixes.forEach((fix, index) => {
    const row = document.createElement("div"); row.className = "fix-item";
    const title = document.createElement("b"); title.textContent = fix.label;
    const detail = document.createElement("p"); detail.textContent = fix.fix || fix.detail;
    const impact = document.createElement("span"); impact.className = "impact-tag";
    impact.textContent = index === 0 ? "High impact" : "Quick win";
    row.append(title, impact, detail); $("fixList").append(row);
  });
  $("allFixes").hidden = fixes.length <= 3;
  $("allFixes").textContent = state.showAllFixes ? "Show fewer recommendations ↑" : `View all ${fixes.length} recommendations →`;
  if (!fixes.length) $("fixList").textContent = report.unavailable_count ?
    "No confirmed missing items. Some checks could not be verified yet." : "All available checks passed.";
  const commits = data.commits || [];
  $("commitTotal").textContent = report.unavailable_count && !commits.length ?
    "Commit history not checked" : `${commits.length} recent commits shown`;
  $("lastCommit").textContent = commits[0]?.date ? `Last commit ${safeDate(commits[0].date)}` : "No commit details available";
  renderChart(data.activity || {labels:[], values:[]});
}
function renderCompare() {
  const grid = $("compareGrid"); grid.replaceChildren();
  if (!state.comparison) return;
  const [a,b] = state.comparison;
  const table = document.createElement("div"); table.className = "comparison-result";
  const title = document.createElement("h4"); title.textContent = "Side-by-side comparison"; table.append(title);
  const rows = [["Readiness score",scoreText(a.report),scoreText(b.report)],
    ["Evidence coverage",`${a.report.coverage_percent}%`,`${b.report.coverage_percent}%`],
    ["Checks passed",a.report.passed_count,b.report.passed_count],
    ["Missing checks",a.report.needs_attention,b.report.needs_attention],
    ["Not checked",a.report.unavailable_count,b.report.unavailable_count],
    ["Stars",a.repository.stargazers_count ?? "—",b.repository.stargazers_count ?? "—"],
    ["Forks",a.repository.forks_count ?? "—",b.repository.forks_count ?? "—"]];
  const head = document.createElement("div"); head.className = "comparison-row comparison-head";
  [ "Metric", a.repository.full_name, b.repository.full_name ].forEach(t => {const c=document.createElement("b");c.textContent=t;head.append(c);});
  table.append(head);
  rows.forEach(row => {const line=document.createElement("div");line.className="comparison-row";row.forEach(t=>{const c=document.createElement("span");c.textContent=t;line.append(c);});table.append(line);});
  grid.append(table);
}
async function post(url, payload) {
  const response = await fetch(url, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed.");
  return data;
}
async function selectRepository(fullName) {
  state.selected = fullName; renderRepoList();
  // Demo reports come from the same bundled source used by comparison. Never replace
  // their sample stars/forks/score with live GitHub data after a click.
  if (state.profile?.source === "demo" && state.reports[fullName]) {
    renderOverview(state.reports[fullName]); return;
  }
  $("projectName").textContent = "Loading repository checks…";
  try {
    const data = await post("/api/repository", {repository:fullName, refresh:state.profile?.source === "snapshot"});
    state.reports[fullName] = data; renderOverview(data); renderRepoList();
    if (data.report.partial) toast("Some checks could not be retrieved. Unavailable evidence is not scored as zero.");
  } catch (error) { toast(error.message); }
}
async function loadDemo() {
  try {
    const data = await (await fetch("/api/demo")).json();
    state.profile = {...data, source:"demo"}; state.reports = data.reports || {};
    state.comparison = null; state.selected = data.repositories[0]?.full_name || null; state.showAllFixes = false;
    $("userName").textContent = data.profile.login; $("userAvatar").textContent = "D";
    $("profileInput").value = ""; renderRepoList();
    if (state.selected) renderOverview(state.reports[state.selected]);
    toast("Offline demo loaded. No GitHub API calls were used.");
  } catch (error) { toast("Could not load demo data. Refresh the page and try again."); }
}
async function analyseProfile() {
  const query = $("profileInput").value.trim();
  if (!query) { toast("Enter a GitHub username or repository URL."); return; }
  const button = $("analyseProfile"); button.disabled = true; button.textContent = "Loading profile…";
  try {
    const data = await post("/api/profile", {query});
    // Replace all demo state at once, including comparison, chart and report panels.
    state.profile = data; state.reports = {}; state.comparison = null; state.selected = null; state.showAllFixes = false;
    $("userName").textContent = data.profile.name || data.profile.login;
    $("userAvatar").textContent = (data.profile.login || "P").slice(0,1).toUpperCase();
    renderRepoList();
    resetDashboardPanels(`Showing ${data.repositories.length} public repositories. Select one to analyse it.`);
    toast(data.refresh_unavailable ? "GitHub could not refresh the profile; showing the bundled fallback." :
      data.source === "snapshot" ? "Showing the bundled profile snapshot. Repository details refresh when opened." :
      "Profile loaded. Open a repository to analyse it.");
  } catch (error) { toast(error.message); }
  finally { button.disabled = false; button.innerHTML = "Analyse Profile <span>→</span>"; }
}
async function compareSelected() {
  const first=$("compareRepoOne").value.trim(), second=$("compareRepoTwo").value.trim();
  if (!first || !second) {toast("Enter two public GitHub repositories.");return;}
  const button=$("compareButton"); button.disabled=true; button.textContent="Comparing…";
  try {
    const data=await post("/api/compare",{repositories:[first,second]});
    state.comparison=data.repositories;
    data.repositories.forEach(item=>state.reports[item.repository.full_name]=item);
    renderCompare(); toast("Comparison ready.");
  } catch(error){toast(error.message);}
  finally{button.disabled=false;button.textContent="Compare repositories →";}
}
$("analyseProfile").addEventListener("click", analyseProfile);
$("tryDemo").addEventListener("click", loadDemo);
$("profileInput").addEventListener("keydown", e=>{if(e.key==="Enter")analyseProfile();});
$("clearSearch").addEventListener("click",()=>{$("profileInput").value="";});
$("compareButton").addEventListener("click",compareSelected);
$("viewDetails").addEventListener("click",()=>{
  const panel=$("scoreDetails"); panel.hidden=!panel.hidden;
  $("viewDetails").textContent=panel.hidden?"View details ›":"Hide details ↑";
  if(!panel.hidden) panel.scrollIntoView({behavior:"smooth",block:"nearest"});
});
$("allFixes").addEventListener("click",()=>{
  state.showAllFixes=!state.showAllFixes;
  if(state.selected && state.reports[state.selected]) renderOverview(state.reports[state.selected]);
  $("fixList").scrollIntoView({behavior:"smooth",block:"nearest"});
});
$("shareReport").addEventListener("click",async()=>{
  const url=location.href.split("#")[0]+"#report";
  try{await navigator.clipboard.writeText(url);toast("Dashboard link copied.");}catch(error){toast(url);}
});
$("themeToggle").addEventListener("click",()=>document.body.classList.toggle("dark"));
$("profileInput").value="";
loadDemo();
