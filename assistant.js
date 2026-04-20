(() => {
    const form = document.querySelector("[data-assistant-form]");
    const textarea = document.getElementById("question");
    const submitBtn = document.querySelector("[data-assistant-submit]");
    const clearBtn = document.querySelector("[data-assistant-clear]");
    const chips = document.querySelectorAll("[data-suggestion]");

    clearBtn?.addEventListener("click", () => {
        if (!textarea) return;
        textarea.value = "";
        textarea.focus();
    });

    if (textarea) {
        textarea.addEventListener("keydown", (e) => {
            if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
                e.preventDefault();
                form?.requestSubmit();
            }
        });
    }

    chips.forEach((chip) => {
        chip.addEventListener("click", () => {
            const text = chip.getAttribute("data-suggestion") || "";
            if (!textarea) return;
            textarea.value = text;
            textarea.focus();
            textarea.setSelectionRange(text.length, text.length);
        });
    });

    form?.addEventListener("submit", () => {
        if (!submitBtn) return;
        submitBtn.disabled = true;
        submitBtn.classList.add("is-loading");
        submitBtn.setAttribute("aria-busy", "true");
    });

    const copyBtn = document.querySelector("[data-copy-answer]");
    const answerEl = document.querySelector("[data-answer-text]");
    copyBtn?.addEventListener("click", async () => {
        const text = answerEl?.textContent?.trim() || "";
        if (!text) return;
        try {
            await navigator.clipboard.writeText(text);
            copyBtn.textContent = "Copied";
            setTimeout(() => {
                copyBtn.textContent = "Copy";
            }, 2000);
        } catch {
            copyBtn.textContent = "Copy failed";
            setTimeout(() => {
                copyBtn.textContent = "Copy";
            }, 2000);
        }
    });
})();
