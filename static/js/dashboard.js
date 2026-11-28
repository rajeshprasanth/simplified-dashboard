(function () {
    "use strict";

    const grid = document.getElementById("resourceGrid");
    if (!grid) return;

    const cards = Array.from(grid.querySelectorAll(".resource-card"));
    const search = document.getElementById("resourceSearch");
    const sort = document.getElementById("sortOrder");
    const emptyState = document.getElementById("emptyState");
    const emptyTitle = document.getElementById("emptyTitle");
    const emptyCopy = document.getElementById("emptyCopy");
    const visibleCount = document.getElementById("visibleCount");
    const themeToggle = document.getElementById("themeToggle");
    const themeLabel = document.getElementById("themeLabel");
    const themeIcon = document.getElementById("themeIcon");

    function storageGet(key) {
        try {
            return localStorage.getItem(key);
        } catch (error) {
            return null;
        }
    }

    function storageSet(key, value) {
        try {
            localStorage.setItem(key, value);
        } catch (error) {
            /* Storage can be disabled; the theme still applies for this page. */
        }
    }

    function applyTheme(theme) {
        const dark = theme === "dark";
        document.documentElement.setAttribute("data-bs-theme", dark ? "dark" : "light");
        if (themeToggle) themeToggle.setAttribute("aria-pressed", String(dark));
        if (themeLabel) themeLabel.textContent = dark ? "Light mode" : "Dark mode";
        if (themeIcon) themeIcon.setAttribute("href", dark ? "#icon-sun" : "#icon-moon");
    }

    const savedTheme = storageGet("dashboard-theme");
    const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    applyTheme(savedTheme || (prefersDark ? "dark" : "light"));

    if (themeToggle) {
        themeToggle.addEventListener("click", function () {
            const isDark = document.documentElement.getAttribute("data-bs-theme") === "dark";
            const next = isDark ? "light" : "dark";
            applyTheme(next);
            storageSet("dashboard-theme", next);
        });
    }

    // Fall back to the built-in glyph if a remote icon cannot be loaded.
    document.querySelectorAll(".service-icon-img").forEach(function (img) {
        function showGlyph() {
            img.hidden = true;
        }
        img.addEventListener("error", showGlyph);
        if (img.complete && img.naturalWidth === 0) showGlyph();
    });

    function updateResults() {
        const query = search ? search.value.trim().toLowerCase() : "";
        let shown = 0;

        cards.forEach(function (card) {
            const matches = !query || (card.dataset.search || "").includes(query);
            card.hidden = !matches;
            if (matches) shown += 1;
        });

        if (visibleCount) visibleCount.textContent = String(shown);
        if (emptyState) {
            emptyState.hidden = shown > 0;
            if (emptyTitle) {
                emptyTitle.textContent = cards.length === 0 ? "No services configured" : "No matching services";
            }
            if (emptyCopy) {
                emptyCopy.textContent = cards.length === 0
                    ? "Add rows to data.csv and refresh this page to see them here."
                    : "Try a different search term or clear the search box.";
            }
        }
    }

    function applySort() {
        const value = sort ? sort.value : "name";
        const sorted = cards.slice().sort(function (a, b) {
            const nameA = a.dataset.name || "";
            const nameB = b.dataset.name || "";
            if (value === "links") {
                const difference = Number(b.dataset.links || 0) - Number(a.dataset.links || 0);
                return difference || nameA.localeCompare(nameB);
            }
            if (value === "name-desc") return nameB.localeCompare(nameA);
            return nameA.localeCompare(nameB);
        });

        sorted.forEach(function (card) {
            grid.appendChild(card);
        });
    }

    if (search) search.addEventListener("input", updateResults);
    if (sort) sort.addEventListener("change", applySort);

    const refreshButton = document.getElementById("refreshButton");
    if (refreshButton) {
        refreshButton.addEventListener("click", function () {
            window.location.reload();
        });
    }

    document.addEventListener("keydown", function (event) {
        const activeTag = document.activeElement ? document.activeElement.tagName : "";
        const typing = ["INPUT", "TEXTAREA", "SELECT"].includes(activeTag);
        if (event.key === "/" && !typing && search) {
            event.preventDefault();
            search.focus();
        }
    });

    updateResults();
})();
