const $ = (id) => document.getElementById(id);
const state = { report: null, filter: "all", busy: false };

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[char]);
}
function safeHref(value) {
  try {
    const url = new URL(String(value));
    return ["https:", "http:"].includes(url.protocol) ? url.href : null;
  } catch { return null; }
}
function setHealth(text, mode) {
  const el = $("health");
  el.className = "health-pill " + mode;
  el.innerHTML = "<i></i>" + escapeHtml(text);
}
async function checkHealth() {
  try {
    const response = await fetch("/health", { headers: { "Accept": "application/json" } });
    if (!response.ok) throw new Error("Health check failed");
    const data = await response.json();
    if (data.tavily_configured && data.bifrost_configured) {
      setHealth("Search + AI connected", "ready");
    } else if (data.tavily_configured) {
      setHealth("Search ready · AI unavailable", "partial");
    } else {
      setHealth("Provider setup required", "down");
    }
  } catch {
    setHealth("Service unavailable", "down");
  }
}
function setBusy(busy) {
  state.busy = busy;
  $("verify").disabled = busy;
  $("verify").innerHTML = busy
    ? "<span>Investigating evidence…</span><span aria-hidden='true'>◌</span>"
    : "<span>Run evidence analysis</span><span aria-hidden='true'>→</span>";
}
function verdictLabel(verdict) {
  return ({ supported: "Supported", contradicted: "Contradicted",
    potentially_stale: "Potentially stale", inconclusive: "Inconclusive" })[verdict] || "Inconclusive";
}
function renderSummary(report) {
  const counts = report.verdict_counts || {};
  const stats = [
    ["CLAIMS", report.claim_count ?? 0],
    ["SUPPORTED", counts.supported ?? 0],
    ["CONTRADICTED", counts.contradicted ?? 0],
    ["NEEDS REVIEW", report.review_required_count ?? 0]
  ];
  $("reportSummary").innerHTML = stats.map(([label, value]) =>
    '<div class="summary-stat"><strong>' + escapeHtml(value) + '</strong><span>' + label + '</span></div>'
  ).join("");
}
function renderEvidence(evidence, assessments) {
  if (!evidence.length) return '<div class="no-evidence">No usable source passages were returned. This claim cannot be assessed from the current search.</div>';
  const mapping = new Map((assessments || []).map((item) => [item.evidence_id, item]));
  return evidence.map((source) => {
    const assessment = mapping.get(source.evidence_id);
    const relation = assessment?.relation || "unmapped";
    const href = safeHref(source.url);
    const title = escapeHtml(source.title || source.domain || "Untitled source");
    const link = href
      ? '<a href="' + escapeHtml(href) + '" target="_blank" rel="noopener noreferrer">' + title + ' ↗</a>'
      : '<span>' + title + '</span>';
    return '<div class="evidence-item">' +
      '<div class="evidence-line"><span class="evidence-id">' + escapeHtml(source.evidence_id || "SOURCE") + '</span>' +
      '<span class="evidence-relation ' + escapeHtml(relation) + '">' + escapeHtml(relation.replaceAll("_", " ")) + '</span></div>' +
      '<div>' + link + '<span class="evidence-domain">' + escapeHtml(source.domain || "domain unavailable") + '</span></div>' +
      '<p class="evidence-snippet">' + escapeHtml(source.snippet || "No text snippet was supplied by the search provider.") + '</p>' +
      (assessment?.explanation ? '<p class="evidence-explanation">' + escapeHtml(assessment.explanation) + '</p>' : '') +
      '<div class="evidence-meta"><span>Type: ' + escapeHtml((source.source_authority || "unclassified").replaceAll("_", " ")) +
      '</span><span>Published: ' + escapeHtml(source.published_date || "Unknown") +
      '</span><span>Retrieved: ' + escapeHtml(source.retrieved_at || "Unknown") + '</span></div></div>';
  }).join("");
}
function renderClaim(claim, index) {
  const verdict = claim.verdict || "inconclusive";
  const coverage = claim.source_coverage || {};
  const evidence = Array.isArray(claim.evidence) ? claim.evidence : [];
  const assessments = Array.isArray(claim.evidence_assessments) ? claim.evidence_assessments : [];
  const chips = [
    "Assessment: " + (claim.assessment_status || "unknown").replaceAll("_", " "),
    "Domains: " + (coverage.independent_domain_count ?? 0),
    "Temporal: " + (claim.temporal_sensitivity || "unknown").replaceAll("_", " "),
    claim.review_required ? "Human review recommended" : "Evidence mapped"
  ];
  if (claim.freshness_score != null) chips.push("Freshness estimate: " + claim.freshness_score + "/100 · uncalibrated");
  return '<article class="claim-card" data-verdict="' + escapeHtml(verdict) + '">' +
    '<div class="claim-top"><div><div class="claim-number">CLAIM ' + String(index + 1).padStart(2, "0") + '</div>' +
    '<div class="claim-text">' + escapeHtml(claim.claim) + '</div></div>' +
    '<span class="verdict ' + escapeHtml(verdict) + '">' + escapeHtml(verdictLabel(verdict)) + '</span></div>' +
    '<div class="claim-details">' + chips.map((chip) => '<span class="meta-chip">' + escapeHtml(chip) + '</span>').join("") + '</div>' +
    '<p class="claim-rationale">' + escapeHtml(claim.rationale || "No model rationale is available. Review the source passages directly.") + '</p>' +
    '<div class="evidence-heading"><span>PASSAGE-LEVEL EVIDENCE MAP</span><small>' + evidence.length + ' sources · ' +
    (coverage.independent_domain_count ?? 0) + ' distinct domains</small></div>' +
    renderEvidence(evidence, assessments) +
    (coverage.coverage_note ? '<div class="no-evidence">' + escapeHtml(coverage.coverage_note) + '</div>' : '') +
    '</article>';
}
function applyFilter() {
  document.querySelectorAll(".claim-card").forEach((card) => {
    card.hidden = state.filter !== "all" && card.dataset.verdict !== state.filter;
  });
  document.querySelectorAll(".filter-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.filter === state.filter);
    button.setAttribute("aria-pressed", String(button.dataset.filter === state.filter));
  });
}
function renderReport(report) {
  state.report = report;
  renderSummary(report);
  $("claims").innerHTML = (report.claims || []).map(renderClaim).join("");
  $("warning").textContent = report.assessment_warning || "Search results and model assessments are not guarantees of truth. Review source context and dates.";
  $("report").hidden = false;
  $("empty").hidden = true;
  $("error").hidden = true;
  state.filter = "all";
  applyFilter();
}
async function verify() {
  const answer = $("answer").value.trim();
  if (!answer) {
    $("error").textContent = "Paste an AI-generated answer before starting verification.";
    $("error").hidden = false;
    return;
  }
  setBusy(true);
  $("error").hidden = true;
  try {
    const response = await fetch("/api/v1/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify({ answer, max_results_per_claim: Number($("max").value) })
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || "Verification could not be completed.");
    renderReport(payload);
  } catch (error) {
    $("error").textContent = error instanceof Error ? error.message : "Unexpected verification error.";
    $("error").hidden = false;
    $("report").hidden = true;
    $("empty").hidden = false;
  } finally {
    setBusy(false);
  }
}
$("answer").addEventListener("input", () => {
  $("charCount").textContent = $("answer").value.length.toLocaleString() + " / 20,000 characters";
});
$("demo").addEventListener("click", () => {
  $("answer").value = "Node.js 18 is currently supported and receives security updates.";
  $("answer").dispatchEvent(new Event("input"));
  $("answer").focus();
});
$("clear").addEventListener("click", () => {
  $("answer").value = "";
  $("answer").dispatchEvent(new Event("input"));
  $("answer").focus();
});
$("verify").addEventListener("click", verify);
$("filters").addEventListener("click", (event) => {
  const button = event.target.closest("button[data-filter]");
  if (!button) return;
  state.filter = button.dataset.filter;
  applyFilter();
});
$("export").addEventListener("click", () => {
  if (!state.report) return;
  const blob = new Blob([JSON.stringify(state.report, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "verifact-evidence-report.json";
  anchor.click();
  URL.revokeObjectURL(url);
});
checkHealth();
