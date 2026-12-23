/**
 * Global Theme Management System
 * Handles theme persistence across reloads, pages, logins, and logouts.
 */

(function () {
    // 1. Instant sync load from localStorage or Cookie (prevents flash of default theme)
    function getStoredTheme() {
        var localTheme = localStorage.getItem('bnpl_dashboard_theme');
        if (localTheme) return localTheme;
        var match = document.cookie.match(/bnpl_theme=([^;]+)/);
        if (match && match[1]) return match[1];
        return 'default';
    }

    var initialTheme = getStoredTheme();
    if (initialTheme && initialTheme !== 'default') {
        document.documentElement.setAttribute('data-theme', initialTheme);
    }
})();

// Global functions available everywhere
window.setTheme = function (themeName, saveBackend) {
    if (saveBackend === undefined) saveBackend = true;

    if (!themeName || themeName === 'default') {
        document.documentElement.removeAttribute('data-theme');
        localStorage.setItem('bnpl_dashboard_theme', 'default');
        document.cookie = "bnpl_theme=default; path=/; max-age=31536000";
    } else {
        document.documentElement.setAttribute('data-theme', themeName);
        localStorage.setItem('bnpl_dashboard_theme', themeName);
        document.cookie = "bnpl_theme=" + themeName + "; path=/; max-age=31536000";
    }

    // Highlight active option in theme menus across pages
    var options = document.querySelectorAll('.theme-option');
    options.forEach(function (opt) {
        var onClickAttr = opt.getAttribute('onclick') || '';
        if (onClickAttr.includes("'" + themeName + "'")) {
            opt.classList.add('active');
        } else {
            opt.classList.remove('active');
        }
    });

    var menu = document.getElementById("themeMenu");
    if (menu) menu.classList.remove("show");

    // Persist to backend if logged in
    if (saveBackend) {
        fetch('/api/user/theme', {
            method: 'POST',
            credentials: 'same-origin',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ theme: themeName })
        }).catch(function () { });
    }
};

window.initTheme = function () {
    var current = localStorage.getItem('bnpl_dashboard_theme') || 'default';
    window.setTheme(current, false);

    // Sync theme with backend if logged in
    fetch('/auth/check', { credentials: 'same-origin' })
        .then(function (res) { return res.json(); })
        .then(function (data) {
            if (data && data.logged_in && data.theme) {
                if (data.theme !== current) {
                    window.setTheme(data.theme, false);
                }
            }
        })
        .catch(function () { });
};

window.toggleThemeMenu = function () {
    var menu = document.getElementById("themeMenu");
    if (menu) {
        menu.classList.toggle("show");
    }
};

document.addEventListener("DOMContentLoaded", function () {
    window.initTheme();
});
