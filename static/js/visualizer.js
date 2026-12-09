(function () {
    let events = [];
    let codes = {};
    let frequencies = {};
    let step = 0;
    let timer = null;
    let speed = 1.0;
    let svgRef = null;
    let zoomBehavior = null;
    let nodeSelection = null;
    let linkSelection = null;

    const scrubber = document.getElementById("step-scrubber");
    const speedSlider = document.getElementById("speed-slider");
    const speedLabel = document.getElementById("speed-label");

    function escapeHtml(value) {
        return window.CompressX
            ? window.CompressX.escapeHtml(value)
            : String(value).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;" })[c]);
    }

    function formatSymbol(symbol) {
        if (symbol === null) return "∑";
        if (symbol === " ") return "SP";
        if (symbol === "\n") return "NL";
        if (symbol === "\t") return "TAB";
        return symbol;
    }

    function highlightTableRow(symbol) {
        const rows = document.querySelectorAll("#viz-codes-table tbody tr");
        rows.forEach((tr) => {
            const matches = symbol !== null && tr.dataset.symbol === symbol;
            tr.classList.toggle("row-active", matches);
        });
    }

    function highlightSymbolPath(symbol) {
        if (!nodeSelection || !linkSelection) return;
        if (symbol == null) {
            updateTreeHighlights();
            return;
        }
        const targetNode = nodeSelection.data().find((d) => d.data.symbol === symbol);
        if (!targetNode) return;
        const pathNodes = new Set(targetNode.ancestors().map((d) => d.data.order));
        nodeSelection.select("circle").transition().duration(120)
            .attr("stroke", (d) => (pathNodes.has(d.data.order) ? "#fbbf24" : "#5b6ea8"))
            .attr("stroke-width", (d) => (pathNodes.has(d.data.order) ? 3.8 : 2));
        linkSelection.transition().duration(120)
            .attr("stroke", (d) => (pathNodes.has(d.target.data.order) && pathNodes.has(d.source.data.order) ? "#fbbf24" : "#21c9c3"))
            .attr("stroke-opacity", (d) => (pathNodes.has(d.target.data.order) && pathNodes.has(d.source.data.order) ? 1 : 0.2))
            .attr("stroke-width", (d) => (pathNodes.has(d.target.data.order) && pathNodes.has(d.source.data.order) ? 3.4 : 1.6));
    }

    function renderFrequencyChart(freqMap) {
        const container = document.getElementById("viz-freq-chart");
        if (!container) return;
        const entries = Object.entries(freqMap || {}).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
        if (!entries.length) {
            container.innerHTML = '<div class="empty-state">No symbols.</div>';
            return;
        }
        const maxVal = entries[0][1];
        container.innerHTML = entries.map(([sym, count]) => {
            const pct = Math.max(6, Math.round((count / maxVal) * 100));
            return `<div class="chart-row" style="grid-template-columns:64px minmax(0,1fr) 44px;">
                <span class="chart-label">${escapeHtml(formatSymbol(sym))}</span>
                <div class="chart-track"><div class="chart-fill" style="width:${pct}%"></div></div>
                <span class="chart-value">${count}</span>
            </div>`;
        }).join("");
    }

    function renderCodesTable(codeMap) {
        const container = document.getElementById("viz-codes-table");
        if (!container) return;
        const entries = Object.entries(codeMap || {}).sort((a, b) => a[1].length - b[1].length || a[0].localeCompare(b[0]));
        if (!entries.length) {
            container.innerHTML = '<div class="empty-state">No codes for empty input.</div>';
            return;
        }
        const rows = entries
            .map(([sym, code], idx) => `<tr data-sym-idx="${idx}" style="cursor:pointer;"><td>${escapeHtml(sym === " " ? "Space (␣)" : sym === "\n" ? "Newline (↵)" : sym)}</td><td><span class="code-pill">${escapeHtml(code)}</span></td><td>${code.length} bits</td></tr>`)
            .join("");
        container.innerHTML = `<table><thead><tr><th>Symbol</th><th>Huffman Code</th><th>Length</th></tr></thead><tbody>${rows}</tbody></table>`;
        container.querySelectorAll("tbody tr").forEach((tr) => {
            const sym = entries[Number(tr.getAttribute("data-sym-idx"))][0];
            tr.dataset.symbol = sym;
            tr.addEventListener("mouseenter", () => highlightSymbolPath(sym));
            tr.addEventListener("mouseleave", () => highlightSymbolPath(null));
        });
    }

    function renderTree(root) {
        const canvas = document.getElementById("tree-canvas");
        const tooltip = document.getElementById("tree-tooltip");
        canvas.replaceChildren();
        nodeSelection = null;
        linkSelection = null;
        svgRef = null;

        if (!root) {
            canvas.innerHTML = '<div class="empty-state">No tree for empty input.</div>';
            return;
        }
        if (!window.d3) {
            canvas.innerHTML = `<pre>${escapeHtml(JSON.stringify(root, null, 2))}</pre>`;
            return;
        }

        const width = Math.max(canvas.clientWidth, 340);
        const height = 480;
        const svg = d3.select(canvas)
            .append("svg")
            .attr("xmlns", "http://www.w3.org/2000/svg")
            .attr("width", "100%")
            .attr("height", height)
            .attr("viewBox", `0 0 ${width} ${height}`);

        const g = svg.append("g");
        zoomBehavior = d3.zoom()
            .scaleExtent([0.45, 2.8])
            .on("zoom", (event) => g.attr("transform", event.transform));
        svg.call(zoomBehavior);
        svg.call(zoomBehavior.transform, d3.zoomIdentity.translate(40, 44));
        svgRef = svg;

        const hierarchy = d3.hierarchy(root, (node) => [node.left, node.right].filter(Boolean));
        const layout = d3.tree().size([Math.max(width - 80, 240), height - 96]);
        layout(hierarchy);

        const linkGroup = g.append("g");
        linkSelection = linkGroup.selectAll("path")
            .data(hierarchy.links())
            .join("path")
            .attr("d", d3.linkVertical().x((d) => d.x).y((d) => d.y))
            .attr("fill", "none")
            .attr("stroke", "#21c9c3")
            .attr("stroke-width", 2)
            .attr("stroke-opacity", 0.55);

        linkGroup.selectAll("text.edge")
            .data(hierarchy.links())
            .join("text")
            .attr("class", "edge")
            .attr("x", (d) => (d.source.x + d.target.x) / 2 + (d.target.data === d.source.data.right ? 10 : -10))
            .attr("y", (d) => (d.source.y + d.target.y) / 2)
            .attr("fill", "#cbd5f5")
            .attr("font-size", "12px")
            .attr("font-family", "JetBrains Mono, monospace")
            .attr("text-anchor", "middle")
            .text((d) => (d.target.data === d.source.data.right ? "1" : "0"));

        nodeSelection = g.selectAll("g.node")
            .data(hierarchy.descendants())
            .join("g")
            .attr("class", "node")
            .attr("transform", (d) => `translate(${d.x},${d.y})`)
            .style("cursor", "pointer");

        nodeSelection.append("circle")
            .attr("r", 24)
            .attr("fill", (d) => (d.data.symbol === null ? "#121a30" : "#1c2547"))
            .attr("stroke", (d) => (d.data.symbol === null ? "#21c9c3" : "#7667f5"))
            .attr("stroke-width", 2.2);

        nodeSelection.append("text")
            .attr("text-anchor", "middle")
            .attr("dy", "-0.12em")
            .attr("fill", "#ffffff")
            .attr("font-weight", "700")
            .attr("font-size", "13px")
            .text((d) => formatSymbol(d.data.symbol));

        nodeSelection.append("text")
            .attr("text-anchor", "middle")
            .attr("dy", "1.22em")
            .attr("fill", "#21c9c3")
            .attr("font-size", "11px")
            .attr("font-family", "JetBrains Mono, monospace")
            .text((d) => d.data.frequency);

        nodeSelection
            .on("mouseenter", (event, d) => {
                const sym = d.data.symbol;
                if (sym !== null) {
                    highlightTableRow(sym);
                    highlightSymbolPath(sym);
                }
                if (!tooltip) return;
                const label = sym === null ? "Internal Merge Node (∑)" : `Symbol: ${formatSymbol(sym)}`;
                const codeInfo = sym !== null && codes[sym] ? `<br>Code: <code>${escapeHtml(codes[sym])}</code>` : "";
                tooltip.innerHTML = `<strong>${escapeHtml(label)}</strong><br>Frequency: ${d.data.frequency}${codeInfo}`;
                tooltip.style.opacity = "1";
                const rect = canvas.getBoundingClientRect();
                tooltip.style.left = `${event.clientX - rect.left + 12}px`;
                tooltip.style.top = `${event.clientY - rect.top - 10}px`;
            })
            .on("mouseleave", () => {
                highlightTableRow(null);
                highlightSymbolPath(null);
                if (tooltip) tooltip.style.opacity = "0";
            });
    }

    function updateTreeHighlights() {
        if (!nodeSelection || !linkSelection) return;
        const revealedOrders = new Set();
        for (let i = 0; i < step; i += 1) {
            const ev = events[i];
            if (ev.parent) revealedOrders.add(ev.parent.order);
            if (ev.left) revealedOrders.add(ev.left.order);
            if (ev.right) revealedOrders.add(ev.right.order);
        }

        const activeEvent = step > 0 ? events[step - 1] : null;
        const activeOrders = new Set();
        if (activeEvent) {
            if (activeEvent.parent) activeOrders.add(activeEvent.parent.order);
            if (activeEvent.left) activeOrders.add(activeEvent.left.order);
            if (activeEvent.right) activeOrders.add(activeEvent.right.order);
        }

        nodeSelection.transition().duration(150).style("opacity", (d) => {
            if (step === events.length || d.data.symbol !== null) return 1;
            return revealedOrders.has(d.data.order) ? 1 : 0.25;
        });

        nodeSelection.select("circle").transition().duration(150)
            .attr("stroke", (d) => {
                if (activeOrders.has(d.data.order)) return "#21c9c3";
                return d.data.symbol === null ? "#5b6ea8" : "#7667f5";
            })
            .attr("stroke-width", (d) => (activeOrders.has(d.data.order) ? 3.5 : 2.2));

        linkSelection.transition().duration(150)
            .attr("stroke", "#21c9c3")
            .attr("stroke-opacity", (d) => {
                if (activeEvent && activeEvent.parent && d.source.data.order === activeEvent.parent.order) return 0.95;
                if (step === events.length || revealedOrders.has(d.source.data.order)) return 0.55;
                return 0.14;
            })
            .attr("stroke-width", (d) => (activeEvent && activeEvent.parent && d.source.data.order === activeEvent.parent.order ? 3 : 1.8));
    }

    function showStep(index) {
        step = Math.max(0, Math.min(index, events.length));
        if (scrubber) scrubber.value = String(step);
        const status = document.getElementById("merge-status");

        if (events.length === 0) {
            status.textContent = "Single or empty symbol — no merges needed.";
        } else if (step === 0) {
            status.textContent = `Ready (0/${events.length}): one leaf node created for each unique symbol.`;
        } else {
            const ev = events[step - 1];
            const leftName = formatSymbol(ev.left_symbol);
            const rightName = formatSymbol(ev.right_symbol);
            status.textContent = `Step ${step}/${events.length}: merged ${leftName} (${ev.left_frequency}) + ${rightName} (${ev.right_frequency}) → ${ev.merged_frequency}`;
        }

        document.getElementById("step-back").disabled = step <= 0;
        document.getElementById("step-forward").disabled = step >= events.length;
        updateTreeHighlights();
    }

    function stopTimer() {
        if (timer) clearInterval(timer);
        timer = null;
        document.getElementById("play-toggle").textContent = "Play";
    }

    function startTimer() {
        stopTimer();
        if (step >= events.length) showStep(0);
        document.getElementById("play-toggle").textContent = "Pause";
        const intervalMs = Math.max(220, Math.round(900 / speed));
        timer = setInterval(() => {
            if (step >= events.length) {
                stopTimer();
                return;
            }
            showStep(step + 1);
        }, intervalMs);
    }

    async function buildVisualization() {
        stopTimer();
        const text = document.getElementById("visualizer-input").value;
        const response = await fetch("/api/visualize", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text }),
        });
        const data = await response.json();
        if (!response.ok) {
            document.getElementById("merge-status").textContent = data.error || "Failed to visualize";
            return;
        }
        events = data.merge_events || [];
        codes = data.codes || {};
        frequencies = data.frequency || {};
        if (scrubber) {
            scrubber.max = String(events.length);
            scrubber.value = String(events.length);
        }
        renderTree(data.tree);
        renderFrequencyChart(frequencies);
        renderCodesTable(codes);
        showStep(events.length);
    }

    document.getElementById("visualize-button").addEventListener("click", buildVisualization);
    document.getElementById("step-forward").addEventListener("click", () => { stopTimer(); showStep(step + 1); });
    document.getElementById("step-back").addEventListener("click", () => { stopTimer(); showStep(step - 1); });
    document.getElementById("reset-tree").addEventListener("click", () => { stopTimer(); showStep(0); });
    document.getElementById("zoom-reset").addEventListener("click", () => {
        if (svgRef && zoomBehavior) {
            svgRef.transition().duration(250).call(zoomBehavior.transform, d3.zoomIdentity.translate(40, 44));
        }
    });

    if (scrubber) {
        scrubber.addEventListener("input", () => {
            stopTimer();
            showStep(Number(scrubber.value));
        });
    }

    if (speedSlider) {
        speedSlider.addEventListener("input", () => {
            speed = Number(speedSlider.value);
            if (speedLabel) speedLabel.textContent = `${speed.toFixed(1)}x`;
            if (timer) startTimer();
        });
    }

    document.getElementById("play-toggle").addEventListener("click", () => {
        if (timer) stopTimer();
        else startTimer();
    });

    document.getElementById("export-svg-btn").addEventListener("click", () => {
        const svgEl = document.querySelector("#tree-canvas svg");
        if (!svgEl) return;
        const serializer = new XMLSerializer();
        const source = serializer.serializeToString(svgEl);
        const blob = new Blob([source], { type: "image/svg+xml;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "huffman-tree.svg";
        a.click();
        URL.revokeObjectURL(url);
        if (window.CompressX) window.CompressX.toast("Exported huffman-tree.svg", "success");
    });

    document.getElementById("export-png-btn").addEventListener("click", () => {
        const svgEl = document.querySelector("#tree-canvas svg");
        if (!svgEl) return;
        const serializer = new XMLSerializer();
        const source = serializer.serializeToString(svgEl);
        const svgBlob = new Blob([source], { type: "image/svg+xml;charset=utf-8" });
        const url = URL.createObjectURL(svgBlob);
        const img = new Image();
        img.onload = () => {
            const canvas = document.createElement("canvas");
            const vb = svgEl.viewBox.baseVal;
            canvas.width = (vb && vb.width ? vb.width : 800) * 2;
            canvas.height = (vb && vb.height ? vb.height : 480) * 2;
            const ctx = canvas.getContext("2d");
            ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue("--bg") || "#070b16";
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
            URL.revokeObjectURL(url);
            canvas.toBlob((pngBlob) => {
                const pngUrl = URL.createObjectURL(pngBlob);
                const a = document.createElement("a");
                a.href = pngUrl;
                a.download = "huffman-tree.png";
                a.click();
                URL.revokeObjectURL(pngUrl);
                if (window.CompressX) window.CompressX.toast("Exported huffman-tree.png", "success");
            });
        };
        img.src = url;
    });

    document.getElementById("fullscreen-btn").addEventListener("click", () => {
        const panel = document.getElementById("visualizer-panel");
        if (!panel) return;
        if (!document.fullscreenElement) {
            panel.requestFullscreen?.();
        } else {
            document.exitFullscreen?.();
        }
    });

    document.querySelectorAll(".viz-preset").forEach((chip) => {
        chip.addEventListener("click", () => {
            document.getElementById("visualizer-input").value = chip.getAttribute("data-sample") || "";
            buildVisualization();
        });
    });

    buildVisualization();
})();
