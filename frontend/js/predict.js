/**
 * BNPL EMI Default Risk Assessment System — Individual Assessment Controller
 * Preserves existing /predict API payload, thresholds, and PDF report generation.
 */

document.addEventListener("DOMContentLoaded", () => {
  AppShell.init({
    active: "predict",
    title: "Individual Assessment",
    subtitle: "Evaluate a single borrower profile with probability scoring and guidance",
    icon: "individual"
  });

  AppShell.renderRiskGauge("placeholderGauge", 0, {
    empty: true,
    caption: "Default Probability",
    description: "Awaiting borrower financial inputs"
  });

  const form = document.getElementById("predictForm");
  if (form) {
    form.addEventListener("submit", handlePredictSubmit);
  }
});

function getFormValues() {
  return {
    income: document.getElementById("income").value.trim(),
    loan: document.getElementById("loan").value.trim(),
    emi: document.getElementById("emi").value.trim(),
    tenure: document.getElementById("tenure").value.trim(),
    ontime: document.getElementById("ontime").value.trim(),
    delays: document.getElementById("delays").value.trim(),
    credit: document.getElementById("credit").value.trim()
  };
}

function updateLiveMetrics() {
  const vals = getFormValues();
  const income = parseFloat(vals.income);
  const loan = parseFloat(vals.loan);
  const emi = parseFloat(vals.emi);
  const tenure = parseFloat(vals.tenure);
  const ontime = parseFloat(vals.ontime);
  const delays = parseFloat(vals.delays);

  const emiRatioEl = document.getElementById("liveEmiRatio");
  const delayRatioEl = document.getElementById("liveDelayRatio");
  const capRatioEl = document.getElementById("liveCapacityRatio");

  if (income > 0 && emi >= 0) {
    const r = (emi / income) * 100;
    emiRatioEl.textContent = `${r.toFixed(1)}%`;
    emiRatioEl.style.color = r > 50 ? "var(--risk-high-text)" : (r > 35 ? "var(--risk-med-text)" : "var(--risk-low-text)");
  } else {
    emiRatioEl.textContent = "—";
    emiRatioEl.style.color = "";
  }

  if (ontime >= 0 && delays >= 0 && (ontime + delays) > 0) {
    const d = (delays / (ontime + delays)) * 100;
    delayRatioEl.textContent = `${d.toFixed(1)}%`;
    delayRatioEl.style.color = d > 25 ? "var(--risk-high-text)" : (d > 10 ? "var(--risk-med-text)" : "var(--risk-low-text)");
  } else {
    delayRatioEl.textContent = "—";
    delayRatioEl.style.color = "";
  }

  if (income > 0 && tenure > 0 && loan >= 0) {
    const c = (loan / (income * tenure)) * 100;
    capRatioEl.textContent = `${c.toFixed(1)}%`;
    capRatioEl.style.color = c > 85 ? "var(--risk-high-text)" : (c > 60 ? "var(--risk-med-text)" : "var(--risk-low-text)");
  } else {
    capRatioEl.textContent = "—";
    capRatioEl.style.color = "";
  }
}

function fillSampleProfile() {
  document.getElementById("income").value = "65000";
  document.getElementById("loan").value = "280000";
  document.getElementById("emi").value = "12500";
  document.getElementById("tenure").value = "30";
  document.getElementById("ontime").value = "14";
  document.getElementById("delays").value = "1";
  document.getElementById("credit").value = "745";
  updateLiveMetrics();
  AppShell.showToast("Sample borrower profile loaded.", "success");
}

function resetPredictForm() {
  document.getElementById("predictForm")?.reset();
  document.getElementById("formError").hidden = true;
  document.getElementById("resultContent").hidden = true;
  document.getElementById("resultPlaceholder").hidden = false;
  updateLiveMetrics();
}

async function handlePredictSubmit(e) {
  e.preventDefault();
  const errorBox = document.getElementById("formError");
  const submitBtn = document.getElementById("predictSubmitBtn");
  errorBox.hidden = true;

  const payload = getFormValues();
  const missing = Object.entries(payload).filter(([, v]) => v === "").map(([k]) => k);
  if (missing.length > 0) {
    errorBox.textContent = `Please fill in all required fields: ${missing.join(", ")}.`;
    errorBox.hidden = false;
    return;
  }

  submitBtn.disabled = true;
  submitBtn.innerHTML = `<span class="spinner"></span> Analyzing Profile...`;

  try {
    const res = await fetch("/predict", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    if (res.status === 401) {
      window.location.href = "/pages/login.html";
      return;
    }

    const data = await res.json();
    if (!data.success) {
      errorBox.textContent = data.error || "Prediction failed. Please review your values.";
      errorBox.hidden = false;
      return;
    }

    renderPredictionResult(data, payload);
    AppShell.showToast("Assessment saved to history.", "success");
  } catch (err) {
    console.error(err);
    errorBox.textContent = "Connection error while contacting the prediction service.";
    errorBox.hidden = false;
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Assess EMI Default Risk";
  }
}

function renderPredictionResult(data, payload) {
  document.getElementById("resultPlaceholder").hidden = true;
  document.getElementById("resultContent").hidden = false;

  const probPct = Number(data.probability || 0) * 100;
  const riskLabel = String(data.risk || "").toUpperCase();
  const isHigh = riskLabel.includes("HIGH");
  const isMed = riskLabel.includes("MED");

  const gaugeDesc = isHigh
    ? `Model verdict: ${data.risk} (${probPct.toFixed(1)}% probability). Closer underwriting review required.`
    : isMed
      ? `Model verdict: ${data.risk} (${probPct.toFixed(1)}% probability). Monitor repayment obligations closely.`
      : `Model verdict: ${data.risk} (${probPct.toFixed(1)}% probability). Profile meets current risk thresholds.`;

  AppShell.renderRiskGauge("resultGauge", Math.round(probPct), {
    caption: "Default Probability",
    description: gaugeDesc
  });

  // Render Contributing Factors
  const { factors } = AppShell.computeContributingFactors({
    income: parseFloat(payload.income),
    loan: parseFloat(payload.loan),
    emi: parseFloat(payload.emi),
    tenure: parseFloat(payload.tenure),
    ontime: parseFloat(payload.ontime),
    delays: parseFloat(payload.delays),
    credit: parseFloat(payload.credit)
  });

  const factorsList = document.getElementById("contributingFactorsList");
  factorsList.innerHTML = `<div style="font-size:13px; font-weight:750; color:var(--navy);">Key Contributing Factors</div>` +
    factors.map(f => {
      const color = f.status === "high" ? "#ef4444" : (f.status === "med" ? "#f59e0b" : "#10b981");
      return `
        <div class="metric-bar-row">
          <div class="metric-bar-head">
            <span>${AppShell.escapeHtml(f.label)}</span>
            <strong style="color:${color};">${AppShell.escapeHtml(f.valueText)}</strong>
          </div>
          <div class="metric-bar-track">
            <div class="metric-bar-fill" style="width:${f.percent.toFixed(1)}%; background:${color};"></div>
          </div>
          <span style="font-size:11.5px; color:var(--text-muted);">${AppShell.escapeHtml(f.note)}</span>
        </div>
      `;
    }).join("");

  // Recommendation box
  const recCard = document.getElementById("recommendationCard");
  const recIcon = document.getElementById("recIcon");
  const recTitle = document.getElementById("recTitle");
  const recText = document.getElementById("suggestionText");

  recCard.className = `recommendation-card ${isHigh ? "high" : (isMed ? "med" : "")}`;
  recIcon.className = `insight-icon ${isHigh ? "danger" : (isMed ? "warning" : "success")}`;
  recIcon.innerHTML = isHigh || isMed ? AppShell.ICONS.alert : AppShell.ICONS.check;
  recTitle.textContent = isHigh ? "Risk Mitigation Advice" : (isMed ? "Monitoring Recommendation" : "Positive Assessment Note");
  recText.textContent = data.suggestion || "Standard verification recommended.";

  // PDF Report Button
  const dlBtn = document.getElementById("downloadReport");
  if (data.report_url) {
    dlBtn.href = `/download-report/${encodeURIComponent(data.report_url)}`;
    dlBtn.hidden = false;
  } else {
    dlBtn.hidden = true;
  }

  document.getElementById("resultCard")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
}
