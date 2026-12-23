/**
 * BNPL EMI Default Risk Assessment System — Batch Portfolio Review Controller
 * Uses unchanged /upload, /api/download-detailed-pdf, and /generate-batch-master-pdf endpoints.
 */

let lastUploadedMembers = [];
let activeDatasetName = "";

document.addEventListener("DOMContentLoaded", () => {
  AppShell.init({
    active: "upload",
    title: "Batch Portfolio Review",
    subtitle: "Upload a CSV or PDF portfolio to score accounts and export risk reports",
    icon: "batch"
  });

  bindDropzone();
});

function bindDropzone() {
  const dropzone = document.getElementById("dropzone");
  const input = document.getElementById("fileInput");
  if (!dropzone || !input) return;

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });

  dropzone.addEventListener("dragleave", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
  });

  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      input.files = e.dataTransfer.files;
      handleFileSelect();
    }
  });
}

function showBatchError(msg) {
  const box = document.getElementById("batchErrorBox");
  if (box) {
    box.textContent = msg;
    box.hidden = false;
  }
  AppShell.showToast(msg, "error");
}

function clearBatchError() {
  const box = document.getElementById("batchErrorBox");
  if (box) {
    box.textContent = "";
    box.hidden = true;
  }
}

function handleFileSelect() {
  const fileInput = document.getElementById("fileInput");
  const chip = document.getElementById("selectedFileChip");
  const submitBtn = document.getElementById("uploadSubmitBtn");
  clearBatchError();

  if (fileInput && fileInput.files.length > 0) {
    const file = fileInput.files[0];
    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".csv") && !lower.endsWith(".pdf")) {
      showBatchError("Unsupported file format. Please select a .csv or .pdf file.");
      fileInput.value = "";
      chip.hidden = true;
      submitBtn.disabled = true;
      return;
    }
    if (file.size > 16 * 1024 * 1024) {
      showBatchError("File exceeds the 16 MB upload limit.");
      fileInput.value = "";
      chip.hidden = true;
      submitBtn.disabled = true;
      return;
    }
    activeDatasetName = file.name;
    const sizeKb = (file.size / 1024).toFixed(1);
    chip.textContent = `📄 ${file.name} (${sizeKb} KB)`;
    chip.hidden = false;
    submitBtn.disabled = false;
  } else {
    chip.hidden = true;
    submitBtn.disabled = true;
  }
}

function classifyMemberTier(prob) {
  if (prob >= 0.7) return "high";
  if (prob >= 0.3) return "med";
  return "low";
}

function downloadCsvTemplate() {
  const csv = [
    "name,income,loan,emi,tenure,ontime,delays,credit",
    "Ananya Sharma,75000,220000,8500,36,24,0,785",
    "Rohan Verma,42000,280000,14500,24,10,3,655",
    "Karthik Reddy,26000,260000,17500,18,2,7,540"
  ].join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "bnpl_batch_template.csv";
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

async function upload() {
  const fileInput = document.getElementById("fileInput");
  const loadingEl = document.getElementById("batchLoading");
  const resultsEl = document.getElementById("batchResultsArea");
  const submitBtn = document.getElementById("uploadSubmitBtn");

  if (!fileInput || !fileInput.files[0]) {
    showBatchError("Please select a CSV or PDF file first.");
    return;
  }

  clearBatchError();
  loadingEl.hidden = false;
  resultsEl.hidden = true;
  submitBtn.disabled = true;
  submitBtn.innerHTML = `<span class="spinner"></span> Analyzing...`;

  const formData = new FormData();
  formData.append("file", fileInput.files[0]);

  try {
    const res = await fetch("/upload", {
      method: "POST",
      credentials: "same-origin",
      body: formData
    });

    if (res.status === 401) {
      window.location.href = "/pages/login.html";
      return;
    }

    const rawText = await res.text();
    let data = null;
    try {
      data = JSON.parse(rawText);
    } catch {
      showBatchError(`Server returned an unexpected response (HTTP ${res.status}). Please try again.`);
      return;
    }

    if (!res.ok || !data || !data.success) {
      showBatchError((data && data.error) || `Failed to process uploaded file (HTTP ${res.status}).`);
      return;
    }

    const tagMembers = (arr, tier) => (arr || []).map((m, idx) => ({
      ...m,
      name: m.name || m.Name || `Member ${idx + 1}`,
      _tier: tier
    }));

    lastUploadedMembers = [
      ...tagMembers(data.declined_members, "high"),
      ...tagMembers(data.pending_members, "med"),
      ...tagMembers(data.eligible_members, "low")
    ];

    const total = Number(data.total || lastUploadedMembers.length);
    const high = Number(data.high_risk || 0);
    const med = Number(data.medium_risk || 0);
    const low = Number(data.low_risk || 0);

    document.getElementById("batchTotalCount").textContent = total.toLocaleString("en-IN");
    document.getElementById("batchHighCount").textContent = high.toLocaleString("en-IN");
    document.getElementById("batchMedCount").textContent = med.toLocaleString("en-IN");
    document.getElementById("batchLowCount").textContent = low.toLocaleString("en-IN");
    document.getElementById("batchFileLabel").textContent = activeDatasetName || "Uploaded dataset";

    document.getElementById("batchHighPct").textContent = total ? `${Math.round((high / total) * 100)}% of batch` : "0%";
    document.getElementById("batchMedPct").textContent = total ? `${Math.round((med / total) * 100)}% of batch` : "0%";
    document.getElementById("batchLowPct").textContent = total ? `${Math.round((low / total) * 100)}% of batch` : "0%";

    resultsEl.hidden = false;

    AppShell.renderDonutChart("batchDonutChart", { low, medium: med, high }, { centerLabel: "Accounts" });

    const score = total ? Math.round(((low * 15) + (med * 50) + (high * 85)) / total) : 0;
    AppShell.renderRiskGauge("batchRiskGauge", score, {
      caption: "Batch Risk Index",
      empty: total === 0,
      description: `${high} high-risk, ${med} medium-risk, and ${low} low-risk accounts identified.`
    });

    renderBatchTable();
    AppShell.showToast(`Batch analysis complete (${total} accounts).`, "success");
    resultsEl.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (err) {
    console.error("Batch upload error:", err);
    showBatchError(`Batch analysis error: ${err && err.message ? err.message : "Could not reach server."}`);
  } finally {
    loadingEl.hidden = true;
    submitBtn.disabled = false;
    submitBtn.textContent = "Run Batch Risk Analysis";
  }
}

function renderBatchTable() {
  const tbody = document.getElementById("batchResultsBody");
  const subtitle = document.getElementById("batchTableSubtitle");
  const q = (document.getElementById("memberSearch")?.value || "").toLowerCase().trim();
  const tierFilter = document.getElementById("categoryFilter")?.value || "all";
  if (!tbody) return;

  const filtered = lastUploadedMembers.filter(m => {
    const tier = m._tier || classifyMemberTier(Number(m.probability || 0));
    if (tierFilter !== "all" && tier !== tierFilter) return false;
    if (!q) return true;
    const hay = `${m.name || ""} ${m.credit || ""} ${m.income || ""} ${m.loan || ""} ${m.emi || ""}`.toLowerCase();
    return hay.includes(q);
  });

  window._filteredBatchMembers = filtered;
  if (subtitle) {
    subtitle.textContent = `Showing ${filtered.length} of ${lastUploadedMembers.length} assessed profiles`;
  }

  if (!filtered.length) {
    tbody.innerHTML = `<tr><td colspan="9" style="text-align:center; padding:30px; color:var(--text-muted);">No accounts match the selected filter.</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered.map((m, idx) => {
    const prob = Number(m.probability || 0);
    const tier = m._tier || classifyMemberTier(prob);
    const badgeCls = tier === "high" ? "badge-high" : (tier === "med" ? "badge-med" : "badge-low");
    const badgeLabel = tier === "high" ? "High Risk" : (tier === "med" ? "Medium Risk" : "Low Risk");

    return `
      <tr>
        <td class="row-num">${idx + 1}</td>
        <td><strong style="color:var(--navy);">${AppShell.escapeHtml(m.name || `Member ${idx + 1}`)}</strong></td>
        <td>₹${Number(m.income || 0).toLocaleString("en-IN")}</td>
        <td>₹${Number(m.loan || 0).toLocaleString("en-IN")}</td>
        <td>₹${Number(m.emi || 0).toLocaleString("en-IN")}</td>
        <td><strong>${Math.round(Number(m.credit || 0))}</strong></td>
        <td><strong>${(prob * 100).toFixed(1)}%</strong></td>
        <td><span class="badge ${badgeCls}">${badgeLabel}</span></td>
        <td style="text-align:right;">
          <button type="button" class="btn-view" onclick="openMemberModal(${idx})">
            ${AppShell.ICONS.eye}
            <span>View</span>
          </button>
        </td>
      </tr>
    `;
  }).join("");
}

function openMemberModal(idx) {
  const m = (window._filteredBatchMembers || [])[idx];
  if (!m) return;

  let overlay = document.getElementById("batchMemberModal");
  if (!overlay) {
    overlay = document.createElement("div");
    overlay.id = "batchMemberModal";
    overlay.className = "app-modal-overlay";
    overlay.addEventListener("click", (e) => {
      if (e.target === overlay) overlay.classList.remove("open");
    });
    document.body.appendChild(overlay);
  }

  const probPct = Math.round(Number(m.probability || 0) * 100);
  const { factors } = AppShell.computeContributingFactors(m);
  window._activeModalMember = m;

  overlay.innerHTML = `
    <div class="app-modal">
      <div class="app-modal-header">
        <div>
          <h3 style="font-size:18px;">${AppShell.escapeHtml(m.name || "Member Profile")}</h3>
          <div style="font-size:12.5px; color:var(--text-muted); margin-top:2px;">Detailed Batch Assessment Breakdown</div>
        </div>
        <button type="button" class="app-modal-close" onclick="document.getElementById('batchMemberModal').classList.remove('open')">&times;</button>
      </div>
      <div id="batchModalGauge"></div>
      <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:10px; margin:16px 0;">
        <div style="background:var(--bg-subtle); border:1px solid var(--border-color); border-radius:11px; padding:10px;">
          <div style="font-size:11px; color:var(--text-muted); font-weight:600;">Income</div>
          <strong style="color:var(--navy);">₹${Number(m.income || 0).toLocaleString("en-IN")}</strong>
        </div>
        <div style="background:var(--bg-subtle); border:1px solid var(--border-color); border-radius:11px; padding:10px;">
          <div style="font-size:11px; color:var(--text-muted); font-weight:600;">Loan</div>
          <strong style="color:var(--navy);">₹${Number(m.loan || 0).toLocaleString("en-IN")}</strong>
        </div>
        <div style="background:var(--bg-subtle); border:1px solid var(--border-color); border-radius:11px; padding:10px;">
          <div style="font-size:11px; color:var(--text-muted); font-weight:600;">EMI</div>
          <strong style="color:var(--navy);">₹${Number(m.emi || 0).toLocaleString("en-IN")}</strong>
        </div>
      </div>
      <div style="display:flex; flex-direction:column; gap:11px;">
        ${factors.map(f => {
          const col = f.status === "high" ? "#ef4444" : (f.status === "med" ? "#f59e0b" : "#10b981");
          return `
            <div class="metric-bar-row">
              <div class="metric-bar-head"><span>${AppShell.escapeHtml(f.label)}</span><strong style="color:${col};">${AppShell.escapeHtml(f.valueText)}</strong></div>
              <div class="metric-bar-track"><div class="metric-bar-fill" style="width:${f.percent.toFixed(1)}%; background:${col};"></div></div>
            </div>
          `;
        }).join("")}
      </div>
      <div style="margin-top:16px; padding:13px 15px; background:var(--brand-soft); border:1px solid var(--brand-soft-border); border-radius:12px; font-size:13px; color:var(--text-secondary);">
        <strong style="color:var(--navy); display:block; margin-bottom:2px;">Recommendation</strong>
        ${AppShell.escapeHtml(m.suggestion || "Manual review recommended.")}
      </div>
      <div style="display:flex; gap:10px; justify-content:flex-end; margin-top:20px;">
        <button type="button" id="memberPdfBtn" class="btn-primary" onclick="downloadActiveMemberPdf()">Download PDF Report</button>
        <button type="button" class="btn-secondary" onclick="document.getElementById('batchMemberModal').classList.remove('open')">Close</button>
      </div>
    </div>
  `;
  overlay.classList.add("open");
  AppShell.renderRiskGauge("batchModalGauge", probPct, {
    caption: "Default Probability",
    description: `Predicted probability: ${(Number(m.probability || 0) * 100).toFixed(1)}%`
  });
}

async function downloadActiveMemberPdf() {
  const memberData = window._activeModalMember;
  if (!memberData) return;
  const btn = document.getElementById("memberPdfBtn");
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner"></span> Generating...`;
  }
  try {
    const res = await fetch("/api/download-detailed-pdf", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(memberData)
    });
    if (!res.ok) throw new Error("Failed to generate PDF report");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `member_report_${String(memberData.name || "member").replace(/\s+/g, "_")}.pdf`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  } catch (err) {
    AppShell.showToast(err.message || "Error generating member PDF.", "error");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Download PDF Report";
    }
  }
}

async function downloadMasterPDF() {
  if (!lastUploadedMembers.length) {
    AppShell.showToast("Upload a portfolio file first.", "error");
    return;
  }
  const btn = document.getElementById("downloadMasterPdfBtn");
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner"></span> Compiling Master PDF...`;
  }
  try {
    const res = await fetch("/generate-batch-master-pdf", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        members: lastUploadedMembers,
        dataset_name: activeDatasetName || "Batch Portfolio"
      })
    });
    const result = await res.json();
    if (!result.success) {
      AppShell.showToast(result.error || "Failed to generate Master PDF.", "error");
      return;
    }
    const anchor = document.getElementById("download");
    anchor.href = `/download-report/${encodeURIComponent(result.report_url)}`;
    anchor.download = result.report_url;
    anchor.click();
    AppShell.showToast("Master PDF generated successfully.", "success");
  } catch (err) {
    AppShell.showToast("Connection error generating Master PDF.", "error");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Download Master PDF";
    }
  }
}

function exportBatchResultsCsv() {
  if (!lastUploadedMembers.length) return;
  const headers = ["name", "income", "loan", "emi", "tenure", "ontime", "delays", "credit", "probability", "risk_category", "suggestion"];
  const escapeCsv = (val) => `"${String(val ?? "").replace(/"/g, '""')}"`;
  const rows = lastUploadedMembers.map(m => {
    const prob = Number(m.probability || 0);
    const risk = prob >= 0.7 ? "HIGH RISK" : (prob >= 0.3 ? "MEDIUM RISK" : "LOW RISK");
    return [m.name, m.income, m.loan, m.emi, m.tenure, m.ontime, m.delays, m.credit, (prob * 100).toFixed(2) + "%", risk, m.suggestion]
      .map(escapeCsv).join(",");
  });
  const blob = new Blob([[headers.join(","), ...rows].join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `bnpl_results_${(activeDatasetName || "batch").replace(/\.[^.]+$/, "")}.csv`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
  AppShell.showToast("Batch results CSV exported.", "success");
}
