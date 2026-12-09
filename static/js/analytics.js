(async function () {
    const fmtBytes = (b) => (window.CompressX ? window.CompressX.formatBytes(b) : `${b} bytes`);
    const fmtDate = (d) => (window.CompressX ? window.CompressX.formatDate(d) : d);
    const esc = (v) => (window.CompressX ? window.CompressX.escapeHtml(v) : String(v));

    let currentPage = 1;
    let totalJobs = 0;
    const perPage = 15;
    let cachedItems = [];

    async function fetchHistory(page = 1) {
        const response = await fetch(`/api/history?page=${page}&per_page=${perPage}`);
        if (!response.ok) return { items: [], total: 0, page: 1 };
        return response.json();
    }

    async function deleteHistoryItem(id) {
        const response = await fetch(`/api/history/${id}`, { method: "DELETE" });
        if (!response.ok) {
            if (window.CompressX) window.CompressX.toast("Failed to delete job", "error");
            return;
        }
        if (window.CompressX) window.CompressX.toast("History entry deleted", "success");
        await loadAll(currentPage);
    }

    function historyTable(jobs, allowDelete = false) {
        if (!jobs.length) {
            return '<div class="empty-state"><p>No compression jobs recorded yet.</p><a class="button primary" href="/compressor">Compress your first text</a></div>';
        }
        const rows = jobs.map((row) => {
            const deleteCol = allowDelete
                ? `<td><button class="btn-sm danger delete-job-btn" type="button" data-id="${row.id}">Delete</button></td>`
                : "";
            return `<tr>
                <td>${esc(row.original_filename)}</td>
                <td>${fmtBytes(row.original_bytes)}</td>
                <td>${row.payload_bits} bits</td>
                <td>${fmtBytes(row.container_bytes)}</td>
                <td>${row.payload_ratio == null ? "N/A" : row.payload_ratio + "%"}</td>
                <td>${row.file_ratio == null ? "N/A" : row.file_ratio + "%"}</td>
                <td><span class="badge badge-success">${esc(row.status || "success")}</span></td>
                <td>${esc(fmtDate(row.created_at))}</td>
                ${deleteCol}
            </tr>`;
        }).join("");

        return `<div class="scroll-table" style="max-height: 440px;">
            <table>
                <thead>
                    <tr>
                        <th>File</th>
                        <th>Original</th>
                        <th>Payload</th>
                        <th>Container</th>
                        <th>Payload Ratio</th>
                        <th>File Ratio</th>
                        <th>Status</th>
                        <th>Date</th>
                        ${allowDelete ? "<th>Actions</th>" : ""}
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
        </div>`;
    }

    function renderAnalyticsSummary(jobs) {
        const container = document.getElementById("analytics-content");
        const chartEl = document.getElementById("analytics-chart");
        if (!container) return;

        const payloadRatios = jobs.map((r) => r.payload_ratio).filter((v) => v != null);
        const fileRatios = jobs.map((r) => r.file_ratio).filter((v) => v != null);
        const bestSaved = payloadRatios.length
            ? `${(100 - Math.min(...payloadRatios)).toFixed(1)}%`
            : "N/A";
        const avgPayload = payloadRatios.length
            ? `${(payloadRatios.reduce((a, b) => a + b, 0) / payloadRatios.length).toFixed(1)}%`
            : "N/A";
        const avgFile = fileRatios.length
            ? `${(fileRatios.reduce((a, b) => a + b, 0) / fileRatios.length).toFixed(1)}%`
            : "N/A";
        const totalSymbols = jobs.reduce((sum, r) => sum + (r.original_symbols || 0), 0);

        container.innerHTML = `
            <article class="metric"><span>Best payload savings</span><strong>${bestSaved}</strong><small>Highest bit reduction</small></article>
            <article class="metric"><span>Avg. payload ratio</span><strong>${avgPayload}</strong><small>Bitstream vs raw UTF-8</small></article>
            <article class="metric"><span>Avg. file ratio</span><strong>${avgFile}</strong><small>Full .cxh vs raw UTF-8</small></article>
            <article class="metric"><span>Symbols processed</span><strong>${totalSymbols.toLocaleString()}</strong><small>Across recent jobs</small></article>
        `;

        if (chartEl) {
            if (!jobs.length) {
                chartEl.innerHTML = '<div class="empty-state">Run a compression job to view size comparisons.</div>';
            } else {
                const topJobs = jobs.slice(0, 8);
                chartEl.innerHTML = `<div class="chart-list">${topJobs.map((row) => {
                    const pct = row.payload_ratio == null ? 0 : Math.min(Math.max(row.payload_ratio, 4), 100);
                    return `<div class="chart-row">
                        <span class="chart-label" title="${esc(row.original_filename)}">${esc(row.original_filename)}</span>
                        <div class="chart-track"><div class="chart-fill" style="width:${pct}%"></div></div>
                        <span class="chart-value">${row.payload_ratio == null ? "N/A" : row.payload_ratio + "%"} (${fmtBytes(row.original_bytes)})</span>
                    </div>`;
                }).join("")}</div>`;
            }
        }

        const trendEl = document.getElementById("analytics-trend-chart");
        if (trendEl) {
            const points = jobs.slice().reverse().filter((r) => r.payload_ratio != null);
            if (points.length < 2) {
                trendEl.innerHTML = '<div class="empty-state">Run at least 2 compression jobs to view the trend line.</div>';
            } else {
                const w = 720;
                const h = 190;
                const pad = 28;
                const maxVal = Math.max(100, ...points.map((p) => p.payload_ratio));
                const coords = points.map((p, i) => {
                    const x = pad + (i / (points.length - 1)) * (w - pad * 2);
                    const y = h - pad - (p.payload_ratio / maxVal) * (h - pad * 2);
                    return { x, y, label: p.original_filename, val: p.payload_ratio };
                });
                const polyline = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
                const dots = coords.map((c) => `<circle cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="4.5" fill="#21c9c3"><title>${esc(c.label)}: ${c.val}%</title></circle>`).join("");
                trendEl.innerHTML = `<svg viewBox="0 0 ${w} ${h}" style="width:100%;height:auto;display:block;">
                    <line x1="${pad}" y1="${h - pad}" x2="${w - pad}" y2="${h - pad}" stroke="rgba(148,163,219,0.22)" />
                    <line x1="${pad}" y1="${pad}" x2="${pad}" y2="${h - pad}" stroke="rgba(148,163,219,0.22)" />
                    <polyline fill="none" stroke="#7667f5" stroke-width="2.5" points="${polyline}" />
                    ${dots}
                </svg>`;
            }
        }
    }

    async function renderHistogram(text) {
        const histEl = document.getElementById("analytics-histogram");
        if (!histEl) return;
        const res = await fetch("/api/analyze", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text: text || "" }),
        });
        if (!res.ok) return;
        const data = await res.json();
        const entries = Object.entries(data.frequency || {}).sort((a, b) => b[1] - a[1]).slice(0, 16);
        if (!entries.length) {
            histEl.innerHTML = '<div class="empty-state">Enter text above to plot symbol frequencies.</div>';
            return;
        }
        const maxFreq = entries[0][1];
        histEl.innerHTML = `<div class="chart-list">${entries.map(([sym, freq]) => {
            const pct = Math.max(4, Math.round((freq / maxFreq) * 100));
            const label = sym === " " ? "Space" : sym === "\n" ? "Newline" : sym;
            return `<div class="chart-row">
                <span class="chart-label">${esc(label)}</span>
                <div class="chart-track"><div class="chart-fill" style="width:${pct}%"></div></div>
                <span class="chart-value">${freq}</span>
            </div>`;
        }).join("")}</div>`;
    }

    function wireDeleteButtons(root) {
        if (!root) return;
        root.querySelectorAll(".delete-job-btn").forEach((btn) => {
            btn.addEventListener("click", () => deleteHistoryItem(btn.getAttribute("data-id")));
        });
    }

    async function loadAll(page = 1) {
        currentPage = page;
        const data = await fetchHistory(page);
        const jobs = data.items || [];
        totalJobs = data.total || 0;
        cachedItems = jobs;

        const jobsElement = document.getElementById("metric-jobs");
        if (jobsElement) {
            jobsElement.textContent = totalJobs;
            document.getElementById("metric-original").textContent = fmtBytes(jobs.reduce((sum, r) => sum + r.original_bytes, 0));
            document.getElementById("metric-container").textContent = fmtBytes(jobs.reduce((sum, r) => sum + r.container_bytes, 0));
            const ratios = jobs.map((r) => r.file_ratio).filter((v) => v != null);
            const saved = ratios.length ? Math.round(ratios.reduce((sum, v) => sum + (100 - v), 0) / ratios.length) : null;
            document.getElementById("metric-saved").textContent = saved == null ? "N/A" : `${saved}%`;

            const recent = document.getElementById("recent-history");
            if (recent) recent.innerHTML = historyTable(jobs.slice(0, 8), false);
        }

        const analyticsHistory = document.getElementById("analytics-history");
        if (analyticsHistory) {
            renderAnalyticsSummary(jobs);
            analyticsHistory.innerHTML = historyTable(jobs, false);
        }

        const historyTableElement = document.getElementById("history-table");
        if (historyTableElement) {
            renderHistoryView(jobs);
        }
    }

    function renderHistoryView(jobs) {
        const historyTableElement = document.getElementById("history-table");
        const countBadge = document.getElementById("history-count");
        const pagination = document.getElementById("history-pagination");
        const pageInfo = document.getElementById("history-page-info");
        const prevBtn = document.getElementById("history-prev");
        const nextBtn = document.getElementById("history-next");

        if (countBadge) countBadge.textContent = `${totalJobs} total jobs`;
        historyTableElement.innerHTML = historyTable(jobs, true);
        wireDeleteButtons(historyTableElement);

        if (pagination) {
            const totalPages = Math.max(1, Math.ceil(totalJobs / perPage));
            pagination.hidden = totalPages <= 1;
            if (pageInfo) pageInfo.textContent = `Page ${currentPage} of ${totalPages}`;
            if (prevBtn) prevBtn.disabled = currentPage <= 1;
            if (nextBtn) nextBtn.disabled = currentPage >= totalPages;
        }
    }

    const searchInput = document.getElementById("history-search");
    if (searchInput) {
        searchInput.addEventListener("input", () => {
            const q = searchInput.value.trim().toLowerCase();
            const filtered = q
                ? cachedItems.filter((item) => String(item.original_filename).toLowerCase().includes(q))
                : cachedItems;
            renderHistoryView(filtered);
        });
    }

    const prevBtn = document.getElementById("history-prev");
    const nextBtn = document.getElementById("history-next");
    if (prevBtn) prevBtn.addEventListener("click", () => { if (currentPage > 1) loadAll(currentPage - 1); });
    if (nextBtn) nextBtn.addEventListener("click", () => loadAll(currentPage + 1));

    const clearHistoryBtn = document.getElementById("clear-history-btn");
    if (clearHistoryBtn) {
        clearHistoryBtn.addEventListener("click", async () => {
            const response = await fetch("/api/history", { method: "DELETE" });
            if (response.ok) {
                if (window.CompressX) window.CompressX.toast("All history cleared", "success");
                const histInput = document.getElementById("histogram-input");
    if (histInput) {
        histInput.addEventListener("input", () => renderHistogram(histInput.value));
        renderHistogram(histInput.value);
    }

    await loadAll(1);
            } else if (window.CompressX) {
                window.CompressX.toast("Failed to clear history", "error");
            }
        });
    }

    const histInput = document.getElementById("histogram-input");
    if (histInput) {
        histInput.addEventListener("input", () => renderHistogram(histInput.value));
        renderHistogram(histInput.value);
    }

    await loadAll(1);
})();
