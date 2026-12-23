/**
 * BNPL EMI Default Risk Assessment System — Shared Application Shell, Components & Chart Engine
 * Provides: Fixed Sidebar, Top Bar with Live User Profile, Interactive SVG Gauge,
 * Interactive Donut Chart, Stacked Trend Chart, Insights Engine & Details Modal.
 */

(function () {
  const ICONS = {
    shield: `<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2l7 3.5v6c0 4.6-3.1 8.9-7 10.5-3.9-1.6-7-5.9-7-10.5v-6L12 2z"/><path d="M9 12l2 2 4-4"/></svg>`,
    dashboard: `<svg viewBox="0 0 24 24"><path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 001 1h12a1 1 0 001-1V9.5"/><path d="M9 21v-6h6v6"/></svg>`,
    individual: `<svg viewBox="0 0 24 24"><path d="M16 21v-2a4 4 0 00-4-4H6a4 4 0 00-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M19 8v6M22 11h-6"/></svg>`,
    batch: `<svg viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6"/><path d="M12 18v-6M9 15l3-3 3 3"/></svg>`,
    history: `<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>`,
    analytics: `<svg viewBox="0 0 24 24"><path d="M18 20V10M12 20V4M6 20v-6"/></svg>`,
    transparency: `<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.35-4.35"/><path d="M11 8v6M8 11h6"/></svg>`,
    settings: `<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 01-2.83 2.83l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-4 0v-.09a1.65 1.65 0 00-1-1.51 1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 01-2.83-2.83l.06-.06a1.65 1.65 0 00.33-1.82 1.65 1.65 0 00-1.51-1H3a2 2 0 010-4h.09a1.65 1.65 0 001.51-1 1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 012.83-2.83l.06.06a1.65 1.65 0 001.82.33h.08a1.65 1.65 0 001-1.51V3a2 2 0 014 0v.09a1.65 1.65 0 001 1.51 1.65 1.65 0 001.82-.33l.06-.06a2 2 0 012.83 2.83l-.06.06a1.65 1.65 0 00-.33 1.82v.08a1.65 1.65 0 001.51 1H21a2 2 0 010 4h-.09a1.65 1.65 0 00-1.51 1z"/></svg>`,
    logout: `<svg viewBox="0 0 24 24"><path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4"/><path d="M16 17l5-5-5-5M21 12H9"/></svg>`,
    card: `<svg viewBox="0 0 24 24"><rect x="2" y="5" width="20" height="14" rx="3"/><path d="M2 10h20M6 15h4"/></svg>`,
    eye: `<svg viewBox="0 0 24 24"><path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7-11-7-11-7z"/><circle cx="12" cy="12" r="3"/></svg>`,
    menu: `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M3 6h18M3 12h18M3 18h18"/></svg>`,
    check: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6L9 17l-5-5"/></svg>`,
    alert: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 9v4M12 17h.01"/><path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/></svg>`,
    info: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>`,
    promoShield: `<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2l7 3.5v6c0 4.6-3.1 8.9-7 10.5-3.9-1.6-7-5.9-7-10.5v-6L12 2z"/><path d="M9 12l2 2 4-4"/></svg>`
  };

  const NAV_ITEMS = [
    { id: "dashboard", label: "Dashboard", href: "/pages/dashboard.html", icon: ICONS.dashboard },
    { id: "predict", label: "Individual Assessment", href: "/pages/predict.html", icon: ICONS.individual },
    { id: "upload", label: "Batch Portfolio Review", href: "/pages/upload.html", icon: ICONS.batch },
    { id: "history", label: "Assessment History", href: "/pages/emi_history.html", icon: ICONS.history },
    { id: "analytics", label: "Risk Analytics", href: "/pages/analytics.html", icon: ICONS.analytics },
    { id: "transparency", label: "Model Transparency", href: "/pages/transparency.html", icon: ICONS.transparency },
    { id: "settings", label: "Settings", href: "/pages/settings.html", icon: ICONS.settings }
  ];

  function escapeHtml(val) {
    return String(val ?? "").replace(/[&<>"']/g, ch => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    })[ch]);
  }

  function resolvePhotoUrl(photo) {
    if (!photo) return null;
    if (photo.startsWith("http") || photo.startsWith("/")) return photo;
    if (photo.includes("/")) return `/${photo}`;
    return `/uploads/profile/${photo}`;
  }

  function showToast(message, type = "success") {
    let toast = document.getElementById("appToast");
    if (!toast) {
      toast = document.createElement("div");
      toast.id = "appToast";
      toast.className = "toast";
      document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.className = `toast visible ${type}`;
    clearTimeout(window._appToastTimer);
    window._appToastTimer = setTimeout(() => {
      toast.className = "toast";
    }, 3800);
  }

  function getTooltip() {
    let tip = document.getElementById("globalChartTooltip");
    if (!tip) {
      tip = document.createElement("div");
      tip.id = "globalChartTooltip";
      tip.className = "chart-tooltip";
      document.body.appendChild(tip);
    }
    return tip;
  }

  function initShell(config = {}) {
    const activePage = config.active || "dashboard";
    const title = config.title || "BNPL EMI Default Risk Assessment System";
    const subtitle = config.subtitle || "Check your EMI default risk with data-driven insights";
    const iconSvg = ICONS[config.icon] || ICONS.card;

    const sidebarMount = document.getElementById("sidebarMount");
    if (sidebarMount) {
      const linksHtml = NAV_ITEMS.map(item => `
        <a href="${item.href}" class="sidebar-link ${item.id === activePage ? "active" : ""}">
          ${item.icon}
          <span>${escapeHtml(item.label)}</span>
        </a>
      `).join("");

      sidebarMount.outerHTML = `
        <div class="sidebar-backdrop" id="sidebarBackdrop" onclick="AppShell.closeSidebar()"></div>
        <aside class="sidebar" id="appSidebar" aria-label="Primary navigation">
          <a href="/pages/dashboard.html" class="sidebar-brand">
            <div class="brand-icon-wrap">${ICONS.shield}</div>
            <div class="brand-title">BNPL EMI Default Risk Assessment System</div>
            <div class="brand-tagline">Assess. Monitor. Protect.</div>
          </a>
          <nav class="sidebar-nav">
            ${linksHtml}
            <div class="sidebar-divider"></div>
            <button type="button" class="sidebar-link sidebar-logout" onclick="AppShell.logout()">
              ${ICONS.logout}
              <span>Logout</span>
            </button>
          </nav>
          <div class="sidebar-promo">
            <div class="sidebar-promo-icon">${ICONS.promoShield}</div>
            <strong>Smart Risk Detection</strong>
            <small>Safer Credit Decisions</small>
            <svg class="sidebar-promo-wave" viewBox="0 0 240 40" preserveAspectRatio="none" aria-hidden="true">
              <path d="M0,22 C60,40 130,0 240,20 L240,40 L0,40 Z" fill="rgba(5,150,105,0.28)"></path>
              <path d="M0,28 C80,10 150,42 240,24 L240,40 L0,40 Z" fill="rgba(13,148,136,0.45)"></path>
            </svg>
          </div>
        </aside>
      `;
    }

    const topbarMount = document.getElementById("topbarMount");
    if (topbarMount) {
      topbarMount.outerHTML = `
        <header class="topbar">
          <div class="topbar-left">
            <button type="button" class="mobile-menu-btn" onclick="AppShell.toggleSidebar()" aria-label="Toggle navigation menu">
              ${ICONS.menu}
            </button>
            <div class="topbar-icon">${iconSvg}</div>
            <div class="topbar-title-group">
              <h1 class="topbar-title">${escapeHtml(title)}</h1>
              <p class="topbar-subtitle">${escapeHtml(subtitle)}</p>
            </div>
          </div>
          <div class="topbar-right">
            <div class="user-pill-wrap" id="userPillWrap">
              <button type="button" class="user-pill" onclick="AppShell.toggleProfileMenu()" aria-label="Open profile menu">
                <span class="user-status-dot" aria-hidden="true"></span>
                <span class="user-pill-text">Welcome, <strong id="shellWelcomeName">User</strong></span>
                <span class="user-avatar" id="shellAvatar">U</span>
              </button>
              <div class="profile-menu" id="shellProfileMenu">
                <div class="profile-menu-header">
                  <strong id="shellMenuName">Loading...</strong>
                  <span id="shellMenuEmail">Loading...</span>
                </div>
                <a class="profile-menu-item" href="/pages/settings.html">⚙️ Profile &amp; Settings</a>
                <a class="profile-menu-item" href="/pages/emi_history.html">🕒 Assessment History</a>
                <a class="profile-menu-item" href="/pages/transparency.html">🔍 Model Transparency</a>
                <button type="button" class="profile-menu-item danger" onclick="AppShell.logout()">🚪 Logout</button>
              </div>
            </div>
          </div>
        </header>
      `;
    }

    document.addEventListener("click", (e) => {
      if (!e.target.closest("#userPillWrap")) {
        const menu = document.getElementById("shellProfileMenu");
        if (menu) menu.classList.remove("show");
      }
    });

    loadUserProfile();
  }

  function toggleSidebar() {
    document.getElementById("appSidebar")?.classList.toggle("open");
    document.getElementById("sidebarBackdrop")?.classList.toggle("open");
  }

  function closeSidebar() {
    document.getElementById("appSidebar")?.classList.remove("open");
    document.getElementById("sidebarBackdrop")?.classList.remove("open");
  }

  function toggleProfileMenu() {
    document.getElementById("shellProfileMenu")?.classList.toggle("show");
  }

  async function loadUserProfile() {
    try {
      const res = await fetch("/api/profile", { credentials: "same-origin" });
      if (res.status === 401) {
        window.location.href = "/pages/login.html";
        return null;
      }
      const data = await res.json();
      if (!data || !data.success || !data.profile) return null;

      const profile = data.profile;
      window.currentUserProfile = profile;
      const displayName = profile.name || profile.email || "User";
      const initial = displayName.trim().charAt(0).toUpperCase() || "U";

      const welcomeEl = document.getElementById("shellWelcomeName");
      const menuNameEl = document.getElementById("shellMenuName");
      const menuEmailEl = document.getElementById("shellMenuEmail");
      const avatarEl = document.getElementById("shellAvatar");

      if (welcomeEl) welcomeEl.textContent = displayName;
      if (menuNameEl) menuNameEl.textContent = displayName;
      if (menuEmailEl) menuEmailEl.textContent = profile.email || "";

      if (avatarEl) {
        const photoUrl = resolvePhotoUrl(profile.photo);
        if (photoUrl) {
          avatarEl.innerHTML = `<img src="${escapeHtml(photoUrl)}" alt="${escapeHtml(displayName)}" onerror="this.remove();this.parentElement.textContent='${escapeHtml(initial)}';">`;
        } else {
          avatarEl.textContent = initial;
        }
      }

      document.dispatchEvent(new CustomEvent("bnpl:profile-loaded", { detail: profile }));
      return profile;
    } catch (err) {
      console.error("Failed to load profile:", err);
      return null;
    }
  }

  function doLogout() {
    fetch("/logout", { method: "POST", credentials: "same-origin" })
      .finally(() => {
        window.location.href = "/pages/login.html";
      });
  }

  // --- Data Normalization & Time Filtering ---
  function getRecordRiskTier(record) {
    const label = String(record.risk || "").toUpperCase();
    if (record.type !== "manual") {
      if (Number(record.high || 0) > 0) return "high";
      if (Number(record.medium || 0) > 0) return "med";
      return "low";
    }
    if (label.includes("HIGH")) return "high";
    if (label.includes("MED")) return "med";
    return "low";
  }

  function getBatchMediumCount(record) {
    if (record.medium !== undefined && record.medium !== null) return Number(record.medium);
    return Math.max(0, Number(record.total || 0) - Number(record.high || 0) - Number(record.low || 0));
  }

  function parseRecordDate(record) {
    const raw = record.created_at_iso || "";
    if (!raw) return null;
    const normalized = raw.includes("T") ? raw : raw.replace(" ", "T");
    const withTz = /(?:Z|[+-]\d{2}:\d{2})$/.test(normalized) ? normalized : normalized + "Z";
    const dt = new Date(withTz);
    return Number.isNaN(dt.getTime()) ? null : dt;
  }

  function filterRecordsByRange(records, range) {
    if (!Array.isArray(records) || range === "all") return records || [];
    const daysMap = { "7d": 7, "30d": 30, "90d": 90 };
    const days = daysMap[range];
    if (!days) return records;

    // Reference anchor uses the latest date between now and latest record so datasets in current timeframe work cleanly
    const dates = records.map(parseRecordDate).filter(Boolean);
    const now = new Date();
    const cutoff = new Date(now.getTime() - days * 86400 * 1000);
    return records.filter(r => {
      const dt = parseRecordDate(r);
      return dt ? dt >= cutoff : false;
    });
  }

  function computePortfolioStats(records) {
    const stats = {
      totalProfiles: 0,
      high: 0,
      medium: 0,
      low: 0,
      batches: 0,
      manuals: 0,
      avgProbability: 0,
      avgCredit: 0,
      avgEmiRatio: 0,
      totalDelays: 0,
      totalOntime: 0,
      manualCountWithCredit: 0,
      manualCountWithEmi: 0,
      weightedRiskScore: 0
    };

    if (!Array.isArray(records) || records.length === 0) return stats;

    let probSum = 0;
    let probCount = 0;
    let creditSum = 0;
    let emiRatioSum = 0;

    records.forEach(record => {
      const isBatch = record.type !== "manual";
      if (isBatch) {
        const t = Number(record.total || 0);
        const h = Number(record.high || 0);
        const l = Number(record.low || 0);
        const m = getBatchMediumCount(record);
        stats.batches += 1;
        stats.totalProfiles += t || (h + m + l);
        stats.high += h;
        stats.medium += m;
        stats.low += l;
      } else {
        stats.manuals += 1;
        stats.totalProfiles += 1;
        const tier = getRecordRiskTier(record);
        if (tier === "high") stats.high += 1;
        else if (tier === "med") stats.medium += 1;
        else stats.low += 1;

        const prob = Number(record.probability || 0);
        probSum += prob;
        probCount += 1;

        const credit = Number(record.credit || 0);
        if (credit > 0) {
          creditSum += credit;
          stats.manualCountWithCredit += 1;
        }
        const income = Number(record.income || 0);
        const emi = Number(record.emi || 0);
        if (income > 0 && emi >= 0) {
          emiRatioSum += (emi / income) * 100;
          stats.manualCountWithEmi += 1;
        }
        stats.totalDelays += Number(record.delays || 0);
        stats.totalOntime += Number(record.ontime || 0);
      }
    });

    stats.avgProbability = probCount ? (probSum / probCount) * 100 : 0;
    stats.avgCredit = stats.manualCountWithCredit ? Math.round(creditSum / stats.manualCountWithCredit) : 0;
    stats.avgEmiRatio = stats.manualCountWithEmi ? emiRatioSum / stats.manualCountWithEmi : 0;

    // Weighted portfolio risk score (0–100) using actual counts when batch rows exist,
    // blending real manual probabilities with tier midpoints matching model thresholds (<30, 30-70, >=70)
    const totalCategorized = stats.high + stats.medium + stats.low;
    if (totalCategorized > 0) {
      const tierScore = ((stats.low * 15) + (stats.medium * 50) + (stats.high * 85)) / totalCategorized;
      stats.weightedRiskScore = probCount === totalCategorized ? Math.round(stats.avgProbability) : Math.round(tierScore);
    }

    return stats;
  }

  // --- Contributing Factors Engine (Individual Assessment & Modals) ---
  function computeContributingFactors(data) {
    const income = Number(data.income || 0);
    const loan = Number(data.loan || 0);
    const emi = Number(data.emi || 0);
    const tenure = Math.max(1, Number(data.tenure || 1));
    const ontime = Number(data.ontime || 0);
    const delays = Number(data.delays || 0);
    const credit = Number(data.credit || 0);

    const emiRatio = income > 0 ? (emi / income) * 100 : 0;
    const totalPayments = ontime + delays;
    const delayRatio = totalPayments > 0 ? (delays / totalPayments) * 100 : 0;
    const capacity = income * tenure;
    const loanToCapacity = capacity > 0 ? (loan / capacity) * 100 : 0;

    const factors = [
      {
        label: "EMI-to-Income Ratio",
        valueText: `${emiRatio.toFixed(1)}%`,
        percent: Math.min(100, emiRatio),
        status: emiRatio > 50 ? "high" : (emiRatio > 35 ? "med" : "low"),
        note: emiRatio > 50 ? "Exceeds safe 50% threshold" : (emiRatio > 35 ? "Moderate monthly burden" : "Healthy repayment headroom")
      },
      {
        label: "Payment Delay Ratio",
        valueText: `${delayRatio.toFixed(1)}% (${delays}/${totalPayments})`,
        percent: Math.min(100, delayRatio),
        status: delayRatio > 25 || delays >= 4 ? "high" : (delayRatio > 10 || delays >= 2 ? "med" : "low"),
        note: delays === 0 ? "Zero delayed payments recorded" : (delays >= 4 ? "Frequent delays elevate default risk" : "Occasional delays noted")
      },
      {
        label: "Credit Score Band",
        valueText: credit > 0 ? `${Math.round(credit)} / 900` : "N/A",
        percent: credit > 0 ? Math.min(100, Math.max(0, ((credit - 300) / 600) * 100)) : 0,
        status: credit >= 720 ? "low" : (credit >= 630 ? "med" : "high"),
        note: credit >= 720 ? "Strong credit profile" : (credit >= 630 ? "Fair credit standing" : "Below recommended 630 benchmark")
      },
      {
        label: "Loan-to-Income Capacity",
        valueText: `${loanToCapacity.toFixed(1)}%`,
        percent: Math.min(100, loanToCapacity),
        status: loanToCapacity > 85 ? "high" : (loanToCapacity > 60 ? "med" : "low"),
        note: loanToCapacity > 85 ? "Loan nears/exceeds tenure income capacity" : (loanToCapacity > 60 ? "Substantial loan utilization" : "Well within estimated capacity")
      }
    ];

    return { emiRatio, delayRatio, loanToCapacity, factors };
  }

  // --- Actionable Portfolio Insights (Real Data Only) ---
  function generatePortfolioInsights(records, stats) {
    const insights = [];
    if (!stats.totalProfiles) {
      return [
        { type: "info", html: "No assessments found in this timeframe. Run an <strong>Individual Assessment</strong> or upload a <strong>Batch CSV</strong> to unlock insights." },
        { type: "success", html: "The Random Forest engine evaluates <strong>EMI burden</strong>, <strong>delay ratio</strong>, <strong>credit score</strong>, and <strong>loan capacity</strong>." },
        { type: "warning", html: "Profiles with probability <strong>≥ 70%</strong> are flagged High Risk; <strong>30%–70%</strong> require Medium-Risk review." }
      ];
    }

    const highPct = Math.round((stats.high / stats.totalProfiles) * 100);
    const medPct = Math.round((stats.medium / stats.totalProfiles) * 100);
    const lowPct = Math.round((stats.low / stats.totalProfiles) * 100);

    if (stats.high > 0) {
      insights.push({
        type: "danger",
        html: `<strong>${stats.high} high-risk profile${stats.high > 1 ? "s" : ""}</strong> (${highPct}%) flagged for immediate manual underwriting review.`
      });
    } else {
      insights.push({
        type: "success",
        html: `Zero high-risk profiles in this view — <strong>${lowPct}%</strong> of assessed accounts are Low Risk.`
      });
    }

    if (stats.medium > 0) {
      insights.push({
        type: "warning",
        html: `<strong>${stats.medium} medium-risk profile${stats.medium > 1 ? "s" : ""}</strong> (${medPct}%) sit in the 30%–70% band; consider tenure extension or collateral checks.`
      });
    }

    if (stats.avgCredit > 0) {
      const creditType = stats.avgCredit >= 720 ? "success" : (stats.avgCredit >= 630 ? "warning" : "danger");
      insights.push({
        type: creditType,
        html: stats.avgCredit >= 720
          ? `Average CIBIL score of manual profiles is strong (<strong>${stats.avgCredit}</strong>). Keep monitoring repayment consistency.`
          : `Average CIBIL score is <strong>${stats.avgCredit}</strong>. Prioritize borrowers with steady on-time repayment history.`
      });
    }

    if (stats.avgEmiRatio > 0) {
      insights.push({
        type: stats.avgEmiRatio > 45 ? "warning" : "info",
        html: stats.avgEmiRatio > 45
          ? `Average EMI-to-income burden is elevated at <strong>${stats.avgEmiRatio.toFixed(1)}%</strong>. Longer tenures can reduce default pressure.`
          : `Average EMI-to-income ratio is healthy at <strong>${stats.avgEmiRatio.toFixed(1)}%</strong> across ${stats.manuals} manual assessment${stats.manuals !== 1 ? "s" : ""}.`
      });
    } else if (stats.batches > 0) {
      insights.push({
        type: "info",
        html: `<strong>${stats.batches} batch review${stats.batches > 1 ? "s" : ""}</strong> processed. Run an individual profile assessment to track EMI burden &amp; CIBIL averages.`
      });
    }

    return insights.slice(0, 4);
  }

  // --- Interactive Semi-Circular Risk Gauge (Matches Reference Style) ---
  function renderRiskGauge(containerId, percentValue, options = {}) {
    const el = document.getElementById(containerId);
    if (!el) return;

    const pct = Math.max(0, Math.min(100, Math.round(Number(percentValue) || 0)));
    const isEmpty = options.empty === true;

    let tier = "low";
    let label = "Low Risk";
    let desc = options.description || "Portfolio shows healthy repayment stability within current thresholds.";
    if (pct >= 70) {
      tier = "high";
      label = "High Risk";
      desc = options.description || "Elevated chance of EMI default. Immediate underwriting review recommended.";
    } else if (pct >= 30) {
      tier = "med";
      label = "Medium Risk";
      desc = options.description || "Moderate default exposure. Monitor repayment behavior and EMI burden.";
    }
    if (isEmpty) {
      tier = "neutral";
      label = "No Data Yet";
      desc = options.description || "Run an assessment to calculate risk probability.";
    }

    // Arc helper: center (130, 128), radius 96, angles from 180deg (left) to 0deg (right)
    const cx = 130, cy = 128, r = 96;
    const polar = (deg) => {
      const rad = (deg * Math.PI) / 180;
      return [cx + r * Math.cos(rad), cy - r * Math.sin(rad)];
    };
    const arcPath = (startDeg, endDeg) => {
      const [sx, sy] = polar(startDeg);
      const [ex, ey] = polar(endDeg);
      return `M ${sx.toFixed(2)} ${sy.toFixed(2)} A ${r} ${r} 0 0 1 ${ex.toFixed(2)} ${ey.toFixed(2)}`;
    };

    // 5 smooth color segments matching the attached reference gauge
    const segments = [
      { from: 180, to: 145, color: "#10b981" }, // Emerald green
      { from: 143, to: 109, color: "#84cc16" }, // Lime green
      { from: 107, to: 73,  color: "#facc15" }, // Amber yellow
      { from: 71,  to: 37,  color: "#fb923c" }, // Orange
      { from: 35,  to: 0,   color: "#ef4444" }  // Red
    ];

    // Marker position on arc
    const markerDeg = 180 - (pct / 100) * 180;
    const [mx, my] = polar(markerDeg);
    const badgeClass = tier === "high" ? "badge-high" : (tier === "med" ? "badge-med" : (tier === "low" ? "badge-low" : "badge-neutral"));
    const badgeIcon = tier === "high" ? ICONS.alert : (tier === "med" ? ICONS.alert : (tier === "low" ? ICONS.check : ICONS.info));
    const caption = options.caption || "Overall Risk Score";

    el.innerHTML = `
      <div class="gauge-box">
        <div class="gauge-svg-wrap">
          <svg viewBox="0 0 260 150" role="img" aria-label="${escapeHtml(caption)}: ${pct}% ${escapeHtml(label)}">
            ${segments.map(s => `<path d="${arcPath(s.from, s.to)}" fill="none" stroke="${s.color}" stroke-width="20" stroke-linecap="butt" opacity="${isEmpty ? 0.35 : 1}" />`).join("")}
            <circle cx="${cx - r}" cy="${cy}" r="10" fill="#10b981" opacity="${isEmpty ? 0.35 : 1}" />
            <circle cx="${cx + r}" cy="${cy}" r="10" fill="#ef4444" opacity="${isEmpty ? 0.35 : 1}" />
            ${!isEmpty ? `
              <circle cx="${mx.toFixed(2)}" cy="${my.toFixed(2)}" r="10" fill="#ffffff" stroke="#0f2537" stroke-width="3.5" style="filter: drop-shadow(0 2px 4px rgba(0,0,0,0.22));" />
            ` : ""}
          </svg>
          <div class="gauge-center-overlay">
            <div class="gauge-percent">${isEmpty ? "--" : `${pct}%`}</div>
            <div class="gauge-caption">${escapeHtml(caption)}</div>
          </div>
        </div>
        <div class="gauge-badge-wrap">
          <span class="badge ${badgeClass}" style="font-size:13px; padding:6px 14px;">
            <span style="width:14px;height:14px;display:inline-flex;">${badgeIcon}</span>
            ${escapeHtml(label)}
          </span>
        </div>
        <p class="gauge-description">${escapeHtml(desc)}</p>
      </div>
    `;
  }

  // --- Interactive Donut Chart (Green Low / Amber Medium / Red High) ---
  function renderDonutChart(containerId, counts = {}, options = {}) {
    const el = document.getElementById(containerId);
    if (!el) return;

    const low = Number(counts.low || 0);
    const medium = Number(counts.medium || 0);
    const high = Number(counts.high || 0);
    const total = low + medium + high;

    const slices = [
      { key: "low", label: "Low Risk", value: low, color: "#10b981" },
      { key: "medium", label: "Medium Risk", value: medium, color: "#f59e0b" },
      { key: "high", label: "High Risk", value: high, color: "#ef4444" }
    ];

    const r = 72;
    const circumference = 2 * Math.PI * r;
    let offset = 0;

    let arcsHtml = "";
    if (total === 0) {
      arcsHtml = `<circle cx="98" cy="98" r="${r}" fill="none" stroke="var(--border-color)" stroke-width="24" />`;
    } else {
      arcsHtml = slices.filter(s => s.value > 0).map(s => {
        const frac = s.value / total;
        const len = frac * circumference;
        const pct = (frac * 100).toFixed(1);
        const arc = `<circle class="donut-segment" cx="98" cy="98" r="${r}" fill="none" stroke="${s.color}" stroke-width="24"
          stroke-dasharray="${len.toFixed(2)} ${circumference.toFixed(2)}"
          stroke-dashoffset="${(-offset).toFixed(2)}"
          transform="rotate(-90 98 98)"
          data-tip="${escapeHtml(s.label)}: ${s.value.toLocaleString('en-IN')} (${pct}%)" />`;
        offset += len;
        return arc;
      }).join("");
    }

    const centerLabel = options.centerLabel || "Total Profiles";
    const legendHtml = slices.map(s => {
      const pct = total ? Math.round((s.value / total) * 100) : 0;
      return `
        <div class="donut-legend-item">
          <span class="donut-legend-label"><i class="donut-dot" style="background:${s.color};"></i>${escapeHtml(s.label.replace(" Risk", ""))}</span>
          <span class="donut-legend-val">${s.value.toLocaleString("en-IN")}</span>
          <span class="donut-legend-pct">${pct}%</span>
        </div>
      `;
    }).join("");

    el.innerHTML = `
      <div class="donut-wrap">
        <div class="donut-svg-container">
          <svg viewBox="0 0 196 196" role="img" aria-label="Risk distribution donut chart">
            ${arcsHtml}
          </svg>
          <div class="donut-center">
            <strong>${total.toLocaleString("en-IN")}</strong>
            <span>${escapeHtml(centerLabel)}</span>
          </div>
        </div>
        <div class="donut-legend">${legendHtml}</div>
      </div>
    `;

    // Bind hover tooltips
    const tip = getTooltip();
    el.querySelectorAll(".donut-segment").forEach(seg => {
      seg.addEventListener("mousemove", (e) => {
        tip.textContent = seg.getAttribute("data-tip") || "";
        tip.style.left = `${e.clientX}px`;
        tip.style.top = `${e.clientY}px`;
        tip.classList.add("visible");
      });
      seg.addEventListener("mouseleave", () => {
        tip.classList.remove("visible");
      });
    });
  }

  // --- Interactive Stacked Bar Chart for Analytics Trends ---
  function renderStackedBarChart(containerId, items = []) {
    const el = document.getElementById(containerId);
    if (!el) return;
    if (!items.length) {
      el.innerHTML = `<div class="empty-state"><strong>No timeline data yet</strong><span>Run assessments to populate risk trends over time.</span></div>`;
      return;
    }

    const maxTotal = Math.max(1, ...items.map(i => (i.low || 0) + (i.medium || 0) + (i.high || 0)));
    const width = 640, height = 220;
    const padL = 36, padR = 14, padT = 16, padB = 34;
    const plotW = width - padL - padR;
    const plotH = height - padT - padB;
    const slotW = plotW / items.length;
    const barW = Math.min(38, Math.max(12, slotW * 0.56));

    const gridLines = [0, 0.25, 0.5, 0.75, 1].map(f => {
      const y = padT + plotH * (1 - f);
      const val = Math.round(maxTotal * f);
      return `<line x1="${padL}" y1="${y}" x2="${width - padR}" y2="${y}" stroke="var(--border-color)" stroke-dasharray="3,4" />
              <text x="${padL - 8}" y="${y + 4}" text-anchor="end" font-size="10.5" fill="var(--text-muted)">${val}</text>`;
    }).join("");

    const bars = items.map((item, idx) => {
      const cx = padL + idx * slotW + slotW / 2;
      const x = cx - barW / 2;
      const hLow = ((item.low || 0) / maxTotal) * plotH;
      const hMed = ((item.medium || 0) / maxTotal) * plotH;
      const hHigh = ((item.high || 0) / maxTotal) * plotH;

      const yLow = padT + plotH - hLow;
      const yMed = yLow - hMed;
      const yHigh = yMed - hHigh;
      const tipText = `${item.label} — Low: ${item.low}, Med: ${item.medium}, High: ${item.high}`;

      return `
        <g class="trend-bar-group" data-tip="${escapeHtml(tipText)}" style="cursor:pointer;">
          ${hLow > 0 ? `<rect x="${x}" y="${yLow}" width="${barW}" height="${hLow}" fill="#10b981" rx="2" />` : ""}
          ${hMed > 0 ? `<rect x="${x}" y="${yMed}" width="${barW}" height="${hMed}" fill="#f59e0b" rx="2" />` : ""}
          ${hHigh > 0 ? `<rect x="${x}" y="${yHigh}" width="${barW}" height="${hHigh}" fill="#ef4444" rx="2" />` : ""}
          <text x="${cx}" y="${height - 10}" text-anchor="middle" font-size="10.5" fill="var(--text-muted)">${escapeHtml(item.label)}</text>
        </g>
      `;
    }).join("");

    el.innerHTML = `
      <svg viewBox="0 0 ${width} ${height}" style="width:100%; height:auto; display:block;">
        ${gridLines}
        ${bars}
      </svg>
    `;

    const tip = getTooltip();
    el.querySelectorAll(".trend-bar-group").forEach(g => {
      g.addEventListener("mousemove", (e) => {
        tip.textContent = g.getAttribute("data-tip") || "";
        tip.style.left = `${e.clientX}px`;
        tip.style.top = `${e.clientY}px`;
        tip.classList.add("visible");
      });
      g.addEventListener("mouseleave", () => {
        tip.classList.remove("visible");
      });
    });
  }

  // --- Shared Assessment Details Modal ---
  function openAssessmentModal(record) {
    let overlay = document.getElementById("assessmentDetailModal");
    if (!overlay) {
      overlay = document.createElement("div");
      overlay.id = "assessmentDetailModal";
      overlay.className = "app-modal-overlay";
      overlay.addEventListener("click", (e) => {
        if (e.target === overlay) overlay.classList.remove("open");
      });
      document.body.appendChild(overlay);
    }

    const isBatch = record.type !== "manual";
    const tier = getRecordRiskTier(record);
    const medCount = getBatchMediumCount(record);

    let bodyHtml = "";
    if (isBatch) {
      const total = Number(record.total || 0);
      const high = Number(record.high || 0);
      const low = Number(record.low || 0);
      const pctHigh = total ? Math.round((high / total) * 100) : 0;
      const pctMed = total ? Math.round((medCount / total) * 100) : 0;
      const pctLow = total ? Math.round((low / total) * 100) : 0;
      const score = total ? Math.round(((low * 15) + (medCount * 50) + (high * 85)) / total) : 0;

      bodyHtml = `
        <div id="modalRiskGauge"></div>
        <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:10px; margin:16px 0;">
          <div style="background:var(--risk-low-bg); border:1px solid var(--risk-low-border); border-radius:12px; padding:12px; text-align:center;">
            <strong style="font-size:20px; color:var(--risk-low-text);">${low}</strong>
            <div style="font-size:11.5px; color:var(--risk-low-text); font-weight:600;">Low Risk (${pctLow}%)</div>
          </div>
          <div style="background:var(--risk-med-bg); border:1px solid var(--risk-med-border); border-radius:12px; padding:12px; text-align:center;">
            <strong style="font-size:20px; color:var(--risk-med-text);">${medCount}</strong>
            <div style="font-size:11.5px; color:var(--risk-med-text); font-weight:600;">Medium Risk (${pctMed}%)</div>
          </div>
          <div style="background:var(--risk-high-bg); border:1px solid var(--risk-high-border); border-radius:12px; padding:12px; text-align:center;">
            <strong style="font-size:20px; color:var(--risk-high-text);">${high}</strong>
            <div style="font-size:11.5px; color:var(--risk-high-text); font-weight:600;">High Risk (${pctHigh}%)</div>
          </div>
        </div>
        <div style="background:var(--bg-subtle); border:1px solid var(--border-color); border-radius:12px; padding:14px; font-size:13px; color:var(--text-secondary);">
          <div><strong>File Name:</strong> ${escapeHtml(record.filename || "Batch Upload")}</div>
          <div style="margin-top:6px;"><strong>Total Profiles Assessed:</strong> ${total.toLocaleString("en-IN")}</div>
          <div style="margin-top:6px;"><strong>Submitted On:</strong> ${escapeHtml(record.created_at || "N/A")}</div>
        </div>
      `;

      overlay.innerHTML = `
        <div class="app-modal">
          <div class="app-modal-header">
            <div>
              <h3 style="font-size:18px;">Batch Portfolio Review</h3>
              <div style="font-size:12.5px; color:var(--text-muted); margin-top:2px;">${escapeHtml(record.created_at || "")}</div>
            </div>
            <button type="button" class="app-modal-close" onclick="document.getElementById('assessmentDetailModal').classList.remove('open')">&times;</button>
          </div>
          ${bodyHtml}
          <div style="display:flex; gap:10px; justify-content:flex-end; margin-top:20px; flex-wrap:wrap;">
            ${record.report ? `<a class="btn-primary" href="/download-report/${encodeURIComponent(record.report)}" target="_blank">Download Master PDF</a>` : `<a class="btn-secondary" href="/pages/upload.html">Open Batch Review</a>`}
            <button type="button" class="btn-secondary" onclick="document.getElementById('assessmentDetailModal').classList.remove('open')">Close</button>
          </div>
        </div>
      `;
      overlay.classList.add("open");
      renderRiskGauge("modalRiskGauge", score, { caption: "Batch Risk Index", empty: total === 0 });
      return;
    }

    const probPct = Math.round(Number(record.probability || 0) * 100);
    const { factors } = computeContributingFactors(record);
    const factorsHtml = factors.map(f => {
      const fillCol = f.status === "high" ? "#ef4444" : (f.status === "med" ? "#f59e0b" : "#10b981");
      return `
        <div class="metric-bar-row">
          <div class="metric-bar-head">
            <span>${escapeHtml(f.label)}</span>
            <strong style="color:${fillCol};">${escapeHtml(f.valueText)}</strong>
          </div>
          <div class="metric-bar-track"><div class="metric-bar-fill" style="width:${f.percent.toFixed(1)}%; background:${fillCol};"></div></div>
          <span style="font-size:11.5px; color:var(--text-muted);">${escapeHtml(f.note)}</span>
        </div>
      `;
    }).join("");

    overlay.innerHTML = `
      <div class="app-modal">
        <div class="app-modal-header">
          <div>
            <h3 style="font-size:18px;">Individual Assessment Details</h3>
            <div style="font-size:12.5px; color:var(--text-muted); margin-top:2px;">${escapeHtml(record.created_at || "")}</div>
          </div>
          <button type="button" class="app-modal-close" onclick="document.getElementById('assessmentDetailModal').classList.remove('open')">&times;</button>
        </div>
        <div id="modalRiskGauge"></div>
        <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:10px; margin:18px 0;">
          <div style="background:var(--bg-subtle); border:1px solid var(--border-color); border-radius:12px; padding:11px;">
            <div style="font-size:11px; color:var(--text-muted); font-weight:600;">Monthly Income</div>
            <strong style="font-size:14.5px; color:var(--navy);">₹${Number(record.income || 0).toLocaleString("en-IN")}</strong>
          </div>
          <div style="background:var(--bg-subtle); border:1px solid var(--border-color); border-radius:12px; padding:11px;">
            <div style="font-size:11px; color:var(--text-muted); font-weight:600;">Loan Amount</div>
            <strong style="font-size:14.5px; color:var(--navy);">₹${Number(record.loan || 0).toLocaleString("en-IN")}</strong>
          </div>
          <div style="background:var(--bg-subtle); border:1px solid var(--border-color); border-radius:12px; padding:11px;">
            <div style="font-size:11px; color:var(--text-muted); font-weight:600;">Monthly EMI</div>
            <strong style="font-size:14.5px; color:var(--navy);">₹${Number(record.emi || 0).toLocaleString("en-IN")}</strong>
          </div>
        </div>
        <div style="display:flex; flex-direction:column; gap:12px;">
          ${factorsHtml}
        </div>
        <div style="display:flex; gap:10px; justify-content:flex-end; margin-top:22px; flex-wrap:wrap;">
          ${record.report ? `<a class="btn-primary" href="/download-report/${encodeURIComponent(record.report)}" target="_blank">Download PDF Report</a>` : ""}
          <button type="button" class="btn-secondary" onclick="document.getElementById('assessmentDetailModal').classList.remove('open')">Close</button>
        </div>
      </div>
    `;
    overlay.classList.add("open");
    renderRiskGauge("modalRiskGauge", probPct, {
      caption: "Default Probability",
      description: `Model verdict: ${record.risk || "Assessed"} (${(Number(record.probability || 0) * 100).toFixed(1)}% default probability).`
    });
  }

  window.AppShell = {
    ICONS,
    init: initShell,
    toggleSidebar,
    closeSidebar,
    toggleProfileMenu,
    loadUserProfile,
    logout: doLogout,
    escapeHtml,
    showToast,
    getRecordRiskTier,
    getBatchMediumCount,
    parseRecordDate,
    filterRecordsByRange,
    computePortfolioStats,
    computeContributingFactors,
    generatePortfolioInsights,
    renderRiskGauge,
    renderDonutChart,
    renderStackedBarChart,
    openAssessmentModal,
    resolvePhotoUrl
  };
})();
