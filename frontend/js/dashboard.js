/**
 * BNPL EMI Default Risk Assessment System — Dashboard Controller
 * Uses 100% live calculated metrics from /user/prediction-history.
 */

let allRecords = [];
let activeRange = "all";
let gaugeMode = "portfolio";

document.addEventListener("DOMContentLoaded", () => {
  AppShell.init({
    active: "dashboard",
    title: "BNPL EMI Default Risk Assessment System",
    subtitle: "Check your EMI default risk with data-driven insights",
    icon: "card"
  });
  fetchDashboardData();
});

async function fetchDashboardData() {
  try {
    const res = await fetch("/user/prediction-history", { credentials: "same-origin" });
    if (res.status === 401) {
      window.location.href = "/pages/login.html";
      return;
    }
    const data = await res.json();
    allRecords = Array.isArray(data) ? data : [];
    renderDashboard();
  } catch (err) {
    console.error("Failed to load dashboard data:", err);
    AppShell.showToast("Unable to load dashboard records.", "error");
  }
}

function setDashboardRange(range) {
  activeRange = range;
  document.querySelectorAll(".filter-pill").forEach(btn => {
    btn.classList.toggle("active", btn.dataset.range === range);
  });
  renderDashboard();
}

function setGaugeMode(mode) {
  gaugeMode = mode;
  document.getElementById("gaugeModePortfolio")?.classList.toggle("active", mode === "portfolio");
  document.getElementById("gaugeModeLatest")?.classList.toggle("active", mode === "latest");
  const filtered = AppShell.filterRecordsByRange(allRecords, activeRange);
  const stats = AppShell.computePortfolioStats(filtered);
  renderGauge(filtered, stats);
}

function renderDashboard() {
  const filtered = AppShell.filterRecordsByRange(allRecords, activeRange);
  const stats = AppShell.computePortfolioStats(filtered);

  // 1. Update 4 KPI Cards
  setText("metricAssessments", stats.totalProfiles.toLocaleString("en-IN"));
  setText("metricHighRisk", stats.high.toLocaleString("en-IN"));
  setText("metricMediumRisk", stats.medium.toLocaleString("en-IN"));
  setText("metricLowRisk", stats.low.toLocaleString("en-IN"));

  const total = stats.totalProfiles;
  setText("metricAssessmentsNote", `${stats.manuals} individual · ${stats.batches} batch`);
  setText("metricHighNote", total ? `${Math.round((stats.high / total) * 100)}% of assessed` : "Probability ≥ 70%");
  setText("metricMedNote", total ? `${Math.round((stats.medium / total) * 100)}% of assessed` : "Probability 30%–70%");
  setText("metricLowNote", total ? `${Math.round((stats.low / total) * 100)}% of assessed` : "Probability < 30%");

  // 2. Render Recent Assessments Table
  renderRecentTable(filtered);

  // 3. Render Risk Probability Gauge
  renderGauge(filtered, stats);

  // 4. Render Interactive Donut Chart (Low Green / Med Amber / High Red)
  AppShell.renderDonutChart("dashboardDonutChart", {
    low: stats.low,
    medium: stats.medium,
    high: stats.high
  }, { centerLabel: "Profiles" });

  setText(
    "donutSummaryNote",
    total
      ? `${stats.low} low · ${stats.medium} medium · ${stats.high} high risk`
      : "Hover segments for exact counts & shares"
  );

  // 5. Render Actionable Insights
  renderInsights(filtered, stats);
}

function renderGauge(filtered, stats) {
  if (gaugeMode === "latest") {
    const latestManual = filtered.find(r => r.type === "manual") || allRecords.find(r => r.type === "manual");
    if (!latestManual) {
      AppShell.renderRiskGauge("dashboardRiskGauge", 0, {
        empty: true,
        caption: "Latest Individual",
        description: "No individual assessment recorded yet. Run one to view its probability."
      });
      return;
    }
    const probPct = Math.round(Number(latestManual.probability || 0) * 100);
    AppShell.renderRiskGauge("dashboardRiskGauge", probPct, {
      caption: "Latest Individual",
      description: `Individual check (${latestManual.created_at}): ${(Number(latestManual.probability || 0) * 100).toFixed(1)}% default probability.`
    });
    return;
  }

  if (stats.totalProfiles === 0) {
    AppShell.renderRiskGauge("dashboardRiskGauge", 0, {
      empty: true,
      caption: "Overall Risk Score",
      description: "No assessments in this timeframe yet."
    });
    return;
  }

  const desc = stats.high > 0
    ? `${stats.high} high-risk and ${stats.medium} medium-risk profile${stats.medium === 1 ? "" : "s"} require attention.`
    : stats.medium > 0
      ? `${stats.medium} medium-risk profile${stats.medium === 1 ? "" : "s"} under monitoring; zero high-risk flags.`
      : `All ${stats.low} assessed profile${stats.low === 1 ? "" : "s"} fall within safe low-risk thresholds.`;

  AppShell.renderRiskGauge("dashboardRiskGauge", stats.weightedRiskScore, {
    caption: "Overall Risk Score",
    description: desc
  });
}

function renderRecentTable(records) {
  const tableWrap = document.getElementById("recentTableWrap");
  const tbody = document.getElementById("recentAssessmentsBody");
  const emptyState = document.getElementById("recentEmptyState");
  const emptyTitle = document.getElementById("emptyStateTitle");
  const emptyDesc = document.getElementById("emptyStateDesc");
  const resetBtn = document.getElementById("emptyResetFilterBtn");
  if (!tbody || !emptyState || !tableWrap) return;

  // CRITICAL FIX: Never show "No assessments yet" if records exist in the database
  if (records.length === 0) {
    tableWrap.hidden = true;
    emptyState.hidden = false;
    tbody.innerHTML = "";
    if (allRecords.length > 0) {
      emptyTitle.textContent = "No assessments in this timeframe";
      emptyDesc.textContent = `You have ${allRecords.length} saved assessment record${allRecords.length > 1 ? "s" : ""} outside the selected range.`;
      if (resetBtn) resetBtn.hidden = false;
    } else {
      emptyTitle.textContent = "No assessments yet";
      emptyDesc.textContent = "Run an individual assessment or upload a batch CSV to start tracking portfolio risk.";
      if (resetBtn) resetBtn.hidden = true;
    }
    return;
  }

  tableWrap.hidden = false;
  emptyState.hidden = true;

  const recent = records.slice(0, 5);
  window._dashboardRecentRecords = recent;

  tbody.innerHTML = recent.map((record, index) => {
    const isBatch = record.type !== "manual";
    const tier = AppShell.getRecordRiskTier(record);
    const medCount = AppShell.getBatchMediumCount(record);

    const detail = isBatch
      ? AppShell.escapeHtml(record.filename || "Batch CSV Upload")
      : `Income ₹${Number(record.income || 0).toLocaleString("en-IN")} · CIBIL ${Math.round(Number(record.credit || 0)) || "N/A"}`;

    let resultBadgeHtml = "";
    if (isBatch) {
      if (Number(record.high || 0) > 0) {
        resultBadgeHtml = `<span class="badge badge-high">${record.high} high risk</span>`;
      } else if (medCount > 0) {
        resultBadgeHtml = `<span class="badge badge-med">${medCount} medium risk</span>`;
      } else {
        resultBadgeHtml = `<span class="badge badge-low">${record.low} low risk</span>`;
      }
    } else {
      const cls = tier === "high" ? "badge-high" : (tier === "med" ? "badge-med" : "badge-low");
      const text = tier === "high" ? "High risk" : (tier === "med" ? "Medium risk" : "Low risk");
      resultBadgeHtml = `<span class="badge ${cls}">${text}</span>`;
    }

    const levelLabel = tier === "high" ? "High" : (tier === "med" ? "Medium" : "Low");
    const levelIcon = tier === "low" ? AppShell.ICONS.check : AppShell.ICONS.alert;
    const levelHtml = `<span class="risk-indicator ${tier}">${levelIcon}<span>${levelLabel}</span></span>`;

    const metricHtml = isBatch
      ? `<span class="confidence-cell">${Number(record.total || 0).toLocaleString("en-IN")} profiles</span><span class="confidence-sub">L:${record.low} · M:${medCount} · H:${record.high}</span>`
      : `<span class="confidence-cell">${(Number(record.probability || 0) * 100).toFixed(1)}%</span><span class="confidence-sub">Default prob.</span>`;

    return `
      <tr>
        <td class="row-num">${index + 1}</td>
        <td>
          <div class="type-cell">
            <span class="type-dot ${isBatch ? "batch" : "manual"}"></span>
            <div>
              <span>${isBatch ? "Portfolio batch" : "Individual assessment"}</span>
              <span class="type-sub" title="${detail}">${detail}</span>
            </div>
          </div>
        </td>
        <td class="timestamp-cell">${AppShell.escapeHtml(record.created_at || "N/A")}</td>
        <td>${resultBadgeHtml}</td>
        <td>${levelHtml}</td>
        <td>${metricHtml}</td>
        <td style="text-align:right;">
          <button type="button" class="btn-view" onclick="viewRecentRecord(${index})">
            ${AppShell.ICONS.eye}
            <span>View</span>
          </button>
        </td>
      </tr>
    `;
  }).join("");
}

function viewRecentRecord(idx) {
  const list = window._dashboardRecentRecords || [];
  if (list[idx]) {
    AppShell.openAssessmentModal(list[idx]);
  }
}

function renderInsights(filtered, stats) {
  const container = document.getElementById("dashboardInsights");
  if (!container) return;

  const insights = AppShell.generatePortfolioInsights(filtered, stats);
  container.innerHTML = insights.map(item => {
    const iconSvg = item.type === "success"
      ? AppShell.ICONS.check
      : (item.type === "info" ? AppShell.ICONS.info : AppShell.ICONS.alert);
    return `
      <div class="insight-item">
        <span class="insight-icon ${item.type}">${iconSvg}</span>
        <div class="insight-text">${item.html}</div>
      </div>
    `;
  }).join("");
}

function setText(id, value) {
  const el = document.getElementById(id);
  if (el) el.textContent = value;
}
