document.addEventListener("DOMContentLoaded", () => {
    const toggle = document.querySelector(".nav-toggle");
    const links = document.querySelector(".nav-links");
    if (toggle && links) {
        toggle.addEventListener("click", () => {
            const open = toggle.getAttribute("aria-expanded") === "true";
            toggle.setAttribute("aria-expanded", String(!open));
            links.classList.toggle("open", !open);
        });
    }
});

window.CompressX = {
    toast(message, type = "info") {
        const region = document.getElementById("toast-region");
        if (!region) return;
        const item = document.createElement("div");
        item.className = `toast toast-${type}`;
        item.textContent = message;
        region.appendChild(item);
        requestAnimationFrame(() => item.classList.add("show"));
        setTimeout(() => {
            item.classList.remove("show");
            setTimeout(() => item.remove(), 220);
        }, 2800);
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
            await navigator.clipboard.writeText(text);
            this.toast(label, "success");
        } catch {
            this.toast("Clipboard access unavailable", "error");
        }
    },
};
