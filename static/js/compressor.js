(function () {
    const textInput = document.getElementById("text-input");
    const status = document.getElementById("action-status");
    const downloadLink = document.getElementById("download-link");
    const counter = document.getElementById("input-counter");
    const activeFilenameEl = document.getElementById("active-filename");
    const savingsBadge = document.getElementById("savings-badge");
    const copyBitsBtn = document.getElementById("copy-bits-button");
    const encodedOutput = document.getElementById("encoded-output");

    let activeFilename = "compressx.txt";
    const encoder = new TextEncoder();

    function escapeHtml(value) {
        return window.CompressX
            ? window.CompressX.escapeHtml(value)
            : String(value).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;" })[c]);
    }

    function formatSymbol(symbol) {
        if (symbol === " ") return "Space (␣)";
        if (symbol === "\n") return "Newline (↵)";
        if (symbol === "\t") return "Tab (⇥)";
        return symbol;
    }

    function updateCounter() {
        const val = textInput.value;
        const bytes = encoder.encode(val).length;
        counter.textContent = `${val.length} chars · ${bytes} UTF-8 bytes`;
    }

    function setFilename(name) {
        activeFilename = name || "compressx.txt";
        activeFilenameEl.textContent = activeFilename;
    }

    function setStatus(message, error = false) {
        status.textContent = message;
        status.className = `status-bar ${error ? "error-message" : "success-message"}`;
    }

    async function postJson(url, payload) {
        const response = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Request failed");
        return data;
    }

    function renderFrequencyTable(freq) {
        const entries = Object.entries(freq).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
        if (!entries.length) return '<div class="empty-state">No symbols for empty input.</div>';
        const rows = entries
            .map(([sym, count]) => `<tr><td>${escapeHtml(formatSymbol(sym))}</td><td>${count}</td></tr>`)
            .join("");
        return `<table><thead><tr><th scope="col">Symbol</th><th scope="col">Freq</th></tr></thead><tbody>${rows}</tbody></table>`;
    }

    function renderCodeTable(codes) {
        const entries = Object.entries(codes).sort((a, b) => a[1].length - b[1].length || a[0].localeCompare(b[0]));
        if (!entries.length) return '<div class="empty-state">No codes for empty input.</div>';
        const rows = entries
            .map(([sym, code]) => `<tr><td>${escapeHtml(formatSymbol(sym))}</td><td><span class="code-pill">${escapeHtml(code)}</span></td><td>${code.length}</td></tr>`)
            .join("");
        return `<table><thead><tr><th scope="col">Symbol</th><th scope="col">Code</th><th scope="col">Len</th></tr></thead><tbody>${rows}</tbody></table>`;
    }

    function renderResult(data, includeDownload) {
        document.getElementById("original-size").textContent = `${data.original_bits} bits (${data.original_bytes} B)`;
        document.getElementById("payload-size").textContent = `${data.payload_bits} bits`;
        document.getElementById("container-size").textContent =
            data.container_bits == null ? "Not generated" : `${data.container_bits} bits (${data.container_bytes} B)`;

        const entropyEl = document.getElementById("entropy-metric");
        const avgBitsEl = document.getElementById("avg-bits-metric");
        const effEl = document.getElementById("efficiency-metric");
        const zlibEl = document.getElementById("zlib-gzip-metric");
        if (entropyEl) entropyEl.textContent = data.shannon_entropy != null ? `${data.shannon_entropy} b/sym` : "—";
        if (avgBitsEl) avgBitsEl.textContent = data.avg_bits_per_symbol != null ? `${data.avg_bits_per_symbol} b/sym` : "—";
        if (effEl) effEl.textContent = data.efficiency_percent != null ? `${data.efficiency_percent}%` : "—";
        if (zlibEl) {
            zlibEl.textContent = data.zlib_bytes != null
                ? `${data.zlib_bytes} B / ${data.gzip_bytes} B`
                : "—";
        }

        if (data.space_saved_payload_percent != null) {
            const saved = data.space_saved_payload_percent;
            savingsBadge.textContent = saved >= 0 ? `${saved}% payload saved` : `${Math.abs(saved)}% expansion`;
            savingsBadge.className = `badge ${saved >= 0 ? "badge-success" : "badge-neutral"}`;
        } else {
            savingsBadge.textContent = "Empty input";
            savingsBadge.className = "badge badge-neutral";
        }

        document.getElementById("frequency-table").innerHTML = renderFrequencyTable(data.frequency || {});
        document.getElementById("code-table").innerHTML = renderCodeTable(data.codes || {});

        const fullBits = data.encoded_bits || "";
        copyBitsBtn.disabled = !fullBits;
        document.getElementById("bit-length").textContent = `(${data.payload_bits} bits)`;
        if (!fullBits) {
            encodedOutput.value = "";
        } else {
            const start = performance.now();
            const duration = 320;
            const stepAnim = (now) => {
                const progress = Math.min(1, (now - start) / duration);
                const count = Math.max(1, Math.floor(progress * fullBits.length));
                encodedOutput.value = fullBits.slice(0, count);
                if (progress < 1) requestAnimationFrame(stepAnim);
            };
            requestAnimationFrame(stepAnim);
        }

        const decodeBox = document.getElementById("decode-result");
        if (data.round_trip_valid) {
            decodeBox.innerHTML = `<span class="badge badge-success">Exact round trip confirmed</span><pre>${escapeHtml(data.decoded_text)}</pre>`;
        } else {
            decodeBox.innerHTML = '<span class="badge badge-neutral">Round-trip validation failed</span>';
        }

        if (includeDownload && data.download_url) {
            downloadLink.hidden = false;
            downloadLink.href = data.download_url;
        } else {
            downloadLink.hidden = true;
        }
    }

    async function runAnalyze() {
        setStatus("Analyzing…");
        try {
            const data = await postJson("/api/analyze", { text: textInput.value });
            renderResult(data, false);
            setStatus("Analysis complete.");
        } catch (error) {
            setStatus(error.message, true);
        }
    }

    async function runCompress() {
        setStatus("Compressing & packaging .cxh…");
        try {
            const data = await postJson("/api/compress", {
                text: textInput.value,
                filename: activeFilename,
            });
            renderResult(data, true);
            const ratioText = data.payload_ratio_percent == null ? "N/A" : `${data.payload_ratio_percent}%`;
            setStatus(`Compression complete. Payload ratio: ${ratioText}.`);
            if (window.CompressX) window.CompressX.toast("CXH file ready to download", "success");
        } catch (error) {
            setStatus(error.message, true);
        }
    }

    async function handleTxtFile(file) {
        if (!file) return;
        const form = new FormData();
        form.append("file", file);
        setStatus(`Reading ${file.name}…`);
        try {
            const response = await fetch("/api/upload", { method: "POST", body: form });
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "Upload failed");
            textInput.value = data.text;
            setFilename(data.filename || file.name);
            updateCounter();
            setStatus(`Loaded ${file.name}.`);
        } catch (error) {
            setStatus(error.message, true);
        }
    }

    async function handleCxhFile(file) {
        if (!file) return;
        const form = new FormData();
        form.append("file", file);
        const result = document.getElementById("decompress-result");
        result.innerHTML = '<span class="badge badge-neutral">Decompressing…</span>';
        try {
            const response = await fetch("/api/decompress", { method: "POST", body: form });
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "Decompression failed");

            if (data.is_raw_bytes) {
                const binary = atob(data.raw_base64 || "");
                const bytes = new Uint8Array(binary.length);
                for (let i = 0; i < binary.length; i += 1) bytes[i] = binary.charCodeAt(i);
                result.innerHTML = `
                    <div class="output-box">
                        <div class="panel-header" style="margin-bottom: 6px;">
                            <span class="badge badge-success">Valid CXH binary file (${data.original_bytes} B restored)</span>
                            <button id="download-raw-restored-btn" class="btn-sm secondary" type="button">Download Restored File</button>
                        </div>
                        <p style="margin:0;color:var(--text-muted);font-size:0.86rem;">Raw binary payload verified with CRC32.</p>
                    </div>`;
                document.getElementById("download-raw-restored-btn").addEventListener("click", () => {
                    const blob = new Blob([bytes], { type: "application/octet-stream" });
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement("a");
                    a.href = url;
                    a.download = file.name.replace(/\.cxh$/i, "") || "restored.bin";
                    a.click();
                    URL.revokeObjectURL(url);
                });
                if (window.CompressX) window.CompressX.toast(`Restored ${file.name}`, "success");
                return;
            }

            result.innerHTML = `
                <div class="output-box">
                    <div class="panel-header" style="margin-bottom: 6px;">
                        <span class="badge badge-success">Valid CXH file — CRC32 verified</span>
                        <div class="playback">
                            <button id="copy-restored-btn" class="btn-sm secondary" type="button">Copy text</button>
                            <button id="download-restored-btn" class="btn-sm secondary" type="button">Save .txt</button>
                        </div>
                    </div>
                    <pre>${escapeHtml(data.text)}</pre>
                </div>`;

            document.getElementById("copy-restored-btn").addEventListener("click", () => {
                if (window.CompressX) window.CompressX.copyText(data.text, "Restored text copied");
            });
            document.getElementById("download-restored-btn").addEventListener("click", () => {
                const blob = new Blob([data.text], { type: "text/plain;charset=utf-8" });
                const url = URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = file.name.replace(/\.cxh$/i, "") + ".txt";
                a.click();
                URL.revokeObjectURL(url);
            });
            if (window.CompressX) window.CompressX.toast(`Restored ${file.name}`, "success");
        } catch (error) {
            result.innerHTML = `<p class="error-message">${escapeHtml(error.message)}</p>`;
        }
    }

    function wireDropzone(zoneId, inputId, handler) {
        const zone = document.getElementById(zoneId);
        const input = document.getElementById(inputId);
        if (!zone || !input) return;

        input.addEventListener("change", (event) => {
            if (event.target.files[0]) handler(event.target.files[0]);
            input.value = "";
        });

        ["dragenter", "dragover"].forEach((evt) => {
            zone.addEventListener(evt, (e) => {
                e.preventDefault();
                zone.classList.add("drag-over");
            });
        });

        ["dragleave", "drop"].forEach((evt) => {
            zone.addEventListener(evt, (e) => {
                e.preventDefault();
                zone.classList.remove("drag-over");
            });
        });

        zone.addEventListener("drop", (e) => {
            const file = e.dataTransfer && e.dataTransfer.files[0];
            if (file) handler(file);
        });
    }

    textInput.addEventListener("input", updateCounter);
    textInput.addEventListener("keydown", (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
            e.preventDefault();
            runCompress();
        }
    });

    document.querySelectorAll(".preset-chip").forEach((chip) => {
        chip.addEventListener("click", () => {
            textInput.value = chip.getAttribute("data-sample") || "";
            setFilename("sample.txt");
            updateCounter();
            runAnalyze();
        });
    });

    document.getElementById("clear-input-button").addEventListener("click", () => {
        textInput.value = "";
        setFilename("compressx.txt");
        updateCounter();
        status.textContent = "";
    });

    copyBitsBtn.addEventListener("click", () => {
        if (window.CompressX) window.CompressX.copyText(encodedOutput.value, "Bitstream copied");
    });

    document.getElementById("analyze-button").addEventListener("click", runAnalyze);
    document.getElementById("compress-button").addEventListener("click", runCompress);

    wireDropzone("txt-dropzone", "text-upload", handleTxtFile);
    wireDropzone("cxh-dropzone", "cxh-upload", handleCxhFile);

    const rawFileInput = document.getElementById("raw-file-upload");
    if (rawFileInput) {
        rawFileInput.addEventListener("change", async (event) => {
            const file = event.target.files[0];
            if (!file) return;
            const form = new FormData();
            form.append("file", file);
            setStatus(`Compressing ${file.name} as raw bytes…`);
            try {
                const response = await fetch("/api/compress-file", { method: "POST", body: form });
                const data = await response.json();
                if (!response.ok) throw new Error(data.error || "File compression failed");
                document.getElementById("original-size").textContent = `${data.original_bits} bits (${data.original_bytes} B)`;
                document.getElementById("payload-size").textContent = `${data.payload_bits} bits`;
                document.getElementById("container-size").textContent = `${data.container_bits} bits (${data.container_bytes} B)`;
                const zlibEl = document.getElementById("zlib-gzip-metric");
                if (zlibEl) zlibEl.textContent = `${data.zlib_bytes} B / ${data.gzip_bytes} B`;
                if (data.download_url) {
                    downloadLink.hidden = false;
                    downloadLink.href = data.download_url;
                }
                setStatus(`Compressed ${file.name} (${data.original_bytes} B → ${data.container_bytes} B .cxh).`);
                if (window.CompressX) window.CompressX.toast("Raw file compressed to .cxh", "success");
            } catch (error) {
                setStatus(error.message, true);
            } finally {
                rawFileInput.value = "";
            }
        });
    }

    updateCounter();
})();
