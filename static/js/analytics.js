(async function () {
    const fmtBytes = (b) => (window.CompressX ? window.CompressX.formatBytes(b) : `${b} bytes`);
    const fmtDate = (d) => (window.CompressX ? window.CompressX.formatDate(d) : d);
    const esc = (v) => (window.CompressX ? window.CompressX.escapeHtml(v) : String(v));

    let currentPage = 1;
    let totalJobs = 0;
    const perPage = 15;
    let cachedItems = [];
    let sortField = "id";
    let sortDir = -1;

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

    function emptyStateHtml(msg) {
        return `<div class="empty-state">
            <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" style="opacity:0.6;" aria-hidden="true"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg>
            <p>${esc(msg)}</p>
            <a class="button primary" href="/compressor">Compress your first text</a>
        </div>`;
    }

    function historyTable(jobs, allowActions = false) {
        if (!jobs.length) return emptyStateHtml("No compression jobs recorded yet.");
        const rows = jobs.map((row) => {
            const downloadCell = allowActions && row.download_url
                ? `<a class="btn-sm secondary" href="${esc(row.download_url)}">Download</a>`
                : "";
            const actionsCol = allowActions
                ? `<td><div class="playback">${downloadCell}<button class="btn-sm danger delete-job-btn" type="button" data-id="${row.id}">Delete</button></div></td>`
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
                ${actionsCol}
            </tr>`;
        }).join("");

        const sortable = allowActions ? 'data-sort="original_filename" tabindex="0"' : "";
        const sortBytes = allowActions ? 'data-sort="original_bytes" tabindex="0"' : "";
        const sortRatio = allowActions ? 'data-sort="payload_ratio" tabindex="0"' : "";
        const sortDate = allowActions ? 'data-sort="id" tabindex="0"' : "";

        return `<div class="full-table">
            <table>
                <thead>
                    <tr>
                        <th ${sortable}>File</th>
                        <th ${sortBytes}>Original</th>
                        <th>Payload</th>
                        <th>Container</th>
                        <th ${sortRatio}>Payload Ratio</th>
                        <th>File Ratio</th>
                        <th>Status</th>
                        <th ${sortDate}>Date</th>
                        ${allowActions ? "<th>Actions</th>" : ""}
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
        </div>`;
    }

    function renderD3TrendChart(jobs) {
        const trendEl = document.getElementById("analytics-trend-chart");
        if (!trendEl) return;
        const points = jobs.slice().reverse().filter((r) => r.payload_ratio != null);
        if (points.length < 2) {
            trendEl.innerHTML = emptyStateHtml("Run at least 2 compression jobs to view the trend line.");
            return;
        }
        if (!window.d3) return;
        trendEl.replaceChildren();
        const w = 480;
        const h = 190;
        const pad = 32;
        const svg = d3.select(trendEl).append("svg").attr("viewBox", `0 0 ${w} ${h}`).style("width", "100%").style("height", "auto");
        const x = d3.scaleLinear().domain([0, points.length - 1]).range([pad, w - pad]);
        const yMax = Math.max(100, d3.max(points, (d) => d.payload_ratio));
        const y = d3.scaleLinear().domain([0, yMax]).range([h - pad, pad]);

        svg.append("g").attr("transform", `translate(0,${h - pad})`).call(d3.axisBottom(x).ticks(4).tickFormat((i) => `#${Math.round(i) + 1}`)).style("color", "var(--text-dim)");
        svg.append("g").attr("transform", `translate(${pad},0)`).call(d3.axisLeft(y).ticks(4).tickFormat((v) => `${v}%`)).style("color", "var(--text-dim)");

        const line = d3.line().x((_, i) => x(i)).y((d) => y(d.payload_ratio));
        svg.append("path").datum(points).attr("fill", "none").attr("stroke", "var(--primary)").attr("stroke-width", 2.5).attr("d", line);
        svg.selectAll("circle").data(points).join("circle")
            .attr("cx", (_, i) => x(i)).attr("cy", (d) => y(d.payload_ratio)).attr("r", 4.5).attr("fill", "var(--accent)")
            .append("title").text((d) => `${d.original_filename}: ${d.payload_ratio}%`);
    }

    function renderD3ScatterChart(jobs) {
        const scatterEl = document.getElementById("analytics-scatter-chart");
        if (!scatterEl) return;
        const pts = jobs.filter((r) => r.payload_ratio != null && r.original_bytes > 0);
        if (!pts.length) {
            scatterEl.innerHTML = emptyStateHtml("Run a compression job to compare input size vs savings.");
            return;
        }
        if (!window.d3) return;
        scatterEl.replaceChildren();
        const w = 480;
        const h = 190;
        const pad = 34;
        const svg = d3.select(scatterEl).append("svg").attr("viewBox", `0 0 ${w} ${h}`).style("width", "100%").style("height", "auto");
        const x = d3.scaleLinear().domain([0, d3.max(pts, (d) => d.original_bytes) * 1.1]).range([pad, w - pad]);
        const y = d3.scaleLinear().domain([-20, 100]).range([h - pad, pad]);

        svg.append("g").attr("transform", `translate(0,${h - pad})`).call(d3.axisBottom(x).ticks(4).tickFormat((v) => fmtBytes(v))).style("color", "var(--text-dim)");
        svg.append("g").attr("transform", `translate(${pad},0)`).call(d3.axisLeft(y).ticks(4).tickFormat((v) => `${v}%`)).style("color", "var(--text-dim)");

        svg.selectAll("circle").data(pts).join("circle")
            .attr("cx", (d) => x(d.original_bytes))
            .attr("cy", (d) => y(100 - d.payload_ratio))
            .attr("r", 5)
            .attr("fill", "var(--accent)")
            .attr("fill-opacity", 0.85)
            .append("title").text((d) => `${d.original_filename}: ${fmtBytes(d.original_bytes)} → ${(100 - d.payload_ratio).toFixed(1)}% saved`);
    }

    function renderAnalyticsSummary(jobs) {
        const container = document.getElementById("analytics-content");
        if (!container) return;

        const payloadRatios = jobs.map((r) => r.payload_ratio).filter((v) => v != null);
        const fileRatios = jobs.map((r) => r.file_ratio).filter((v) => v != null);
        const bestSaved = payloadRatios.length ? `${(100 - Math.min(...payloadRatios)).toFixed(1)}%` : "N/A";
        const avgPayload = payloadRatios.length ? `${(payloadRatios.reduce((a, b) => a + b, 0) / payloadRatios.length).toFixed(1)}%` : "N/A";
        const avgFile = fileRatios.length ? `${(fileRatios.reduce((a, b) => a + b, 0) / fileRatios.length).toFixed(1)}%` : "N/A";
        const totalSymbols = jobs.reduce((sum, r) => sum + (r.original_symbols || 0), 0);

        container.innerHTML = `
            <article class="metric"><div class="metric-head"><span>Best payload savings</span></div><strong>${bestSaved}</strong><small>Highest bit reduction</small></article>
            <article class="metric"><div class="metric-head"><span>Avg. payload ratio</span></div><strong>${avgPayload}</strong><small>Bitstream vs raw UTF-8</small></article>
            <article class="metric"><div class="metric-head"><span>Avg. file ratio</span></div><strong>${avgFile}</strong><small>Full .cxh vs raw UTF-8</small></article>
            <article class="metric"><div class="metric-head"><span>Symbols processed</span></div><strong>${totalSymbols.toLocaleString()}</strong><small>Across recent jobs</small></article>
        `;

        renderD3TrendChart(jobs);
        renderD3ScatterChart(jobs);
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

    function wireHistoryInteractions(root) {
        if (!root) return;
        root.querySelectorAll(".delete-job-btn").forEach((btn) => {
            btn.addEventListener("click", () => deleteHistoryItem(btn.getAttribute("data-id")));
        });
        root.querySelectorAll("th[data-sort]").forEach((th) => {
            const onSort = () => {
                const field = th.getAttribute("data-sort");
                if (sortField === field) sortDir *= -1;
                else { sortField = field; sortDir = 1; }
                applyFilterAndSort();
            };
            th.addEventListener("click", onSort);
            th.addEventListener("keydown", (e) => {
                if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onSort(); }
            });
        });
    }

    function applyFilterAndSort() {
        const searchInput = document.getElementById("history-search");
        const q = searchInput ? searchInput.value.trim().toLowerCase() : "";
        let list = q
            ? cachedItems.filter((item) => String(item.original_filename).toLowerCase().includes(q))
            : cachedItems.slice();

        list.sort((a, b) => {
            const va = a[sortField];
            const vb = b[sortField];
            if (va == null && vb == null) return 0;
            if (va == null) return 1;
            if (vb == null) return -1;
            if (typeof va === "string") return sortDir * va.localeCompare(vb);
            return sortDir * (va - vb);
        });
        renderHistoryView(list);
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
        wireHistoryInteractions(historyTableElement);

        if (pagination) {
            const totalPages = Math.max(1, Math.ceil(totalJobs / perPage));
            pagination.hidden = totalPages <= 1;
            if (pageInfo) pageInfo.textContent = `Page ${currentPage} of ${totalPages}`;
            if (prevBtn) prevBtn.disabled = currentPage <= 1;
            if (nextBtn) nextBtn.disabled = currentPage >= totalPages;
        }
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
            applyFilterAndSort();
        }
    }

    const searchInput = document.getElementById("history-search");
    if (searchInput) searchInput.addEventListener("input", applyFilterAndSort);

    const prevBtn = document.getElementById("history-prev");
    const nextBtn = document.getElementById("history-next");
    if (prevBtn) prevBtn.addEventListener("click", () => { if (currentPage > 1) loadAll(currentPage - 1); });
    if (nextBtn) nextBtn.addEventListener("click", () => loadAll(currentPage + 1));

    const clearHistoryBtn = document.getElementById("clear-history-btn");
    const dialog = document.getElementById("clear-history-dialog");
    const cancelBtn = document.getElementById("dialog-cancel-btn");
    const confirmBtn = document.getElementById("dialog-confirm-btn");

    if (clearHistoryBtn && dialog) {
        clearHistoryBtn.addEventListener("click", () => dialog.showModal());
        cancelBtn?.addEventListener("click", () => dialog.close());
        confirmBtn?.addEventListener("click", async () => {
            dialog.close();
            const response = await fetch("/api/history", { method: "DELETE" });
            if (response.ok) {
                if (window.CompressX) window.CompressX.toast("All history cleared", "success");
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
