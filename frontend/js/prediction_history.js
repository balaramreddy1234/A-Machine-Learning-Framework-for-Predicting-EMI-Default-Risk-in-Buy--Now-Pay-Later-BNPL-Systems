/**
 * BNPL EMI Default Risk Assessment System — Assessment History Controller
 * Fixes numeric ID serialization for bulk deletion & includes Medium-Risk counts.
 */

let allHistoryRecords = [];

document.addEventListener("DOMContentLoaded", () => {
  AppShell.init({
    active: "history",
    title: "Assessment History",
    subtitle: "Review, filter, inspect, and manage all saved risk evaluations",
    icon: "history"
  });
  fetchHistory();
});

async function fetchHistory() {
  try {
    const res = await fetch("/user/prediction-history", { credentials: "same-origin" });
    if (res.status === 401) {
      window.location.href = "/pages/login.html";
      return;
    }
    const data = await res.json();
    allHistoryRecords = Array.isArray(data) ? data : [];
    updateHistoryKpis();
    renderHistoryTable();
  } catch (err) {
    console.error("History load error:", err);
    AppShell.showToast("Failed to load assessment history.", "error");
  }
}

function updateHistoryKpis() {
  const stats = AppShell.computePortfolioStats(allHistoryRecords);
  document.getElementById("histTotalProfiles").textContent = stats.totalProfiles.toLocaleString("en-IN");
  document.getElementById("histTotalRuns").textContent = `${allHistoryRecords.length} saved run${allHistoryRecords.length !== 1 ? "s" : ""}`;
  document.getElementById("histHighCount").textContent = stats.high.toLocaleString("en-IN");
  document.getElementById("histMedCount").textContent = stats.medium.toLocaleString("en-IN");
  document.getElementById("histLowCount").textContent = stats.low.toLocaleString("en-IN");
}

function renderHistoryTable() {
  const tbody = document.getElementById("historyBody");
  const wrap = document.getElementById("historyTableWrap");
  const noData = document.getElementById("noData");
  const emptyTitle = document.getElementById("historyEmptyTitle");
  const emptyDesc = document.getElementById("historyEmptyDesc");
  const enableDeleteBtn = document.getElementById("enableDeleteBtn");
  const subtitle = document.getElementById("historySubtitle");

  const query = (document.getElementById("historySearch")?.value || "").toLowerCase().trim();
  const sourceFilter = document.getElementById("historySourceFilter")?.value || "all";
  const riskFilter = document.getElementById("historyRiskFilter")?.value || "all";

  const filtered = allHistoryRecords.filter(item => {
    const isManual = item.type === "manual";
    if (sourceFilter === "manual" && !isManual) return false;
    if (sourceFilter === "batch" && isManual) return false;

    const tier = AppShell.getRecordRiskTier(item);
    if (riskFilter !== "all" && tier !== riskFilter) return false;

    if (!query) return true;
    const hay = `${item.created_at || ""} ${item.filename || ""} ${item.income || ""} ${item.risk || ""} ${item.type || ""}`.toLowerCase();
    return hay.includes(query);
  });

  window._filteredHistoryRecords = filtered;

  if (subtitle) {
    subtitle.textContent = allHistoryRecords.length
      ? `Showing ${filtered.length} of ${allHistoryRecords.length} saved assessments`
      : "Complete log of individual and batch portfolio evaluations";
  }

  if (filtered.length === 0) {
    wrap.hidden = true;
    noData.hidden = false;
    tbody.innerHTML = "";
    if (allHistoryRecords.length > 0) {
      emptyTitle.textContent = "No matching assessments";
      emptyDesc.textContent = "Adjust your search or filter criteria to see saved records.";
    } else {
      emptyTitle.textContent = "No history found";
      emptyDesc.textContent = "You haven't performed any risk assessments yet.";
      if (enableDeleteBtn) enableDeleteBtn.style.display = "none";
    }
    return;
  }

  wrap.hidden = false;
  noData.hidden = true;
  if (enableDeleteBtn && document.getElementById("historyTable")?.classList.contains("delete-mode-off")) {
    enableDeleteBtn.style.display = "inline-flex";
  }

  tbody.innerHTML = filtered.map((item, idx) => {
    const isManual = item.type === "manual";
    const tier = AppShell.getRecordRiskTier(item);
    const medCount = AppShell.getBatchMediumCount(item);

    const typeBadge = isManual
      ? `<span class="badge badge-info">Individual</span>`
      : `<span class="badge badge-neutral">Batch</span>`;

    const primaryDetail = isManual
      ? `<strong>₹${Number(item.income || 0).toLocaleString("en-IN")}</strong><div style="font-size:11.5px;color:var(--text-muted);">CIBIL ${Math.round(Number(item.credit || 0)) || "N/A"} · EMI ₹${Number(item.emi || 0).toLocaleString("en-IN")}</div>`
      : `<strong>${AppShell.escapeHtml(item.filename || "Batch Upload")}</strong><div style="font-size:11.5px;color:var(--text-muted);">${Number(item.total || 0).toLocaleString("en-IN")} profiles scored</div>`;

    let outcomeHtml = "";
    if (isManual) {
      const cls = tier === "high" ? "badge-high" : (tier === "med" ? "badge-med" : "badge-low");
      const label = tier === "high" ? "High Risk" : (tier === "med" ? "Medium Risk" : "Low Risk");
      outcomeHtml = `<span class="badge ${cls}">${label}</span>`;
    } else {
      outcomeHtml = `
        <div style="display:flex; gap:5px; flex-wrap:wrap;">
          <span class="badge badge-low" style="padding:3px 8px; font-size:11px;">L: ${item.low}</span>
          <span class="badge badge-med" style="padding:3px 8px; font-size:11px;">M: ${medCount}</span>
          <span class="badge badge-high" style="padding:3px 8px; font-size:11px;">H: ${item.high}</span>
        </div>
      `;
    }

    const metricHtml = isManual
      ? `<strong>${(Number(item.probability || 0) * 100).toFixed(1)}%</strong><div style="font-size:11px;color:var(--text-muted);">Default prob.</div>`
      : `<strong>${Number(item.total || 0).toLocaleString("en-IN")}</strong><div style="font-size:11px;color:var(--text-muted);">Total rows</div>`;

    const pdfBtn = item.report
      ? `<a href="/download-report/${encodeURIComponent(item.report)}" target="_blank" class="btn-pdf-sm">PDF</a>`
      : "";

    return `
      <tr id="row-${item.id}">
        <td class="checkbox-col" style="text-align:center;">
          <input type="checkbox" class="delete-checkbox" value="${item.id}" onchange="updateBtnState()" style="cursor:pointer;">
        </td>
        <td style="white-space:nowrap; font-size:13px; color:var(--text-secondary);">${AppShell.escapeHtml(item.created_at || "N/A")}</td>
        <td>${typeBadge}</td>
        <td>${primaryDetail}</td>
        <td>${outcomeHtml}</td>
        <td>${metricHtml}</td>
        <td style="text-align:right;">
          <div class="action-group">
            <button type="button" class="btn-view" onclick="openHistoryDetails(${idx})">${AppShell.ICONS.eye}<span>View</span></button>
            ${pdfBtn}
          </div>
        </td>
      </tr>
    `;
  }).join("");
}

function openHistoryDetails(idx) {
  const list = window._filteredHistoryRecords || [];
  if (list[idx]) AppShell.openAssessmentModal(list[idx]);
}

function enterDeleteMode() {
  const table = document.getElementById("historyTable");
  if (!table) return;
  table.classList.remove("delete-mode-off");
  table.classList.add("delete-mode-on");
  document.getElementById("enableDeleteBtn").style.display = "none";
  document.getElementById("bulkDeleteBtn").style.display = "inline-flex";
  document.getElementById("cancelDeleteBtn").style.display = "inline-flex";
  updateBtnState();
}

function exitDeleteMode() {
  const table = document.getElementById("historyTable");
  if (!table) return;
  table.classList.remove("delete-mode-on");
  table.classList.add("delete-mode-off");
  const selectAll = document.getElementById("selectAll");
  if (selectAll) selectAll.checked = false;
  document.querySelectorAll(".delete-checkbox").forEach(cb => cb.checked = false);
  document.getElementById("enableDeleteBtn").style.display = "inline-flex";
  document.getElementById("bulkDeleteBtn").style.display = "none";
  document.getElementById("cancelDeleteBtn").style.display = "none";
}

function toggleAll(source) {
  document.querySelectorAll(".delete-checkbox").forEach(cb => cb.checked = source.checked);
  updateBtnState();
}

function updateBtnState() {
  const count = document.querySelectorAll(".delete-checkbox:checked").length;
  const btn = document.getElementById("bulkDeleteBtn");
  if (!btn) return;
  btn.textContent = count > 0 ? `Confirm Delete (${count})` : "Confirm Delete";
  btn.disabled = count === 0;
  btn.style.opacity = count > 0 ? "1" : "0.5";
}

async function deleteSelected() {
  const selectedIds = Array.from(document.querySelectorAll(".delete-checkbox:checked"))
    .map(cb => Number(cb.value))
    .filter(id => Number.isInteger(id) && id > 0);

  if (!selectedIds.length) return;
  if (!confirm(`Permanently delete ${selectedIds.length} record${selectedIds.length > 1 ? "s" : ""}?`)) return;

  const btn = document.getElementById("bulkDeleteBtn");
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner"></span> Deleting...`;

  try {
    const res = await fetch("/user/delete-history", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ids: selectedIds })
    });
    const result = await res.json();
    if (result.success) {
      allHistoryRecords = allHistoryRecords.filter(r => !selectedIds.includes(r.id));
      exitDeleteMode();
      updateHistoryKpis();
      renderHistoryTable();
      AppShell.showToast(`Deleted ${selectedIds.length} record(s).`, "success");
    } else {
      AppShell.showToast(result.error || "Could not delete records.", "error");
    }
  } catch (err) {
    console.error(err);
    AppShell.showToast("Server error while deleting records.", "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Confirm Delete";
  }
}
