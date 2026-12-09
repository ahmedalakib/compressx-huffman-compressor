document.addEventListener("DOMContentLoaded", () => {
    const toggle = document.querySelector(".nav-toggle");
    const links = document.querySelector(".nav-links");
    if (toggle && links) {
        toggle.addEventListener("click", () => {
            const open = toggle.getAttribute("aria-expanded") === "true";
            toggle.setAttribute("aria-expanded", String(!open));
            links.classList.toggle("open", !open);
        });

        links.querySelectorAll("a").forEach((link) => {
            link.addEventListener("click", () => {
                toggle.setAttribute("aria-expanded", "false");
                links.classList.remove("open");
            });
        });

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && links.classList.contains("open")) {
                toggle.setAttribute("aria-expanded", "false");
                links.classList.remove("open");
                toggle.focus();
            }
        });
    }

    const themeBtn = document.getElementById("theme-toggle");
    if (themeBtn) {
        const updateThemeButton = () => {
            const theme = document.documentElement.getAttribute("data-theme") || "dark";
            themeBtn.setAttribute("aria-pressed", String(theme === "light"));
            themeBtn.setAttribute("title", theme === "light" ? "Switch to dark theme" : "Switch to light theme");
        };
        updateThemeButton();
        themeBtn.addEventListener("click", () => {
            const current = document.documentElement.getAttribute("data-theme") || "dark";
            const next = current === "dark" ? "light" : "dark";
            document.documentElement.setAttribute("data-theme", next);
            localStorage.setItem("compressx-theme", next);
            updateThemeButton();
            window.dispatchEvent(new CustomEvent("compressx:themechange", { detail: { theme: next } }));
        });
    }

    const header = document.getElementById("site-header");
    if (header) {
        const onScroll = () => header.classList.toggle("scrolled", window.scrollY > 8);
        window.addEventListener("scroll", onScroll, { passive: true });
        onScroll();
    }
});

window.CompressX = {
    toast(message, type = "info") {
        const region = document.getElementById("toast-region");
        if (!region) return;
        const item = document.createElement("div");
        item.className = `toast toast-${type}`;
        item.setAttribute("role", "status");

        const text = document.createElement("span");
        text.textContent = message;

        const closeBtn = document.createElement("button");
        closeBtn.type = "button";
        closeBtn.className = "toast-close";
        closeBtn.setAttribute("aria-label", "Dismiss notification");
        closeBtn.innerHTML = "&times;";

        const dismiss = () => {
            item.classList.remove("show");
            setTimeout(() => item.remove(), 200);
        };

        closeBtn.addEventListener("click", dismiss);
        item.appendChild(text);
        item.appendChild(closeBtn);
        region.appendChild(item);

        requestAnimationFrame(() => item.classList.add("show"));
        setTimeout(dismiss, 3600);
    },

    formatBytes(bytes) {
        if (bytes == null || Number.isNaN(Number(bytes))) return "—";
        const n = Number(bytes);
        if (n < 1024) return `${n} B`;
        if (n < 1024 * 1024) return `${(n / 1024).toFixed(2)} KB`;
        return `${(n / (1024 * 1024)).toFixed(2)} MB`;
    },

    formatDate(value) {
        if (!value) return "—";
        const normalized = value.includes("T") ? value : value.replace(" ", "T") + "Z";
        const date = new Date(normalized);
        if (Number.isNaN(date.getTime())) return value;
        return date.toLocaleString(undefined, {
            month: "short",
            day: "numeric",
            hour: "2-digit",
            minute: "2-digit",
        });
    },

    escapeHtml(value) {
        const span = document.createElement("span");
        span.textContent = String(value);
        return span.innerHTML;
    },

    async copyText(text, label = "Copied to clipboard") {
        if (!text) return;
        try {
            if (navigator.clipboard && window.isSecureContext) {
                await navigator.clipboard.writeText(text);
            } else {
                const textarea = document.createElement("textarea");
                textarea.value = text;
                textarea.setAttribute("readonly", "");
                textarea.style.position = "fixed";
                textarea.style.opacity = "0";
                document.body.appendChild(textarea);
                textarea.select();
                const copied = document.execCommand("copy");
                textarea.remove();
                if (!copied) throw new Error("copy failed");
            }
            this.toast(label, "success");
        } catch {
            this.toast("Clipboard access unavailable", "error");
        }
    },
};
