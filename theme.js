(() => {
    const themes = [
        {
            id: "default-ocean",
            name: "Clinical Coast",
            note: "Fresh teal and warm terracotta",
            swatches: ["#cc6b3d", "#2b8c88", "#153647"],
        },
        {
            id: "terracotta-bloom",
            name: "Terracotta Bloom",
            note: "Warm care palette with soft gold",
            swatches: ["#ef7b4f", "#f0b56b", "#5a261d"],
        },
        {
            id: "sage-clinic",
            name: "Sage Clinic",
            note: "Natural green wellness theme",
            swatches: ["#38a676", "#8ad7be", "#174035"],
        },
        {
            id: "aurora-lagoon",
            name: "Aurora Lagoon",
            note: "Bright aqua dashboard mood",
            swatches: ["#2f9fd8", "#7bd6d0", "#14344f"],
        },
        {
            id: "cocoa-dune",
            name: "Cocoa Dune",
            note: "Earthy nutrition-centered palette",
            swatches: ["#c78a46", "#d0ae82", "#483127"],
        },
        {
            id: "rose-dawn",
            name: "Rose Dawn",
            note: "Soft pink clinical highlight set",
            swatches: ["#d76584", "#f4b3bf", "#592534"],
        },
    ];

    const storageKey = "vitscan-theme";
    const validIds = new Set(themes.map((theme) => theme.id));
    const root = document.body;
    if (!root) return;

    const getStoredTheme = () => {
        const stored = window.localStorage.getItem(storageKey);
        return validIds.has(stored) ? stored : "default-ocean";
    };

    const applyTheme = (themeId) => {
        if (themeId === "default-ocean") {
            root.removeAttribute("data-theme");
        } else {
            root.setAttribute("data-theme", themeId);
        }
        window.localStorage.setItem(storageKey, themeId);
        document.querySelectorAll(".theme-option").forEach((option) => {
            option.classList.toggle("is-active", option.dataset.theme === themeId);
        });
    };

    const currentTheme = getStoredTheme();
    applyTheme(currentTheme);

    const fab = document.createElement("div");
    fab.className = "theme-fab";
    fab.innerHTML = `
        <button type="button" class="theme-toggle" aria-expanded="false" aria-label="Open color templates">
            Color Templates
        </button>
        <div class="theme-panel" aria-hidden="true">
            <h3>Choose a color template</h3>
            <p>Apply a visual mood across the whole application.</p>
            <div class="theme-options"></div>
        </div>
    `;

    const options = fab.querySelector(".theme-options");
    themes.forEach((theme) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "theme-option";
        button.dataset.theme = theme.id;
        button.innerHTML = `
            <div class="theme-swatch">
                ${theme.swatches.map((color) => `<span style="background:${color}"></span>`).join("")}
            </div>
            <div>
                <strong>${theme.name}</strong>
                <small>${theme.note}</small>
            </div>
        `;
        button.addEventListener("click", () => applyTheme(theme.id));
        options.appendChild(button);
    });

    const toggle = fab.querySelector(".theme-toggle");
    const panel = fab.querySelector(".theme-panel");
    toggle.addEventListener("click", () => {
        const isOpen = fab.classList.toggle("is-open");
        toggle.setAttribute("aria-expanded", String(isOpen));
        panel.setAttribute("aria-hidden", String(!isOpen));
    });

    document.addEventListener("click", (event) => {
        if (!fab.contains(event.target)) {
            fab.classList.remove("is-open");
            toggle.setAttribute("aria-expanded", "false");
            panel.setAttribute("aria-hidden", "true");
        }
    });

    document.body.appendChild(fab);
    applyTheme(currentTheme);
})();
